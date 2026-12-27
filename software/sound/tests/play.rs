//! The sound without ears: loudness, timing, silence.
use signature_sound::{Player, Score, Voice, LENGTH, RATE};
use signature_tune::{Name, Tune};

fn score(name: &str) -> Box<Score> {
    let mut s = Box::new(Score::EMPTY);
    s.write(&Tune::of(Name::new(name)));
    s
}
fn all(s: &Score, speed: f32) -> Vec<f32> {
    let (mut p, mut o) = (Player::new(), vec![]);
    while !p.done(s) {
        let mut b = [0.0; 256];
        p.play(s, speed, &mut b);
        o.extend(b);
        assert!(o.len() < RATE as usize * 90);
    }
    // the filters need a moment to calm down
    let n = o.len();
    o.resize(n + RATE as usize / 10, 0.0);
    p.play(s, speed, &mut o[n..]);
    o
}

/// `loudness.txt` comes from the first draft in JavaScript: one number for
/// every 20 ms of four tunes, before its last step (which makes all equally loud).
#[test]
fn as_loud_as_the_draft_at_every_moment() {
    for l in include_str!("loudness.txt").lines() {
        let (name, v) = l.split_once('|').unwrap();
        let want: Vec<f32> = (0..v.len() / 2).map(|i| u8::from_str_radix(&v[2 * i..][..2], 16).unwrap() as f32 / 400.0).collect();
        let out = all(&score(name), 1.0);
        let got: Vec<f32> = out.chunks(640).map(|c| (c.iter().map(|x| x * x).sum::<f32>() / 640.0).sqrt() / 0.93).collect();
        let off = want.iter().zip(&got).map(|(a, b)| (a - b).abs()).sum::<f32>() / want.iter().sum::<f32>();
        println!("{name}: differs by {:.1} %", off * 100.0);
        assert!(off < 0.03);
    }
}

#[test]
fn never_too_loud_and_quiet_at_the_end() {
    let mut most = 0f32;
    for n in ["HARUKA_APPS", "HARUKA", "BACH", "ALICE", "BO", "A", "ZZZZZZZZZZZZZZZZ", "RETRO JAM", "_.-", "QUEUE", "MISSISSIPPI", "ADA LOVELACE", "TYPE.WRITER", "GRACE HOPPER"] {
        let out = all(&score(n), 1.0);
        most = out.iter().fold(most, |m, x| m.max(x.abs()));
        assert!(out[out.len() - 256..].iter().all(|x| x.abs() < 0.01), "{n}");
        // from one sample to the next never more than a square wave needs
        let jump = out.windows(2).fold(0f32, |m, w| m.max((w[1] - w[0]).abs()));
        assert!(jump < 0.6, "{n}: {jump}");
    }
    println!("loudest {most:.3}");
    assert!((0.5..0.85).contains(&most));
}

/// The place in the tune must not drift: 128 eighths take 128 eighths.
#[test]
fn keeps_time() {
    for (n, speed) in [("HARUKA_APPS", 1.0), ("RETRO", 0.6), ("BO", 1.6)] {
        let t = Tune::of(Name::new(n));
        let s = score(n);
        let mut p = Player::new();
        let mut b = [0.0; 1];
        let mut i = 0u32;
        while p.at() < LENGTH {
            p.play(&s, speed, &mut b);
            i += 1;
        }
        let want = LENGTH * 30.0 / (t.bpm as f32 * speed) * RATE as f32;
        assert!((i as f32 / want - 1.0).abs() < 1e-4, "{n}: {i} samples, not {want}");
    }
}

#[test]
fn stop_is_soft_and_quick() {
    let s = score("HARUKA");
    let mut p = Player::new();
    let mut b = vec![0.0; RATE as usize * 5];
    p.play(&s, 1.0, &mut b);
    p.stop();
    let mut c = vec![0.0; RATE as usize / 10];
    p.play(&s, 1.0, &mut c);
    assert!(p.done(&s));
    assert!((c[0] - b[b.len() - 1]).abs() < 0.2, "no click");
    assert!(c[1600..].iter().all(|x| x.abs() < 0.02));
}

#[test]
fn a_click_is_a_note_and_has_room() {
    let s = Box::new(Score::EMPTY);
    let mut p = Player::new();
    (0..40).for_each(|i| p.click(60 + i % 30)); // more than there are places
    p.rewind();
    p.click(69);
    let mut b = vec![0.0; 3200];
    p.play(&s, 1.0, &mut b);
    let up = b[200..2600].windows(2).filter(|w| w[0] <= 0.0 && w[1] > 0.0).count();
    assert!((31..=35).contains(&up), "440 Hz for 75 ms is 33 waves, not {up}");
}

#[test]
fn every_voice_plays() {
    for v in [Voice::Lead, Voice::Echo, Voice::Bass, Voice::Kick, Voice::Hat] {
        let mut s = score("HARUKA");
        s.keep(|x| x == v);
        assert!(all(&s, 1.6).iter().any(|x| x.abs() > 0.01), "{v:?}");
    }
}
