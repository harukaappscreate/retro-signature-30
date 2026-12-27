//! RETRO SIGNATURE 30: what the typewriter does. The board and the browser page
//! both run this; it knows neither of them.
//!
//! `Desk` takes the keys and keeps the paper, and answers with an `Order` for
//! the one that makes the sound (`signature_sound::Player`). `Keys` and `Knob`
//! make clean presses and values out of what the hardware reads.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

mod font;
pub mod sheet;

pub use sheet::{Area, Sheet, COLORS, COLORS_565, H, W};
pub use signature_sound::{Player, Score, LENGTH, RATE};
pub use signature_tune::{Name, Tune};
use sheet::{INK, RED};

pub const LEVER: u8 = 1;
pub const BACK: u8 = 8;
/// The 32 inputs of the two TCA9555, in the order of the gold bars from left to
/// right. The board is made from the same table: hardware/data/keymap.json.
pub const INPUTS: [u8; 32] = *b"\x01QAZWSXEDCRFVTGBYHNUJMIK.OL-P\x08_ ";

/// How long the paper takes to come in.
pub const FEED_MS: u32 = 350;
/// After this long without a key, the light goes down slowly.
pub const SLEEP_MS: u32 = 180_000;
const FALL_MS: u32 = 2000;
const RISE_MS: u32 = 300;

/// What the sound has to do.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Order {
    Nothing,
    /// The small sound of one letter.
    Click(i8),
    Play,
    Stop,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum State {
    Typing,
    Playing,
    /// The tune was heard. The next letter starts a new sheet.
    Over,
}

pub struct Desk {
    pub sheet: Sheet,
    name: Name,
    tune: Option<Tune>,
    state: State,
    /// Notes on the paper, and the one that sounds now.
    shown: usize,
    now: Option<usize>,
    /// Rows of the new page that are still missing.
    feed: u32,
    idle: u32,
    /// 0 is full light, 1000 is off.
    dark: u32,
}

impl Desk {
    pub const fn new() -> Self {
        Desk { sheet: Sheet::new(), name: Name::EMPTY, tune: None, state: State::Typing, shown: 0, now: None, feed: 0, idle: 0, dark: 0 }
    }
    /// Draws the first page.
    pub fn begin(&mut self) {
        self.sheet.blank(&self.name);
    }
    pub fn name(&self) -> &Name {
        &self.name
    }
    pub fn tune(&self) -> Option<&Tune> {
        self.tune.as_ref()
    }
    pub fn state(&self) -> State {
        self.state
    }
    /// The note that sounds now, counted from the first one.
    pub fn now(&self) -> Option<usize> {
        self.now
    }

    /// One key: a letter, `BACK` or `LEVER`.
    pub fn press(&mut self, key: u8) -> Order {
        self.idle = 0;
        let was = self.state;
        match key {
            LEVER => {
                if was == State::Playing {
                    self.over();
                    return Order::Stop;
                }
                if self.name.text().trim().is_empty() {
                    return Order::Nothing;
                }
                self.end_feed();
                let t = Tune::of(self.name);
                self.sheet.blank(&self.name);
                self.sheet.title(Some(&t));
                (self.tune, self.state, self.shown, self.now) = (Some(t), State::Playing, 0, None);
                Order::Play
            }
            BACK => {
                self.end_feed();
                self.name.pop();
                self.back_to_typing();
                if was == State::Playing { Order::Stop } else { Order::Nothing }
            }
            c => {
                let before = self.name;
                if was != State::Typing {
                    self.name = Name::EMPTY;
                }
                if !self.name.push(c) {
                    self.name = before;
                    return Order::Nothing;
                }
                if was != State::Typing {
                    // the old sheet goes up, a new one comes in
                    (self.tune, self.state, self.shown, self.now) = (None, State::Typing, 0, None);
                    self.feed = H as u32;
                } else if self.feed == 0 {
                    self.sheet.name(&self.name);
                }
                match c {
                    b'A'..=b'Z' => Order::Click(72 + [0, 2, 4, 5, 7, 9, 11][signature_tune::step_of(c) as usize]),
                    _ if was == State::Playing => Order::Stop,
                    _ => Order::Nothing,
                }
            }
        }
    }

    /// Another name at once, for a page that has a text field.
    pub fn set_name(&mut self, s: &str) {
        self.idle = 0;
        self.end_feed();
        self.name = Name::new(s);
        self.back_to_typing();
    }
    fn back_to_typing(&mut self) {
        if self.state == State::Typing {
            self.sheet.name(&self.name);
        } else {
            (self.tune, self.state, self.shown, self.now) = (None, State::Typing, 0, None);
            self.sheet.blank(&self.name);
        }
    }
    fn end_feed(&mut self) {
        if self.feed > 0 {
            self.feed = 0;
            self.sheet.blank(&self.name);
        }
    }
    fn over(&mut self) {
        self.state = State::Over;
        self.mark(usize::MAX, None);
    }

