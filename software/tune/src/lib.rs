//! A name becomes a tune of eight bars. Whole numbers only, so it is the same
//! tune on every machine. The letters of the name are the notes of the first
//! two bars, the way composers have hidden names in music for a long time.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

pub const MAX_NAME: usize = 16;
/// Lowest and highest step of the scale that stays on the staff. 0 = the tonic.
const LO: i32 = -3;
const HI: i32 = 9;

/// What was typed, in capitals, without anything a typewriter does not have.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Name {
    chars: [u8; MAX_NAME],
    len: u8,
}

impl Name {
    pub const EMPTY: Name = Name { chars: [0; MAX_NAME], len: 0 };
    pub fn new(s: &str) -> Name {
        let mut n = Name::EMPTY;
        s.bytes().for_each(|c| _ = n.push(c));
        n
    }
    /// False when there is no room, or the machine has no such key.
    pub fn push(&mut self, c: u8) -> bool {
        let c = c.to_ascii_uppercase();
        let ok = matches!(c, b'A'..=b'Z' | b'.' | b'_' | b'-') || c == b' ' && self.bytes().last() != Some(&b' ');
        if !ok || self.len as usize == MAX_NAME {
            return false;
        }
        self.chars[self.len as usize] = c;
        self.len += 1;
        true
    }
    pub fn pop(&mut self) -> bool {
        let any = self.len > 0;
        self.len -= any as u8;
        any
    }
    pub fn bytes(&self) -> &[u8] {
        &self.chars[..self.len as usize]
    }
    pub fn text(&self) -> &str {
        core::str::from_utf8(self.bytes()).unwrap_or("")
    }
    pub fn is_empty(&self) -> bool {
        self.len == 0
    }
    /// FNV-1a. Key, speed, mood and everything around the melody follow from this number.
    pub fn number(&self) -> u32 {
        self.bytes().iter().fold(0x811c_9dc5, |h, c| (h ^ *c as u32).wrapping_mul(0x0100_0193))
    }
}

struct Dice(u32);
impl Dice {
    fn new(seed: u32) -> Self {
        let mut d = Dice(seed | 1);
        (0..4).for_each(|_| _ = d.next());
        d
    }
    fn next(&mut self) -> u32 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 17;
        self.0 ^= self.0 << 5;
        self.0
    }
    fn of(&mut self, n: u32) -> usize {
        ((self.next() >> 16) % n) as usize
    }
}

/// Letters in rows of seven: A H O V = la, B I P W = si, C J Q X = do, and so on.
pub const fn step_of(letter: u8) -> i32 {
    (letter as i32 - 65 + 5) % 7
}

pub struct Key {
    pub name: &'static str,
    pub midi: i32,
    /// Line or space of the tonic on the staff, C = 0.
    pub letter: i32,
}
const KEYS: [Key; 7] = [
    Key { name: "C", midi: 72, letter: 0 },
    Key { name: "D", midi: 74, letter: 1 },
    Key { name: "Eb", midi: 75, letter: 2 },
    Key { name: "F", midi: 77, letter: 3 },
    Key { name: "G", midi: 67, letter: 4 },
    Key { name: "A", midi: 69, letter: 5 },
    Key { name: "Bb", midi: 70, letter: 6 },
];
const SPEEDS: [u32; 8] = [108, 116, 120, 126, 132, 138, 144, 152];
const MAJOR: [i32; 7] = [0, 2, 4, 5, 7, 9, 11];
const MINOR: [i32; 7] = [0, 2, 3, 5, 7, 8, 10];

