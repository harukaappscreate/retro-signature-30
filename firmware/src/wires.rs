//! The keys and the knobs. The names behind the pins are the nets of the
//! schematic (tools/check_pins.py compares them).
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

use esp_hal::analog::adc::{Adc, AdcConfig, AdcPin, Attenuation};
use esp_hal::gpio::{Input, InputConfig, Pull};
use esp_hal::i2c::master::{Config, I2c, SoftwareTimeout};
use esp_hal::peripherals as p;
use esp_hal::time::{Duration, Rate};
use esp_hal::Blocking;

/// The two TCA9555. Their 32 inputs are the 32 `INPUTS` of the machine, in order.
const CHIPS: [u8; 2] = [0x20, 0x21];

pub struct Board {
    i2c: I2c<'static, Blocking>,
    int: Input<'static>,
    pub here: bool,
    pressed: u32,
}
impl Board {
    pub fn new(i2c: p::I2C0<'static>, sda: p::GPIO39<'static> /* I2C_SDA */, scl: p::GPIO40<'static> /* I2C_SCL */, int: p::GPIO38<'static> /* KEY_INT */) -> Self {
        let c = Config::default().with_frequency(Rate::from_khz(400)).with_software_timeout(SoftwareTimeout::Transaction(Duration::from_millis(5)));
        let mut i2c = I2c::new(i2c, c).unwrap().with_sda(sda).with_scl(scl);
        // All pins are inputs when the power comes on. Said once more, in case only the ESP32-S3 has started again.
        let here = CHIPS.iter().all(|a| i2c.write(*a, &[6, 0xFF, 0xFF]).is_ok());
        Board { i2c, int: Input::new(int, InputConfig::default().with_pull(Pull::Up)), here, pressed: 0 }
    }
    /// Bit n = input n is low. The chips pull a wire when something changes; while a key is down, they are asked every time.
    pub fn read(&mut self) -> u32 {
        if self.here && (self.int.is_low() || self.pressed != 0) {
            let mut v = [0xFF; 4];
            let (a, b) = v.split_at_mut(2);
            if self.i2c.write_read(CHIPS[0], &[0], a).is_ok() && self.i2c.write_read(CHIPS[1], &[0], b).is_ok() {
                self.pressed = !u32::from_le_bytes(v);
            }
        }
        self.pressed
    }
}

pub struct Knobs {
    adc: Adc<'static, p::ADC1<'static>, Blocking>,
    volume: AdcPin<p::GPIO9<'static>, p::ADC1<'static>>,
    speed: AdcPin<p::GPIO8<'static>, p::ADC1<'static>>,
}
impl Knobs {
    pub fn new(adc: p::ADC1<'static>, volume: p::GPIO9<'static> /* ADC_VOLUME */, speed: p::GPIO8<'static> /* ADC_SPEED */) -> Self {
        let mut set = AdcConfig::new();
        let (volume, speed) = (set.enable_pin(volume, Attenuation::_11dB), set.enable_pin(speed, Attenuation::_11dB));
        Knobs { adc: Adc::new(adc, set), volume, speed }
    }
    /// Each 0 to 4095. The ADC is full at about 3.1 V, a little before the end of the knob.
    pub fn read(&mut self) -> (u16, u16) {
        (nb(|| self.adc.read_oneshot(&mut self.volume)), nb(|| self.adc.read_oneshot(&mut self.speed)))
    }
}
/// Waits for the ADC, some microseconds.
fn nb<E>(mut f: impl FnMut() -> Result<u16, E>) -> u16 {
    for _ in 0..10_000 {
        if let Ok(v) = f() {
            return v;
        }
    }
    0
}
