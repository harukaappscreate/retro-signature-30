//! Core 1: makes the sound while it plays, and gives it to the amplifier
//! MAX98357A on I2S. It gets orders from core 0 and tells where the tune is.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use core::cell::RefCell;
use core::sync::atomic::{AtomicU32, Ordering::Relaxed};
use critical_section::Mutex;
use signature_machine::{Player, Score, RATE};

/// Bytes in the queue to the amplifier: 32 ms.
pub const QUEUE: usize = 4096;
/// Samples made at once: 4 ms.
const CHUNK: usize = 128;
/// Stopped for so many samples, the amplifier goes off, and with it its hiss.
const REST: u32 = RATE * 2;

#[derive(Clone, Copy)]
pub enum Cmd {
    /// One of the two `SCORES`.
    Play(usize),
    Stop,
    Click(i8),
}
/// Four orders can wait; more do not come in 4 ms.
static ORDERS: Mutex<RefCell<[Option<Cmd>; 4]>> = Mutex::new(RefCell::new([None; 4]));
/// Core 0 writes the one that does not play, and then says `Play`.
pub static mut SCORES: [Score; 2] = [Score::EMPTY; 2];
/// f32 as bits.
pub static VOLUME: AtomicU32 = AtomicU32::new(0);
pub static SPEED: AtomicU32 = AtomicU32::new(0x3f80_0000);
static AT: AtomicU32 = AtomicU32::new(OVER);
const OVER: u32 = u32::MAX;
/// For the report: how often the queue ran dry, and the longest time for one chunk in microseconds.
pub static DRY: AtomicU32 = AtomicU32::new(0);
pub static LONGEST: AtomicU32 = AtomicU32::new(0);

pub fn tell(c: Cmd) {
    if let Cmd::Play(_) = c {
        AT.store(0, Relaxed); // it plays from now on, even if core 1 has not begun yet
    }
    critical_section::with(|cs| {
        let mut o = ORDERS.borrow(cs).borrow_mut();
        if let Some(e) = o.iter_mut().find(|e| e.is_none()) {
            *e = Some(c);
        }
    });
}
/// What can be heard now, in eighths; `None` when the tune is over.
pub fn heard() -> Option<f32> {
    let v = AT.load(Relaxed);
    (v != OVER).then(|| f32::from_bits(v))
}

/// Where the samples go: the amplifier, or nowhere.
pub trait Out {
    /// Free bytes in the queue.
    fn free(&mut self) -> usize;
    fn push(&mut self, bytes: &[u8]);
    fn amplifier(&mut self, on: bool);
}

pub fn play(mut out: impl Out) -> ! {
    let mut p = Player::new();
    let (mut playing, mut rest, mut which, mut tail) = (false, REST, 0, 0);
    let mut made = [0f32; CHUNK];
    let mut bytes = [0u8; CHUNK * 4];
    let mut loud = 0.0;
    loop {
        let free = out.free();
        if free < CHUNK * 4 {
            continue;
        }
        let t = esp_hal::time::Instant::now();
        let orders = critical_section::with(|cs| core::mem::take(&mut *ORDERS.borrow(cs).borrow_mut()));
        for o in orders.into_iter().flatten() {
            match o {
                Cmd::Play(k) => {
                    which = k;
                    p.rewind();
                    playing = true;
                }
                Cmd::Stop => {
                    p.stop();
                    playing = false;
                    AT.store(OVER, Relaxed);
                }
                Cmd::Click(m) => p.click(m),
            }
            if rest >= REST {
                out.amplifier(true);
            }
            rest = 0;
        }
        // SAFETY: core 0 never writes the score that plays.
        let s = unsafe { &(*core::ptr::addr_of!(SCORES))[which] };
        let speed = f32::from_bits(SPEED.load(Relaxed));
        if rest < REST {
            p.play(s, speed, &mut made);
        } else {
            made.fill(0.0);
        }
        let waiting = (QUEUE - free.min(QUEUE)) / 4;
        if playing {
            if p.done(s) {
                // the queue is never empty: count until the last of the tune has left it
                tail += CHUNK;
                if tail > QUEUE / 4 {
                    playing = false;
                    AT.store(OVER, Relaxed);
                }
            } else {
                tail = 0;
                // what is made now is heard after all that waits
                let late = waiting as f32 * (s.bpm as f32 * speed) / (30.0 * RATE as f32);
                AT.store((p.at() - late).max(0.0).to_bits(), Relaxed);
                rest = 0;
            }
        }
        rest = rest.saturating_add(CHUNK as u32);
        if (REST..REST + CHUNK as u32).contains(&rest) {
            out.amplifier(false);
        }
        // the knob does not make steps that can be heard
        let want = f32::from_bits(VOLUME.load(Relaxed));
        for (v, b) in made.iter().zip(bytes.chunks_exact_mut(4)) {
            loud += (want - loud) * 0.002;
            let v = ((v * loud * 32767.0) as i16).to_le_bytes();
            b.copy_from_slice(&[v[0], v[1], v[0], v[1]]); // both sides the same, the amplifier takes the left one
        }
        LONGEST.fetch_max(t.elapsed().as_micros() as u32, Relaxed);
        out.push(&bytes);
    }
}
