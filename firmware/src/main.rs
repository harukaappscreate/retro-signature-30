//! RETRO SIGNATURE 30: the firmware.
//!
//! Core 0 reads the keys every 5 ms, prints the paper and turns the light.
//! Core 1 makes the sound. What a key does, how a name becomes a tune and what
//! the paper looks like is in ../software, the same as on the browser page.
//!
//! Text on the USB port and on GPIO 43 and 44 (115200 baud) tells what goes on.
//! It types too: letters, Enter = lever, Backspace; `?` sends the paper.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]
#![no_main]

#[cfg(not(feature = "bare"))]
mod display;
mod serial;
mod sound;
#[cfg(not(feature = "bare"))]
mod wires;

use core::fmt::Write as _;
use core::sync::atomic::Ordering::Relaxed;
use esp_hal::clock::CpuClock;
use esp_hal::main;
use esp_hal::system::{CpuControl, Stack};
use esp_hal::time::Instant;
use serial::Serial;
use signature_machine::{Area, Desk, Order, State, BACK, H, LEVER, W};
use sound::{tell, Cmd};

esp_bootloader_esp_idf::esp_app_desc!();

const STEP: u64 = 5_000;
static mut DESK: Desk = Desk::new();
static mut CORE1_STACK: Stack<16384> = Stack::new();

fn now() -> u64 {
    Instant::now().duration_since_epoch().as_micros()
}

