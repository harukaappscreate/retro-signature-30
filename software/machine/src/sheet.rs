//! The paper: 240 x 320 dots, one page of music. A dot is a number, its color
//! is in `COLORS`. Nothing blinks: a dot only changes when there is news.

use crate::font::{DOTS, GLYPHS, SIZES};
use signature_tune::{Name, Note, Tune};

pub const W: usize = 240;
pub const H: usize = 320;
pub const PAPER: u8 = 0;
pub const INK: u8 = 0;
pub const SOFT: u8 = 1;
pub const RED: u8 = 2;
pub const LINE: u8 = 3;

const fn mix(a: u32, b: u32, k: u32) -> u32 {
    (a * (15 - k) + b * k + 7) / 15
}
/// Four pens on paper, 16 shades of each: pen * 16 + shade.
pub const COLORS: [[u8; 3]; 64] = {
    let paper = [0xf4, 0xec, 0xd6];
    let pens = [[0x26, 0x24, 0x2a], [0x7d, 0x73, 0x62], [0xb0, 0x48, 0x34], [0xa3, 0x9a, 0x86]];
    let mut o = [[0; 3]; 64];
    let mut i = 0;
    while i < 64 {
        let mut k = 0;
        while k < 3 {
            o[i][k] = mix(paper[k], pens[i / 16][k], i as u32 % 16) as u8;
            k += 1;
        }
        i += 1;
    }
    o
};
/// The same colors as the display wants them, high byte first.
pub const COLORS_565: [[u8; 2]; 64] = {
    let mut o = [[0; 2]; 64];
    let mut i = 0;
    while i < 64 {
        let c = COLORS[i];
        let v = (c[0] as u16 >> 3) << 11 | (c[1] as u16 >> 2) << 5 | c[2] as u16 >> 3;
        o[i] = v.to_be_bytes();
        i += 1;
    }
    o
};

/// Left, top, right, bottom; right and bottom are outside.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Area {
    pub x0: u16,
    pub y0: u16,
    pub x1: u16,
    pub y1: u16,
}
impl Area {
    pub const NONE: Area = Area { x0: 0, y0: 0, x1: 0, y1: 0 };
    pub const ALL: Area = Area { x0: 0, y0: 0, x1: W as u16, y1: H as u16 };
    pub fn is_empty(&self) -> bool {
        self.x0 >= self.x1 || self.y0 >= self.y1
    }
    pub fn with(self, o: Area) -> Area {
        if self.is_empty() {
            return o;
        }
        Area { x0: self.x0.min(o.x0), y0: self.y0.min(o.y0), x1: self.x1.max(o.x1), y1: self.y1.max(o.y1) }
    }
}

pub struct Sheet {
    pub dots: [u8; W * H],
    pub changed: Area,
    /// Everything is drawn this much lower, and only from `top` on: a new page
    /// that comes in from below.
    shift: i32,
    top: i32,
}

/// First line of the first staff, from one staff to the next, from line to line.
const Y0: i32 = 78;
const STAFF: i32 = 60;
const GAP: i32 = 7;
const X0: i32 = 14;

impl Sheet {
    pub const fn new() -> Self {
        // all zeros, so that it takes no room in the program
        Sheet { dots: [PAPER; W * H], changed: Area::NONE, shift: 0, top: 0 }
    }

    fn dot(&mut self, x: i32, y: i32, pen: u8, shade: u8) {
        let y = y + self.shift;
        if shade > 0 && (0..W as i32).contains(&x) && (self.top..H as i32).contains(&y) {
            let d = &mut self.dots[y as usize * W + x as usize];
            // where two letters or a line and a note touch, the darker one stays
            if shade >= *d % 16 || pen != *d / 16 {
                *d = pen * 16 + shade;
            }
        }
    }
    fn touch(&mut self, x0: i32, y0: i32, x1: i32, y1: i32) {
        let c = |v: i32, m: usize| v.clamp(0, m as i32) as u16;
        let (y0, y1) = ((y0 + self.shift).max(self.top), y1 + self.shift);
        let a = Area { x0: c(x0, W), y0: c(y0, H), x1: c(x1, W), y1: c(y1, H) };
        if !a.is_empty() {
            self.changed = self.changed.with(a);
        }
    }
    fn fill(&mut self, x: i32, y: i32, w: i32, h: i32, pen: u8) {
        for v in y..y + h {
            for u in x..x + w {
                self.dot(u, v, pen, 15);
            }
        }
        self.touch(x, y, x + w, y + h);
    }
    fn clear(&mut self, y0: i32, y1: i32) {
        for y in (y0 + self.shift).max(self.top)..(y1 + self.shift).min(H as i32) {
            self.dots[y as usize * W..][..W].fill(PAPER);
        }
        self.touch(0, y0, W as i32, y1);
    }

    /// `size` is a line of `SIZES`. `y` is the middle of the line.
    fn text(&mut self, s: &[u8], size: usize, y: i32, pen: u8) {
        let z = &SIZES[size];
        let all = &GLYPHS[z.first as usize..][..z.count as usize];
        let find = |c: &u8| all.iter().find(|g| g.letter == *c);
        let wide: i32 = s.iter().filter_map(find).map(|g| g.step as i32).sum();
        let mut x = (W as i32 * 16 - wide) / 2;
        for g in s.iter().filter_map(find) {
            let (gx, gy) = (((x + 8) >> 4) + g.x as i32, y + z.base as i32 + g.y as i32);
            for i in 0..g.w as usize * g.h as usize {
                let shade = DOTS[g.at as usize + i / 2] >> (i % 2 * 4) & 15;
                self.dot(gx + (i % g.w as usize) as i32, gy + (i / g.w as usize) as i32, pen, shade);
            }
            x += g.step as i32;
        }
    }

