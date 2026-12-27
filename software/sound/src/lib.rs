//! Four voices and a drum, like in an old game console, made from nothing but
//! arithmetic. The tune is played twice, the second time with a second voice.
//!
//! `Score` is the list of all sounds, with times in eighths. `Player` turns it
//! into samples, a few at a time, and the speed may change while it plays.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

use libm::{expf, exp2f, floorf, sinf, tanhf};
use signature_tune::{in_chord, Note, Tune};

pub const RATE: u32 = 32_000;
const SR: f32 = RATE as f32;
const TAU: f32 = core::f32::consts::TAU;
/// The tune twice, in eighths.
pub const LENGTH: f32 = 128.0;
/// The loudest tune of 151 names stays below 1 with this.
const LEVEL: f32 = 0.93;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Voice {
    Lead,
    Echo,
    Bass,
    Arp,
    Chord,
    Kick,
    Snare,
    Hat,
}

#[derive(Clone, Copy, Debug)]
pub struct Event {
    pub voice: Voice,
    vibrato: bool,
    midi: [i8; 3],
    volume: f32,
    /// Begin and end in eighths, without swing.
    pub from: f32,
    pub to: f32,
}
const NOTHING: Event = Event { voice: Voice::Lead, vibrato: false, midi: [0; 3], volume: 0.0, from: 0.0, to: 0.0 };
pub const MOST_EVENTS: usize = 1024;

pub struct Score {
    events: [Event; MOST_EVENTS],
    len: usize,
    lead: u8,
    swing: bool,
    pub bpm: u32,
}

impl Score {
    pub const EMPTY: Score = Score { events: [NOTHING; MOST_EVENTS], len: 0, lead: 0, swing: false, bpm: 0 };

    pub fn events(&self) -> &[Event] {
        &self.events[..self.len]
    }
    /// Only some of the voices, to listen to them one by one.
    pub fn keep(&mut self, f: impl Fn(Voice) -> bool) {
        let mut n = 0;
        for i in 0..self.len {
            if f(self.events[i].voice) {
                self.events[n] = self.events[i];
                n += 1;
            }
        }
        self.len = n;
    }
    fn add(&mut self, voice: Voice, from: f32, to: f32, midi: i32, volume: f32) -> &mut Event {
        let e = &mut self.events[self.len];
        *e = Event { voice, vibrato: false, midi: [midi as i8; 3], volume, from, to };
        self.len += 1;
        e
    }

    pub fn write(&mut self, s: &Tune) {
        (self.len, self.lead, self.swing, self.bpm) = (0, s.style.lead, s.style.swing, s.bpm);
        for pass in 0..2 {
            self.melody(s, pass);
            (0..64).for_each(|t| self.band(s, pass, t));
        }
        // in the order they begin; few are out of place, so this is quick
        for i in 1..self.len {
            let e = self.events[i];
            let mut k = i;
            while k > 0 && self.events[k - 1].from > e.from {
                self.events[k] = self.events[k - 1];
                k -= 1;
            }
            self.events[k] = e;
        }
    }

    fn melody(&mut self, s: &Tune, pass: u8) {
        let o = pass as f32 * 64.0;
        let notes = s.notes();
        for (i, n) in notes.iter().enumerate() {
            let next: Option<&Note> = notes.get(i + 1);
            let (at, mut end) = (n.at as f32, (n.at + n.len) as f32);
            if let (1, true, Some(x)) = (pass, n.len >= 4, next) {
                // the second time: one step more on the way to the next note
                let g = match x.step - n.step {
                    0 => 1,
                    d => d.signum(),
                };
                end -= 1.0;
                self.add(Voice::Lead, o + end, o + end + 1.0, s.pitch(x.step - g, n.at), 0.8);
            }
            self.add(Voice::Lead, o + at, o + end, n.midi, 1.0).vibrato = n.len >= 3;
            if pass == 0 {
                let long = if next.is_some() { n.len.min(2) as f32 } else { 1.5 };
                self.add(Voice::Echo, o + at + 1.5, o + at + 1.5 + long, n.midi, 0.26);
            } else {
                let mut d = n.step - 2;
                for _ in 0..4 {
                    if in_chord(d, s.chord_at(n.at)) {
                        break;
                    }
                    d -= 1;
                }
                self.add(Voice::Echo, o + at, o + at + n.len as f32, s.pitch(d, n.at), 0.46);
            }
        }
    }