#[main]
fn main() -> ! {
    let p = esp_hal::init(esp_hal::Config::default().with_cpu_clock(CpuClock::max()));
    let mut out = Serial::new(p.USB_DEVICE, p.UART0, p.GPIO43, p.GPIO44);
    let _ = write!(out, "\nRETRO SIGNATURE 30 {}\n", env!("CARGO_PKG_VERSION"));
    // SAFETY: used once.
    let stack = unsafe { &mut *core::ptr::addr_of_mut!(CORE1_STACK) };
    let mut cpu = CpuControl::new(p.CPU_CTRL);
    // SAFETY: only core 0 uses it, and only through this name.
    let desk = unsafe { &mut *core::ptr::addr_of_mut!(DESK) };
    desk.begin();

    #[cfg(not(feature = "bare"))]
    {
        use display::{Lcd, PART_BYTES};
        use esp_hal::dma::DmaTxStreamBuf;
        use esp_hal::gpio::{AnyPin, DriveMode, Level, Output, OutputConfig};
        use esp_hal::i2s::master::{Channels, DataFormat, I2s, I2sTx, I2sTxDmaTransfer, TdmConfig};
        use esp_hal::ledc::{channel, channel::ChannelIFace, timer, timer::TimerIFace, LSGlobalClkSource, Ledc, LowSpeed};
        use esp_hal::spi::master::{Config, Spi};
        use esp_hal::time::Rate;
        use esp_hal::{dma_rx_buffer, dma_tx_buffer, dma_tx_stream_buffer, Blocking};
        use signature_machine::{speed, volume, Keys, Knob};

        let pin = |pin, level| Output::new(pin, level, OutputConfig::default());
        let amp = pin(AnyPin::from(p.GPIO21), Level::Low); // AMP_EN

        // the light first: dark until there is a picture
        let mut ledc = Ledc::new(p.LEDC);
        ledc.set_global_slow_clock(LSGlobalClkSource::APBClk);
        let mut t = ledc.timer::<LowSpeed>(timer::Number::Timer0);
        t.configure(timer::config::Config { duty: timer::config::Duty::Duty10Bit, clock_source: timer::LSClockSource::APBClk, frequency: Rate::from_khz(25) }).unwrap();
        let mut bl = ledc.channel(
            channel::Number::Channel0,
            p.GPIO45, // LCD_BL
        );
        bl.configure(channel::config::Config { timer: &t, duty_pct: 0, drive_mode: DriveMode::PushPull }).unwrap();

        let spi = Spi::new(p.SPI2, Config::default().with_frequency(Rate::from_mhz(40)))
            .unwrap()
            .with_sck(p.GPIO41) // LCD_SCK
            .with_mosi(p.GPIO42) // LCD_MOSI
            .with_cs(p.GPIO3) // LCD_CS
            .with_dma(p.DMA_CH0);
        let dc = pin(AnyPin::from(p.GPIO2), Level::High); // LCD_DC
        let rst = pin(AnyPin::from(p.GPIO1), Level::High); // LCD_RST
        let mut lcd = Lcd::new(spi, dma_rx_buffer!(64).unwrap(), dma_tx_buffer!(PART_BYTES).unwrap(), dc, rst);
        lcd.init();
        lcd.area(&desk.sheet.dots, Area::ALL);
        lcd.on();
        desk.sheet.changed = Area::NONE;

        /// The queue to the amplifier.
        struct Amp(Option<I2sTxDmaTransfer<'static, Blocking, DmaTxStreamBuf>>, Output<'static>);
        impl Amp {
            fn begin(&mut self, tx: I2sTx<'static, Blocking>, buf: DmaTxStreamBuf) {
                self.0 = tx.write(buf).ok();
            }
        }
        impl sound::Out for Amp {
            fn free(&mut self) -> usize {
                let Some(t) = self.0.as_mut() else { return 0 };
                if t.is_done() {
                    // It ran dry, and the clock of the amplifier has stopped: again.
                    sound::DRY.fetch_add(1, Relaxed);
                    let (tx, buf) = self.0.take().unwrap().stop();
                    self.begin(tx, buf);
                    return 0;
                }
                t.available_bytes()
            }
            fn push(&mut self, bytes: &[u8]) {
                if let Some(t) = self.0.as_mut() {
                    t.push(bytes);
                }
            }
            fn amplifier(&mut self, on: bool) {
                self.1.set_level(on.into());
            }
        }
        let tdm = TdmConfig::new_tdm_philips()
            .with_sample_rate(Rate::from_hz(signature_machine::RATE))
            .with_data_format(DataFormat::Data16Channel16)
            .with_channels(Channels::STEREO);
        let i2s = I2s::new(p.I2S0, p.DMA_CH1, tdm).unwrap();
        let tx = i2s
            .i2s_tx
            .with_bclk(p.GPIO17) // I2S_BCLK
            .with_ws(p.GPIO18) // I2S_LRC
            .with_dout(p.GPIO16) // I2S_DIN
            .build();
        let buf = dma_tx_stream_buffer!(sound::QUEUE, 512);
        let _core1 = cpu
            .start_app_core(stack, move || {
                let mut a = Amp(None, amp);
                a.begin(tx, buf);
                sound::play(a)
            })
            .unwrap();

        let mut board = wires::Board::new(p.I2C0, p.GPIO39, p.GPIO40, p.GPIO38);
        let mut knobs = wires::Knobs::new(p.ADC1, p.GPIO9, p.GPIO8);
        let _ = writeln!(out, "{}", if board.here { "keys found" } else { "KEYS NOT FOUND: type here instead" });
        let (mut keys, mut v, mut s) = (Keys::new(), Knob::new(0.5), Knob::new(0.5));
        let mut told = 0;
        run(&mut out, desk, |desk, hit| {
            keys.read(board.read()).for_each(hit);
            let (a, b) = knobs.read();
            sound::VOLUME.store(volume(v.read(a)).to_bits(), Relaxed);
            sound::SPEED.store(speed(s.read(b)).to_bits(), Relaxed);
            let a = core::mem::replace(&mut desk.sheet.changed, Area::NONE);
            lcd.area(&desk.sheet.dots, a);
            let duty = desk.light() * 1023 / 1000;
            if duty != told {
                told = duty;
                use esp_hal::ledc::channel::ChannelHW;
                bl.set_duty_hw(duty);
            }
        })
    }
    #[cfg(feature = "bare")]
    {
        /// Only takes the time, as the amplifier would.
        struct Nobody(u64, u64);
        impl sound::Out for Nobody {
            fn free(&mut self) -> usize {
                let gone = (now() - self.0) * signature_machine::RATE as u64 / 1_000_000 * 4;
                if gone > self.1 {
                    sound::DRY.fetch_add(1, Relaxed);
                    self.1 = gone;
                }
                sound::QUEUE - (self.1 - gone) as usize
            }
            fn push(&mut self, bytes: &[u8]) {
                self.1 += bytes.len() as u64;
            }
            fn amplifier(&mut self, _: bool) {}
        }
        let _core1 = cpu.start_app_core(stack, || sound::play(Nobody(now(), 0))).unwrap();
        sound::VOLUME.store(0.25f32.to_bits(), Relaxed);
        let mut tour = b"HARUKA_APPS\x01".iter();
        let mut wait = 100;
        run(&mut out, desk, |desk, hit| {
            desk.sheet.changed = Area::NONE;
            wait -= 1;
            if wait == 0 {
                wait = 40;
                tour.next().copied().map(hit);
            }
        })
    }
}