/// Where the letters begin, in eighths over two bars, by number of letters.
const RHYTHM: [[&[u8]; 4]; 5] = [
    [&[0, 3, 6, 8], &[0, 4, 6, 8], &[0, 2, 4, 8], &[0, 3, 8, 11]],
    [&[0, 3, 6, 8, 12], &[0, 2, 4, 8, 12], &[0, 4, 6, 8, 12], &[0, 3, 4, 8, 11]],
    [&[0, 2, 4, 6, 8, 12], &[0, 3, 6, 8, 11, 12], &[0, 3, 4, 8, 11, 12], &[0, 2, 4, 8, 10, 12]],
    [&[0, 2, 4, 6, 8, 10, 12], &[0, 3, 6, 8, 10, 11, 12], &[0, 2, 3, 4, 8, 10, 12], &[0, 3, 4, 6, 8, 11, 12]],
    [&[0, 2, 4, 6, 8, 10, 12, 14], &[0, 3, 4, 6, 8, 11, 12, 14], &[0, 2, 3, 4, 8, 10, 11, 12], &[0, 2, 4, 6, 8, 10, 11, 12]],
];
/// Up to three letters fill one bar, and are said twice.
const SHORT: [[&[u8]; 2]; 3] = [[&[0], &[0]], [&[0, 4], &[0, 3]], [&[0, 3, 6], &[0, 2, 4]]];
/// Points for a chord after another one: I ii iii IV V vi.
const NEXT: [[i32; 6]; 6] = [[0, 4, 2, 8, 8, 7], [1, -6, 0, 2, 10, 2], [0, 2, -6, 6, 2, 8], [6, 4, 0, -2, 8, 3], [9, -4, 1, 2, -2, 8], [2, 7, 3, 8, 6, -4]];
const START: [i32; 6] = [8, 0, -6, 3, 0, 5];
const HOME: [&[(u8, i32)]; 4] = [&[(8, 2), (10, 1), (12, 0)], &[(8, 4), (10, 6), (12, 7)], &[(8, 1), (12, 0)], &[(8, 3), (9, 2), (10, 1), (12, 0)]];

/// A list that needs no memory from anywhere.
#[derive(Clone, Copy)]
struct List<T: Copy, const N: usize>([T; N], usize);
impl<T: Copy, const N: usize> List<T, N> {
    fn new(zero: T) -> Self {
        List([zero; N], 0)
    }
    fn push(&mut self, v: T) {
        self.0[self.1] = v;
        self.1 += 1;
    }
    fn all(&self) -> &[T] {
        &self.0[..self.1]
    }
}
type Bars = List<u8, 8>;
type Steps = List<i32, 8>;

/// Start and length in eighths, step of the scale, and the note as MIDI counts it.
#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub struct Note {
    pub at: u8,
    pub len: u8,
    pub step: i32,
    pub midi: i32,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub struct Style {
    pub lead: u8,
    pub bass: u8,
    pub arp: u8,
    pub drum: u8,
    pub swing: bool,
}

/// Four times two bars of up to eight notes, and the way home.
pub const MOST_NOTES: usize = 32;

#[derive(Clone, Copy)]
pub struct Tune {
    pub name: Name,
    pub minor: bool,
    key: u8,
    pub bpm: u32,
    pub style: Style,
    /// One for each bar, 0 = I to 5 = vi.
    pub chords: [u8; 8],
    notes: List<Note, MOST_NOTES>,
}

/// The same letter in the octave that is closest to the last note, on the staff.
fn near(step: i32, last: i32) -> i32 {
    (-2..=2).map(|o| step + 7 * o).filter(|x| (LO..=HI).contains(x)).min_by_key(|x| (x - last).abs() * 10 + (x - 3).abs() * 3).unwrap_or(0)
}
pub fn in_chord(step: i32, chord: i32) -> bool {
    matches!((step - chord).rem_euclid(7), 0 | 2 | 4)
}
fn to_chord(step: i32, chord: i32) -> i32 {
    [0, -1, 1, -2, 2].into_iter().map(|s| step + s).find(|x| in_chord(*x, chord) && (LO..=HI).contains(x)).unwrap_or(step)
}
fn rhythm(letters: usize, k: usize) -> Bars {
    let mut o = Bars::new(0);
    if letters <= 3 {
        let r = SHORT[letters - 1][k % 2];
        r.iter().for_each(|s| o.push(*s));
        r.iter().for_each(|s| o.push(*s + 8));
    } else {
        RHYTHM[letters - 4][k % 4].iter().for_each(|s| o.push(*s));
    }
    o
}
fn melody(word: &[u8], mut last: i32) -> Steps {
    let mut o = Steps::new(0);
    for _ in 0..if word.len() <= 3 { 2 } else { 1 } {
        for c in word {
            last = near(step_of(*c), last);
            o.push(last);
        }
    }
    o
}