    fn band(&mut self, s: &Tune, pass: u8, t: u8) {
        let (bar, e) = (t / 8, (t % 8) as usize);
        let (chord, end) = (s.chord_at(t), t >= 60);
        let at = pass as f32 * 64.0 + t as f32;
        let p = |step| s.pitch(step, t);
        let mut root = p(chord);
        while root > 54 {
            root -= 12;
        }
        while root < 43 {
            root += 12;
        }
        let (fifth, third) = (p(chord + 4) - p(chord), p(chord + 2) - p(chord));
        let (r, q, f, h) = (root, root + 12, root + fifth, root + third);
        let bass = [[r, 0, 0, 0, r, 0, f, 0], [r, 0, q, 0, r, 0, q, 0], [r, 0, r, f, 0, f, r, 0], [r, r, q, r, r, r, q, r], [r, 0, h, 0, f, 0, h, 0]][s.style.bass as usize];
        if end {
            if t == 60 {
                self.add(Voice::Bass, at, at + 4.0, root, 1.0);
            }
        } else if bass[e] != 0 {
            let mut n = 1;
            while e + n < 8 && bass[e + n] == 0 && n < 3 {
                n += 1;
            }
            let n = n.min(if bar == 7 && e < 4 { 4 - e } else { n });
            self.add(Voice::Bass, at, at + n as f32, bass[e], 1.0);
        }
        let base = |k: i32| {
            let up = 12 * (k / 3);
            let mut m = p(chord + 2 * (k % 3));
            while m > 69 {
                m -= 12;
            }
            while m < 57 {
                m += 12;
            }
            m + up
        };
        let all = [base(0) as i8, base(1) as i8, base(2) as i8];
        if end {
            if t == 60 {
                self.add(Voice::Chord, at, at + 4.0, 0, 0.3).midi = all;
            }
        } else {
            match s.style.arp {
                0 => {
                    let w = [0, 1, 2, 3, 2, 1];
                    self.add(Voice::Arp, at, at + 0.5, base(w[e * 2 % 6]), 0.34);
                    self.add(Voice::Arp, at + 0.5, at + 1.0, base(w[(e * 2 + 1) % 6]), 0.34);
                }
                1 if e % 2 == 1 => self.add(Voice::Chord, at, at + 0.7, 0, 0.34).midi = all,
                1 => {}
                _ => _ = self.add(Voice::Arp, at, at + 0.95, base([0, 2, 1, 2, 0, 2, 1, 2][e]), 0.36),
            }
        }
        let (drum, light) = (s.style.drum as usize, pass == 0 && bar < 4);
        if end {
            if t == 60 {
                self.add(Voice::Kick, at, at + 1.0, 0, 1.0);
            }
            return;
        }
        if [0b0001_0001, 0b0100_1001, 0b0011_0001, 0b0101_0101][drum] >> e & 1 != 0 {
            self.add(Voice::Kick, at, at + 1.0, 0, 1.0);
        }
        if (e == 2 || e == 6) && !light {
            self.add(Voice::Snare, at, at + 1.0, 0, 0.8);
        }
        if drum != 0 || e % 2 == 0 {
            self.add(Voice::Hat, at, at + 0.5, 0, if e % 2 == 1 { 0.5 } else { 0.8 });
        }
        if bar == 7 && e == 3 && !light {
            self.add(Voice::Snare, at + 0.5, at + 1.0, 0, 0.6);
        }
    }

    /// With swing, the second eighth of a pair comes later. Still in eighths.
    pub fn when(&self, t: f32) -> f32 {
        if !self.swing {
            return t;
        }
        let b = floorf(t / 2.0) * 2.0;
        let r = t - b;
        b + if r < 1.0 { r * 1.3 } else { 1.3 + (r - 1.0) * 0.7 }
    }
}

