//! The typewriter in a browser: the same tune, sound and paper as on the board.
//! The page only shows the paper, plays the samples and passes the keys on.
//!
//! Copyright (c) 2026 haruka_apps. MIT License.

#![no_std]

use signature_machine::{Desk, Name, Order, Player, Score, State, Tune, BACK, COLORS, H, INPUTS, LEVER, RATE, W};

/// Samples in one piece, and letters that the page can hand over.
const PIECE: usize = 1024;

static mut DESK: Desk = Desk::new();
static mut SCORE: Score = Score::EMPTY;
static mut PLAYER: Player = Player::new();
static mut SOUND: [f32; PIECE] = [0.0; PIECE];
static mut TEXT: [u8; 64] = [0; 64];
static mut RGBA: [u8; W * H * 4] = [0; W * H * 4];
static mut HEARD: Option<f32> = None;
// a second one for the clicks of the keys and for the WAV file
static mut SCORE2: Score = Score::EMPTY;
static mut PLAYER2: Player = Player::new();
static mut SOUND2: [f32; PIECE] = [0.0; PIECE];

macro_rules! the {
    // SAFETY: a page has one thread, and no function here calls another one of them.
    ($x:ident) => { unsafe { &mut *core::ptr::addr_of_mut!($x) } };
}

#[no_mangle]
pub extern "C" fn rate() -> u32 {
    RATE
}
#[no_mangle]
pub extern "C" fn piece() -> usize {
    PIECE
}
#[no_mangle]
pub extern "C" fn text() -> *mut u8 {
    the!(TEXT).as_mut_ptr()
}
#[no_mangle]
pub extern "C" fn begin() {
    the!(RGBA).chunks_mut(4).for_each(|c| c[3] = 255);
    the!(DESK).begin();
}

/// A key: a letter in ASCII, 8 = back, 1 = lever. Returns 0 nothing, 1 play,
/// 2 stop, or 64 + the MIDI note of a click.
#[no_mangle]
pub extern "C" fn press(key: u8) -> u32 {
    let d = the!(DESK);
    if !INPUTS.contains(&key) && key != LEVER && key != BACK {
        return 0;
    }
    match d.press(key) {
        Order::Nothing => 0,
        Order::Play => {
            if let Some(t) = d.tune() {
                the!(SCORE).write(t);
                the!(PLAYER).rewind();
                *the!(HEARD) = Some(0.0);
            }
            1
        }
        Order::Stop => 2,
        Order::Click(m) => 64 + m as u32,
    }
}
fn handed_over(n: usize) -> &'static str {
    core::str::from_utf8(&the!(TEXT)[..n.min(64)]).unwrap_or("")
}
#[no_mangle]
pub extern "C" fn set_name(n: usize) {
    the!(DESK).set_name(handed_over(n));
}
/// The name goes to `text()`.
#[no_mangle]
pub extern "C" fn name() -> usize {
    let b = the!(DESK).name().bytes();
    the!(TEXT)[..b.len()].copy_from_slice(b);
    b.len()
}
/// 0 typing, 1 playing, 2 over.
#[no_mangle]
pub extern "C" fn state() -> u32 {
    match the!(DESK).state() {
        State::Typing => 0,
        State::Playing => 1,
        State::Over => 2,
    }
}
/// The key and bar of the letter that sounds now would be nice to see: this is
/// the number of the note, or -1.
#[no_mangle]
pub extern "C" fn note() -> i32 {
    the!(DESK).now().map_or(-1, |n| n as i32)
}

/// The next samples of the tune.
#[no_mangle]
pub extern "C" fn sound(speed: f32) -> *const f32 {
    the!(PLAYER).play(the!(SCORE), speed, the!(SOUND));
    the!(SOUND).as_ptr()
}
/// Where `sound` has come to, in eighths, or -1 when it is over.
#[no_mangle]
pub extern "C" fn at() -> f32 {
    if the!(PLAYER).done(the!(SCORE)) { -1.0 } else { the!(PLAYER).at() }
}
/// What can be heard at this moment: the page plays a little later than it asks.
#[no_mangle]
pub extern "C" fn heard(at: f32) {
    *the!(HEARD) = (at >= 0.0).then_some(at);
}
#[no_mangle]
pub extern "C" fn tick(ms: u32) {
    the!(DESK).tick(ms, *the!(HEARD), the!(SCORE));
}

/// True when the paper has changed; then `paper()` has the picture.
#[no_mangle]
pub extern "C" fn printed() -> bool {
    let s = &mut the!(DESK).sheet;
    let a = core::mem::replace(&mut s.changed, signature_machine::Area::NONE);
    for y in a.y0 as usize..a.y1 as usize {
        for i in y * W + a.x0 as usize..y * W + a.x1 as usize {
            the!(RGBA)[i * 4..][..3].copy_from_slice(&COLORS[s.dots[i] as usize]);
        }
    }
    !a.is_empty()
}
#[no_mangle]
pub extern "C" fn paper() -> *const u8 {
    the!(RGBA).as_ptr()
}

/// A click by itself, `piece()` samples at a time.
#[no_mangle]
pub extern "C" fn click(midi: i8) {
    the!(SCORE2).keep(|_| false);
    the!(PLAYER2).rewind();
    the!(PLAYER2).click(midi);
}
/// Or a whole tune, to save it.
#[no_mangle]
pub extern "C" fn tape(n: usize) {
    the!(SCORE2).write(&Tune::of(Name::new(handed_over(n))));
    the!(PLAYER2).rewind();
}
#[no_mangle]
pub extern "C" fn sound2(speed: f32) -> *const f32 {
    the!(PLAYER2).play(the!(SCORE2), speed, the!(SOUND2));
    the!(SOUND2).as_ptr()
}
#[no_mangle]
pub extern "C" fn done2() -> bool {
    the!(PLAYER2).done(the!(SCORE2))
}

#[cfg(target_arch = "wasm32")]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    core::arch::wasm32::unreachable()
}