impl Tune {
    pub fn of(name: Name) -> Tune {
        let mut words = name.bytes().split(|c| !c.is_ascii_uppercase()).filter(|w| !w.is_empty());
        let (mut first, mut second) = (words.next().unwrap_or(b"A"), words.next().unwrap_or(b""));
        if second.is_empty() && first.len() > 8 {
            second = &first[8..];
        }
        (first, second) = (&first[..first.len().min(8)], &second[..second.len().min(8)]);

        let mut d = Dice::new(name.number());
        let (minor, key, bpm) = (d.of(5) < 2, d.of(7) as u8, SPEEDS[d.of(8)]);
        let style = Style { lead: d.of(3) as u8, bass: d.of(5) as u8, arp: d.of(3) as u8, drum: d.of(4) as u8, swing: d.of(4) == 0 };

        // The first line is the name itself.
        let k = d.of(4);
        let (ra, a) = (rhythm(first.len(), k), melody(first, 3));
        // The second is the same shape, a step or two away.
        let shifts = [[1, -1, 2, -2], [-1, 1, -2, 2], [2, 1, -1, -2], [-2, -1, 1, 2]][d.of(4)];
        let (top, low) = (*a.all().iter().max().unwrap(), *a.all().iter().min().unwrap());
        let up = shifts.into_iter().find(|u| top + u <= HI && low + u >= LO).unwrap_or(0);
        // The third is the second word, or the first one upside down.
        let mut last = (a.all()[a.1 - 1] + up).clamp(3, 6);
        let (rb, b);
        if second.is_empty() {
            rb = rhythm(first.len(), k + 1 + d.of(3));
            let mut o = Steps::new(0);
            for x in a.all() {
                last = near((2 * a.0[0] - x + 2).rem_euclid(7), last);
                o.push(last);
            }
            b = o;
        } else {
            rb = rhythm(second.len(), k + 1 + d.of(3));
            b = melody(second, last);
        }
        let mut t = Tune { name, minor, key, bpm, style, chords: [0; 8], notes: List::new(Note::default()) };
        t.line(0, ra.all(), a.all(), 0);
        t.line(2, ra.all(), a.all(), up);
        t.line(4, rb.all(), b.all(), 0);
        // The last one is the name again, then the way home.
        let cut = ra.all().iter().filter(|s| **s < 8).count();
        t.line(6, &ra.all()[..cut], &a.all()[..cut], 0);
        t.notes.0[t.notes.1 - 1].len = 8 - ra.0[cut - 1];
        let home = HOME[d.of(4)];
        let (h0, h1, last) = (home[0].1, home[home.len() - 1].1, a.0[cut - 1]);
        let shift = if h0 + 7 <= HI + 1 && (h0 + 7 - last).abs() < (h0 - last).abs() && h1 != 7 {
            7
        } else if h1 == 7 && (h0 - 7 - last).abs() < (h0 - last).abs() && h0 - 7 >= LO {
            -7
        } else {
            0
        };
        for (i, (s, step)) in home.iter().enumerate() {
            t.notes.push(Note { at: 48 + s, len: home.get(i + 1).map_or(16, |n| n.0) - s, step: step + shift, midi: 0 });
        }

        t.chords = t.harmony();
        // After the first two bars, long notes on the beat step onto the chord.
        for i in 0..t.notes.1 {
            let n = t.notes.0[i];
            if (16..48).contains(&n.at) && (n.at % 8 == 0 || n.len >= 4) {
                t.notes.0[i].step = to_chord(n.step, t.chord_at(n.at));
            }
        }
        let v = t.notes.all().iter().rposition(|n| n.at < 32).unwrap();
        t.notes.0[v].step = to_chord(t.notes.0[v].step, t.chords[3] as i32);
        for i in 0..t.notes.1 {
            t.notes.0[i].midi = t.pitch(t.notes.0[i].step, t.notes.0[i].at);
        }
        t
    }