/// One sound that is being made.
#[derive(Clone, Copy)]
struct Tone {
    voice: Voice,
    vibrato: bool,
    /// Samples since the beginning, until the release, until the end.
    i: u32,
    body: u32,
    all: u32,
    volume: f32,
    phase: f32,
    /// How far the wave goes in one sample, for up to three notes.
    speed: [f32; 3],
    /// Envelopes that fall by a factor each sample.
    fall: [f32; 2],
    by: [f32; 2],
    noise: f32,
    low: f32,
}
const SILENT: Tone = Tone { voice: Voice::Lead, vibrato: false, i: 0, body: 0, all: 0, volume: 0.0, phase: 0.0, speed: [0.0; 3], fall: [0.0; 2], by: [0.0; 2], noise: 0.0, low: 0.0 };
/// At most eleven sounds at once in 151 names.
const TONES: usize = 16;

pub struct Player {
    tones: [Tone; TONES],
    next: usize,
    /// The time in eighths. The part after the point has its own number: a
    /// single f32 would lose a little with each sample, and the drum with it.
    whole: u32,
    part: f32,
    shift: u16,
    filter: [f32; 3],
}

fn blep(t: f32, dt: f32) -> f32 {
    if t < dt {
        let t = t / dt;
        t + t - t * t - 1.0
    } else if t > 1.0 - dt {
        let t = (t - 1.0) / dt;
        t * t + t + t + 1.0
    } else {
        0.0
    }
}
fn hertz(midi: i8) -> f32 {
    440.0 * exp2f((midi as f32 - 69.0) / 12.0)
}

impl Tone {
    fn new(e: &Event, seconds: f32) -> Tone {
        let n = |s: f32| (s * SR) as u32;
        let (all, body, by) = match e.voice {
            Voice::Kick => (n(0.13), n(0.13), [24.0, 38.0]),
            Voice::Snare => (n(0.12), n(0.12), [30.0, 0.0]),
            Voice::Hat => (n(0.03), n(0.03), [120.0, 0.0]),
            v => {
                let b = n(seconds * match v {
                    Voice::Bass => 0.94,
                    Voice::Arp => 0.86,
                    _ => 0.93,
                });
                let by = match v {
                    Voice::Bass => 0.0,
                    Voice::Chord => if seconds > 0.6 { 2.2 } else { 5.0 },
                    Voice::Arp => 7.0,
                    _ => 11.0,
                };
                (b + n(0.018), b, [by, 0.0])
            }
        };
        Tone { voice: e.voice, vibrato: e.vibrato, i: 0, body, all, volume: e.volume, phase: 0.0, speed: e.midi.map(|m| hertz(m) / SR), fall: [1.0; 2], by: by.map(|b| expf(-b / SR)), noise: 0.0, low: 0.0 }
    }

    /// `duty` is for the lead only.
    fn sample(&mut self, duty: f32, shift: &mut u16) -> f32 {
        let i = self.i;
        self.i += 1;
        let f = self.fall;
        self.fall = [f[0] * self.by[0], f[1] * self.by[1]];
        match self.voice {
            Voice::Kick => {
                self.phase += (62.0 + 150.0 * f[1]) / SR;
                0.34 * self.volume * sinf(TAU * self.phase) * f[0]
            }
            Voice::Snare | Voice::Hat => {
                let hat = self.voice == Voice::Hat;
                if hat || i % 3 == 0 {
                    if *shift == 0 {
                        *shift = 1; // it begins with zero, but would never leave it
                    }
                    let b = (*shift >> 1 ^ *shift) & 1;
                    *shift = *shift >> 1 | b << 14;
                    self.noise = if *shift & 1 != 0 { 1.0 } else { -1.0 };
                }
                let high = self.noise - self.low;
                self.low += high * if hat { 0.6 } else { 0.12 };
                if hat { 0.030 * self.volume * high * f[0] } else { 0.085 * self.volume * high * f[0] }
            }
            v => {
                let t = i as f32 / SR;
                let mut dt = if v == Voice::Chord { self.speed[(t * 50.0) as usize % 3] } else { self.speed[0] };
                if self.vibrato && t > 0.17 {
                    // 0.17 of a half tone; 2^(x/12) is 1 + x * 0.05776 here
                    dt *= 1.0 + 0.17 * 0.057_762 * sinf(TAU * 5.6 * (t - 0.17)) * ((t - 0.17) * 6.0).min(1.0);
                }
                self.phase += dt;
                self.phase -= floorf(self.phase);
                let p = self.phase;
                let wave = if v == Voice::Bass {
                    (4.0 * (p - 0.5).abs() - 1.0) * 0.8 + 0.2 * sinf(2.0 * TAU * p)
                } else {
                    let duty = if v == Voice::Lead { duty } else { 0.125 };
                    let q = p + 1.0 - duty;
                    (if p < duty { 1.0 } else { -1.0 }) + blep(p, dt) - blep(q - floorf(q), dt) + (1.0 - 2.0 * duty)
                };
                let mut env = (t / 0.003).min(1.0) * match v {
                    Voice::Bass => 1.0,
                    Voice::Chord | Voice::Arp => f[0],
                    _ => 0.70 + 0.30 * f[0],
                };
                if i > self.body {
                    env *= 1.0 - (i - self.body) as f32 / (self.all - self.body) as f32;
                }
                let gain = match v {
                    Voice::Lead | Voice::Echo => 0.20,
                    Voice::Bass => 0.30,
                    _ => 0.17,
                };
                gain * self.volume * wave * env
            }
        }
    }
}