    /// Prints notes up to `shown`, and the one at `now` in red.
    fn mark(&mut self, shown: usize, now: Option<usize>) {
        let Some(t) = &self.tune else { return };
        let shown = shown.min(t.notes().len());
        if let Some(q) = self.now.filter(|_| self.now != now).and_then(|k| t.notes().get(k)) {
            self.sheet.note(t, q, INK);
        }
        for (i, q) in t.notes().iter().enumerate().take(shown).skip(self.shown) {
            if Some(i) != now {
                self.sheet.note(t, q, INK);
            }
        }
        if let Some(q) = now.filter(|_| self.now != now).and_then(|k| t.notes().get(k)) {
            self.sheet.note(t, q, RED);
        }
        (self.shown, self.now) = (self.shown.max(shown), now);
    }

    /// Time goes on. `heard` is where the tune is, in eighths, or `None` when
    /// it is over.
    pub fn tick(&mut self, ms: u32, heard: Option<f32>, score: &Score) {
        if self.feed > 0 {
            let by = (H as u32 * ms / FEED_MS).clamp(1, self.feed);
            self.feed -= by;
            self.sheet.feed(by as usize, self.feed as usize, &self.name);
        }
        if self.state == State::Playing {
            match heard {
                None => self.over(),
                Some(at) => {
                    let pass = (at >= 64.0) as usize;
                    let here = at - 64.0 * pass as f32;
                    let n = self.tune.as_ref().map_or(0, |t| t.notes().iter().filter(|q| score.when(q.at as f32) <= here + 0.05).count());
                    let now = if here < 64.0 { n.checked_sub(1) } else { None };
                    self.mark(if pass == 1 { usize::MAX } else { n }, now);
                }
            }
            self.idle = 0;
        }
        // the light never jumps
        self.idle = self.idle.saturating_add(ms);
        self.dark = if self.idle >= SLEEP_MS { (self.dark + (1000 * ms).div_ceil(FALL_MS)).min(1000) } else { self.dark.saturating_sub((1000 * ms).div_ceil(RISE_MS)) };
    }
    /// Light of the display, 0 to 1000.
    pub fn light(&self) -> u32 {
        1000 - self.dark
    }
    pub fn is_feeding(&self) -> bool {
        self.feed > 0
    }
}

impl Default for Desk {
    fn default() -> Self {
        Self::new()
    }
}

/// Reads of the 32 inputs, some milliseconds apart. A change counts when two
/// reads agree.
pub struct Keys {
    last: u32,
    down: u32,
}
impl Keys {
    pub const fn new() -> Self {
        Keys { last: 0, down: 0 }
    }
    /// `pressed`: bit n is input n of `INPUTS`. Returns the ones that just went down.
    pub fn read(&mut self, pressed: u32) -> impl Iterator<Item = u8> {
        let sure = !(pressed ^ self.last);
        self.last = pressed;
        let new = pressed & sure & !self.down;
        self.down = self.down & !sure | pressed & sure;
        (0..32).filter(move |i| new >> i & 1 != 0).map(|i| INPUTS[i])
    }
}
impl Default for Keys {
    fn default() -> Self {
        Self::new()
    }
}

/// A knob: the mean of 16 readings, and moves of less than 1 % do not count.
pub struct Knob {
    sum: u32,
    count: u8,
    value: f32,
}
impl Knob {
    pub const fn new(value: f32) -> Self {
        Knob { sum: 0, count: 0, value }
    }
    /// `v` is 0 to 4095. Returns 0 to 1.
    pub fn read(&mut self, v: u16) -> f32 {
        self.sum += v.min(4095) as u32;
        self.count += 1;
        if self.count == 16 {
            let new = self.sum as f32 / (16.0 * 4095.0);
            let end = !(0.01..=0.99).contains(&new);
            if (new - self.value).abs() > 0.01 || end {
                self.value = new;
            }
            (self.sum, self.count) = (0, 0);
        }
        self.value
    }
}
/// The middle of the right knob is the speed of the tune, the ends are 0.6 and 1.6.
pub fn speed(v: f32) -> f32 {
    if v < 0.5 { 0.6 + 0.8 * v } else { 1.0 + 1.2 * (v - 0.5) }
}
/// Ears hear steps of loudness, not of volts.
pub fn volume(v: f32) -> f32 {
    v * v
}