/// `board`: reads the keys and calls the second argument for each one that went down; sends the paper.
fn run(out: &mut Serial, desk: &mut Desk, mut board: impl FnMut(&mut Desk, &mut dyn FnMut(u8))) -> ! {
    let (mut next, mut last, mut longest, mut steps, mut note, mut plays) = (now(), now(), 0, 0u32, None, 0);
    let mut playing = false;
    loop {
        let begin = now();
        let mut hits = [0u8; 8];
        let mut n = 0;
        let mut hit = |k| {
            if n < hits.len() {
                hits[n] = k;
                n += 1;
            }
        };
        board(desk, &mut hit);
        match out.key() {
            Some(b'\r' | b'\n') => hit(LEVER),
            Some(8 | 127) => hit(BACK),
            Some(b'?') => picture(out, desk),
            Some(k) => hit(k),
            None => {}
        }
        for k in &hits[..n] {
            let was = desk.state();
            let o = desk.press(*k);
            if was == State::Playing && desk.state() != State::Playing {
                tell(Cmd::Stop);
            }
            match o {
                Order::Click(m) => tell(Cmd::Click(m)),
                Order::Play => {
                    let t = desk.tune().unwrap();
                    plays = 1 - plays;
                    // SAFETY: core 1 plays the other one, and takes an order within 4 ms.
                    unsafe { (*core::ptr::addr_of_mut!(sound::SCORES))[plays].write(t) };
                    tell(Cmd::Play(plays));
                    let _ = writeln!(out, "\"{}\": {} {}, {} a minute, {} notes", desk.name().text(), t.key().name, if t.minor { "minor" } else { "major" }, t.bpm, t.notes().len());
                }
                _ => {}
            }
        }
        let ms = ((begin - last) / 1000) as u32;
        last += ms as u64 * 1000;
        // SAFETY: only read, and only core 0 writes it, above.
        let score = unsafe { &(*core::ptr::addr_of!(sound::SCORES))[plays] };
        desk.tick(ms, sound::heard(), score);
        if desk.now() != note {
            note = desk.now();
            if let (Some(k), Some(t)) = (note, desk.tune()) {
                let _ = write!(out, "{} ", t.notes()[k].midi);
            }
        }
        if playing && desk.state() != State::Playing {
            let _ = writeln!(out, "over");
        }
        playing = desk.state() == State::Playing;
        longest = longest.max((now() - begin) as u32);
        steps += 1;
        if steps % 4000 == 0 {
            let _ = writeln!(out, "in 20 s: a step took at most {longest} us of {STEP}, 4 ms of sound {} us, dry {}", sound::LONGEST.swap(0, Relaxed), sound::DRY.load(Relaxed));
            longest = 0;
        }
        next += STEP;
        if now() > next + 5 * STEP {
            next = now();
        }
        while now() < next {
            out.send();
        }
    }
}

/// The paper for a computer: how many dots, and their number in `COLORS`.
fn picture(out: &mut Serial, desk: &Desk) {
    let d = &desk.sheet.dots;
    let _ = write!(out, "\nPAPER ");
    let mut i = 0;
    while i < W * H {
        let n = d[i..].iter().take_while(|c| **c == d[i]).count();
        let _ = write!(out, "{n:x}.{:x} ", d[i]);
        i += n;
        // the queue is small
        for _ in 0..200 {
            out.send();
        }
    }
    let _ = writeln!(out, "END");
}

#[panic_handler]
fn panic(info: &core::panic::PanicInfo) -> ! {
    // SAFETY: nothing else runs any more.
    let p = unsafe { esp_hal::peripherals::Peripherals::steal() };
    let mut out = Serial::new(p.USB_DEVICE, p.UART0, p.GPIO43, p.GPIO44);
    loop {
        let _ = writeln!(out, "\n*** PANIC: {info}");
        let t = now();
        while now() - t < 2_000_000 {
            out.send();
        }
    }
}