impl Player {
    pub const fn new() -> Self {
        Player { tones: [SILENT; TONES], next: 0, whole: 0, part: 0.0, shift: 0, filter: [0.0; 3] }
    }
    /// Where the tune is, in eighths. The first pass ends at 64.
    pub fn at(&self) -> f32 {
        self.whole as f32 + self.part
    }
    pub fn rewind(&mut self) {
        *self = Player::new();
    }
    /// The tune is over, and nothing sounds any more.
    pub fn done(&self, s: &Score) -> bool {
        self.next >= s.len && self.tones.iter().all(|t| t.i >= t.all)
    }
    /// No new sounds; what sounds fades out in a moment.
    pub fn stop(&mut self) {
        self.next = usize::MAX;
        for t in self.tones.iter_mut().filter(|t| t.i < t.all) {
            t.body = t.body.min(t.i);
            t.all = t.all.min(t.i + (0.018 * SR) as u32).max(t.body + 1);
        }
    }

    /// One key of the machine. Each letter has its own note.
    pub fn click(&mut self, midi: i8) {
        let e = Event { voice: Voice::Echo, vibrato: false, midi: [midi; 3], volume: 0.8, from: 0.0, to: 0.0 };
        self.start(Tone::new(&e, 0.09));
    }
    fn start(&mut self, t: Tone) {
        // a free place, or the one that is closest to its end
        let k = (0..TONES).min_by_key(|k| self.tones[*k].all.saturating_sub(self.tones[*k].i)).unwrap_or(0);
        self.tones[k] = t;
    }

    /// Fills `out`. `speed` 1 is the speed of the tune. Between -1 and 1.
    pub fn play(&mut self, s: &Score, speed: f32, out: &mut [f32]) {
        let eighth = 30.0 / (s.bpm.max(1) as f32 * speed); // seconds
        let step = 1.0 / (eighth * SR);
        let duty = [0.25, 0.5, 0.125][s.lead as usize];
        // two low passes at 6.5 kHz, one high pass at 45 Hz
        let (a, b) = (1.0 - expf(-TAU * 6500.0 / SR), 1.0 - expf(-TAU * 45.0 / SR));
        for o in out {
            while self.next < s.len && s.when(s.events[self.next].from) - self.whole as f32 <= self.part {
                let e = s.events[self.next];
                self.next += 1;
                self.start(Tone::new(&e, (s.when(e.to) - s.when(e.from)) * eighth));
            }
            self.part += step;
            if self.part >= 1.0 {
                self.part -= 1.0;
                self.whole += 1;
            }
            let mut sum = 0.0;
            for t in self.tones.iter_mut().filter(|t| t.i < t.all) {
                sum += t.sample(duty, &mut self.shift);
            }
            let [l1, l2, hp] = &mut self.filter;
            *l1 += (sum - *l1) * a;
            *l2 += (*l1 - *l2) * a;
            *hp += (*l2 - *hp) * b;
            *o = tanhf((*l2 - *hp) * 1.15) * LEVEL;
        }
    }
}

impl Default for Player {
    fn default() -> Self {
        Self::new()
    }
}