    fn line(&mut self, bar: u8, rhythm: &[u8], steps: &[i32], up: i32) {
        for (i, (s, step)) in rhythm.iter().zip(steps).enumerate() {
            self.notes.push(Note { at: bar * 8 + s, len: rhythm.get(i + 1).unwrap_or(&16) - s, step: step + up, midi: 0 });
        }
    }

    /// The path of eight chords that fits the melody best.
    fn harmony(&self) -> [u8; 8] {
        let fit = |bar: i32, chord: i32| -> i32 {
            self.notes().iter().map(|n| {
                let (s, e) = ((n.at as i32).max(bar * 8), ((n.at + n.len) as i32).min(bar * 8 + 8));
                let w = (e - s).max(0) * if n.at % 4 == 0 && n.at as i32 >= bar * 8 { 3 } else { 2 };
                if in_chord(n.step, chord) { w } else { -w }
            }).sum()
        };
        let (mut score, mut from) = ([[0i32; 6]; 8], [[0u8; 6]; 8]);
        for bar in 0..8 {
            for c in 0..6 {
                let mut f = fit(bar as i32, c as i32);
                match (bar, c) {
                    (3, 4) => f += 60,
                    (3, 3) => f += 44,
                    (7, 4) => f = 50,
                    (7, _) => f = -500,
                    (6, 3 | 1) => f += 4,
                    _ => {}
                }
                f -= if c == 2 { 4 } else { 0 } + if self.minor && c == 1 { 8 } else { 0 };
                if bar == 0 {
                    score[0][c] = f + START[c];
                    continue;
                }
                let (mut best, mut way) = (i32::MIN, 0);
                for p in 0..6 {
                    let v = score[bar - 1][p] + NEXT[p][c];
                    if v > best {
                        (best, way) = (v, p as u8);
                    }
                }
                (score[bar][c], from[bar][c]) = (best + f, way);
            }
        }
        let (mut c, mut o) = (4u8, [0; 8]);
        for bar in (0..8).rev() {
            o[bar] = c;
            c = from[bar][c as usize];
        }
        o
    }

    pub fn notes(&self) -> &[Note] {
        self.notes.all()
    }
    pub fn key(&self) -> &'static Key {
        &KEYS[self.key as usize]
    }
    /// The last half bar is home.
    pub fn chord_at(&self, eighth: u8) -> i32 {
        if eighth >= 60 { 0 } else { self.chords[eighth as usize >> 3] as i32 }
    }
    /// A step of the scale as a MIDI note. In minor, the seventh goes up over V.
    pub fn pitch(&self, step: i32, eighth: u8) -> i32 {
        let (o, k) = (step.div_euclid(7), step.rem_euclid(7));
        self.key().midi + 12 * o + if self.minor { MINOR } else { MAJOR }[k as usize] + (self.minor && k == 6 && self.chord_at(eighth) == 4) as i32
    }
    /// The staff has room for the notes: this many lines and spaces up or down.
    pub fn place(&self) -> i32 {
        // Math.round((4.2 - mean) / 7) * 7, in whole numbers
        let n = self.notes();
        let (sum, len) = (n.iter().map(|n| self.key().letter + n.step - 2).sum::<i32>(), n.len() as i32);
        (2 * (42 * len - 10 * sum) + 70 * len).div_euclid(140 * len) * 7
    }
}