    /// The name, or a hint, at the top.
    pub fn name(&mut self, n: &Name) {
        self.clear(8, 46);
        if n.is_empty() {
            self.text(b"TYPE A NAME", 4, 28, SOFT);
        } else {
            let size = match n.bytes().len() {
                0..=9 => 0,
                10..=11 => 1,
                12..=13 => 2,
                _ => 3,
            };
            self.text(n.bytes(), size, 28, INK);
        }
    }

    /// Key and speed.
    pub fn title(&mut self, t: Option<&Tune>) {
        self.clear(46, 60);
        let Some(t) = t else { return };
        let mut s = [b' '; 20];
        let mut n = 0;
        let bpm = t.bpm;
        let digits = [(bpm / 100) as u8 + b'0', (bpm / 10 % 10) as u8 + b'0', (bpm % 10) as u8 + b'0'];
        for part in [t.key().name.as_bytes(), if t.minor { b" minor    = " } else { b" major    = " }, &digits] {
            s[n..n + part.len()].copy_from_slice(part);
            n += part.len();
        }
        self.text(&s[..n], 5, 52, SOFT);
        // the little note before the "=": where that is depends on the widths of the letters
        let z = &SIZES[5];
        let step = |c: &u8| GLYPHS[z.first as usize..][..z.count as usize].iter().find(|g| g.letter == *c).map_or(0, |g| g.step as i32);
        let wide: i32 = s[..n].iter().map(step).sum();
        let before: i32 = s[..n].iter().take_while(|c| **c != b'=').map(step).sum();
        let x = ((W as i32 * 16 - wide) / 2 + before) / 16 - 8;
        for (y, a, b) in [(54, 0, 3), (55, -1, 3), (56, -1, 3), (57, 0, 2)] {
            self.fill(x + a, y, b - a + 1, 1, SOFT);
        }
        self.fill(x + 3, 46, 1, 9, SOFT);
    }

    pub fn staves(&mut self) {
        for r in 0..4 {
            let y = Y0 + r * STAFF;
            for l in 0..5 {
                self.fill(X0, y + l * GAP, W as i32 - 2 * X0, 1, LINE);
            }
            for x in [X0, W as i32 / 2, W as i32 - X0] {
                self.fill(x, y, 1, 4 * GAP + 1, LINE);
            }
        }
    }

    /// One note, printed as an old printer would do it.
    pub fn note(&mut self, t: &Tune, q: &Note, pen: u8) {
        let (row, k) = (q.at as i32 >> 4, q.at as i32 & 15);
        let foot = Y0 + row * STAFF + 4 * GAP;
        let p = t.key().letter + q.step - 2 + t.place();
        // 13.25 dots for an eighth
        let x = X0 + 9 + (k * 53 + 2) / 4 + if k > 7 { 2 } else { 0 };
        // Math.round of half a gap: up at .5, as in the browser
        let y = foot - (p * GAP).div_euclid(2);
        let mut l = -2;
        while l >= p {
            self.fill(x - 6, foot - l * GAP / 2, 13, 1, LINE);
            l -= 2;
        }
        l = 10;
        while l <= p {
            self.fill(x - 6, foot - l * GAP / 2, 13, 1, LINE);
            l += 2;
        }
        let open = q.len >= 4;
        for (j, (a, b)) in [(-2, 2), (-3, 3), (-4, 4), (-4, 4), (-3, 3), (-2, 2)].into_iter().enumerate() {
            let yy = y - 3 + j as i32;
            if open && (1..5).contains(&j) {
                self.fill(x + a, yy, 2, 1, pen);
                self.fill(x + b - 1, yy, 2, 1, pen);
            } else {
                self.fill(x + a, yy, b - a + 1, 1, pen);
            }
        }
        let up = p < 4;
        let (sx, sy) = if up { (x + 3, y - 20) } else { (x - 4, y + 1) };
        self.fill(sx, sy, 1, 20, pen);
        if q.len == 1 {
            for j in 0..7 {
                self.fill(sx + 1 + j / 2, if up { sy + j } else { sy + 19 - j }, 2, 1, pen);
            }
        }
        if matches!(q.len, 3 | 6 | 7) {
            self.fill(x + 7, y - 1, 2, 2, pen);
        }
    }

    /// A clean sheet with staves.
    pub fn blank(&mut self, n: &Name) {
        self.clear(0, H as i32);
        self.staves();
        self.name(n);
    }

    /// Moves the picture up by `by` and draws the new page below, of which
    /// `left` rows are still missing at the end.
    pub fn feed(&mut self, by: usize, left: usize, n: &Name) {
        self.dots.copy_within(by * W.., 0);
        (self.shift, self.top) = (left as i32, (H - by) as i32);
        self.blank(n);
        (self.shift, self.top) = (0, 0);
        self.changed = Area::ALL;
    }
}

impl Default for Sheet {
    fn default() -> Self {
        Self::new()
    }
}
