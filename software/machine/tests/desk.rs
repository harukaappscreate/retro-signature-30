use signature_machine::*;

fn machine() -> (Box<Desk>, Box<Score>, Player) {
    let mut d = Box::new(Desk::new());
    d.begin();
    (d, Box::new(Score::EMPTY), Player::new())
}
fn typed(d: &mut Desk, s: &str) {
    s.bytes().for_each(|c| _ = d.press(c));
}
fn save(d: &Desk, name: &str) {
    if let Ok(dir) = std::env::var("PICTURES") {
        let mut o = format!("P6 {W} {H} 255\n").into_bytes();
        d.sheet.dots.iter().for_each(|c| o.extend(COLORS[*c as usize]));
        std::fs::write(format!("{dir}/{name}.ppm"), o).unwrap();
    }
}
/// Runs a tune to its end, or for some seconds, and looks at every picture.
fn run(d: &mut Desk, s: &mut Score, p: &mut Player, speed: f32, seconds: f32, mut look: impl FnMut(&Desk, f32)) {
    let mut out = [0.0; 256];
    for i in 0..(seconds * RATE as f32 / 256.0) as u32 {
        p.play(s, speed, &mut out);
        assert!(out.iter().all(|x| x.abs() < 0.95));
        let heard = (!p.done(s)).then(|| p.at());
        d.tick(8, heard, s);
        look(d, i as f32 * 256.0 / RATE as f32);
        if heard.is_none() {
            break;
        }
    }
}

/// The table in the hardware folder made the board. This program must agree.
#[test]
fn same_keys_as_the_board() {
    let j = std::fs::read_to_string(concat!(env!("CARGO_MANIFEST_DIR"), "/../../hardware/data/keymap.json")).unwrap();
    let mut n = 0;
    for (i, part) in j.split('{').skip(2).enumerate() {
        let f = |k: &str| part.split(&format!("\"{k}\": ")).nth(1).unwrap().split([',', '}', '\n']).next().unwrap().trim_matches('"').to_string();
        assert_eq!((f("chip"), f("port"), f("bit")), ((0x20 + i / 16).to_string(), (i % 16 / 8).to_string(), (i % 8).to_string()));
        let want = match f("key").as_str() {
            "LEVER" => LEVER,
            "BACK" => BACK,
            "SPACE" => b' ',
            k => k.as_bytes()[0],
        };
        assert_eq!(INPUTS[i], want);
        n += 1;
    }
    assert_eq!(n, 32);
}

#[test]
fn a_name_is_typed_played_and_replaced() {
    let (mut d, mut s, mut p) = machine();
    assert_eq!(d.press(LEVER), Order::Nothing, "nothing typed, nothing happens");
    assert_eq!(d.press(b'H'), Order::Click(81));
    typed(&mut d, "ARUKB");
    d.press(BACK);
    typed(&mut d, "A_APPS");
    assert_eq!(d.name().text(), "HARUKA_APPS");
    save(&d, "typed");
    assert_eq!(d.press(LEVER), Order::Play);
    s.write(d.tune().unwrap());
    let (mut most, mut red) = (0, 0);
    run(&mut d, &mut s, &mut p, 1.0, 60.0, |d, t| {
        let n = d.sheet.dots.iter().filter(|c| **c >> 4 == 2 && **c & 15 > 0).count();
        most = most.max(n);
        red += (n > 0) as u32;
        if (6.0..6.005).contains(&t) {
            save(d, "playing");
        }
    });
    assert!(most > 0 && most < 80, "one red note at a time: {most} dots");
    assert!(red > 1000);
    assert_eq!(d.state(), State::Over);
    assert!(d.sheet.dots.iter().all(|c| *c >> 4 != 2), "at the end nothing is red");
    save(&d, "over");
    // the next letter brings a new sheet
    d.press(b'B');
    assert_eq!((d.name().text(), d.state()), ("B", State::Typing));
    let mut n = 0;
    while d.is_feeding() {
        d.tick(20, None, &s);
        n += 20;
        if n == 160 {
            save(&d, "feeding");
        }
    }
    assert!((340..=380).contains(&n), "the paper takes {n} ms");
    let (mut e, _, _) = machine();
    e.press(b'B');
    assert!(d.sheet.dots == e.sheet.dots, "the new sheet is like a first one");
}

#[test]
fn the_paper_is_the_same_whichever_way_it_was_reached() {
    // drawn note by note while it plays, or all at once: no traces are left
    let (mut d, mut s, mut p) = machine();
    for n in ["ADA LOVELACE", "BO", "RETRO", "_.-", "ABCDEFGHIJKLMNOP"] {
        d.set_name(n);
        d.press(LEVER);
        s.write(d.tune().unwrap());
        p.rewind();
        run(&mut d, &mut s, &mut p, 1.6, 60.0, |_, _| ());
        let whole = d.sheet.dots;
        d.press(LEVER);
        assert_eq!(d.press(LEVER), Order::Stop);
        assert!(whole == d.sheet.dots, "{n}");
        save(&d, &format!("name{}", n.len()));
    }
}

#[test]
fn stop_and_type_while_it_plays() {
    let (mut d, mut s, mut p) = machine();
    typed(&mut d, "RETRO JAM");
    d.press(LEVER);
    s.write(d.tune().unwrap());
    run(&mut d, &mut s, &mut p, 1.0, 3.0, |_, _| ());
    assert_eq!(d.state(), State::Playing);
    assert_eq!(d.press(b'X'), Order::Click(72), "a letter is a click, and the tune stops with it");
    assert_eq!(d.state(), State::Typing);
    p.stop();
    let mut out = [0.0; 6400];
    p.play(&s, 1.0, &mut out);
    assert!(p.done(&s) && out[3200..].iter().all(|x| x.abs() < 0.02), "it is quiet after 0.1 s");
}

#[test]
fn sixteen_letters_and_no_more() {
    let (mut d, ..) = machine();
    typed(&mut d, "ABCDEFGHIJKLMNOPQRS");
    assert_eq!(d.name().text(), "ABCDEFGHIJKLMNOP");
    typed(&mut d, "\x08\x08  \u{1}");
    assert_eq!(d.name().text(), "ABCDEFGHIJKLMN ");
}

#[test]
fn the_light_goes_down_and_up_slowly() {
    let (mut d, s, _) = machine();
    let mut last = 1000;
    for _ in 0..SLEEP_MS / 10 + 400 {
        d.tick(10, None, &s);
        assert!(last - d.light() <= 5, "2 s down");
        last = d.light();
    }
    assert_eq!(last, 0);
    d.press(b'A');
    let mut n = 0;
    while d.light() < 1000 {
        d.tick(10, None, &s);
        n += 10;
    }
    assert!((290..=310).contains(&n), "{n} ms up");
}

#[test]
fn keys_and_knobs() {
    let mut k = Keys::new();
    let mut hit = |v: u32| k.read(v).collect::<Vec<_>>();
    assert_eq!(hit(1 << 1), [], "one read is not enough");
    assert_eq!(hit(1 << 1), [b'Q']);
    assert_eq!(hit(1 << 1), [], "held is not pressed again");
    assert_eq!(hit(1 << 1 | 1 << 2), []);
    assert_eq!(hit(1 << 1 | 1 << 2), [b'A'], "a second key while the first is held");
    assert_eq!(hit(0), []);
    assert_eq!(hit(1 << 1), [], "a bounce");
    assert_eq!(hit(0), []);
    let mut n = Knob::new(0.5);
    (0..16).for_each(|_| _ = n.read(4095));
    assert_eq!(n.read(4095), 1.0);
    let mut n = Knob::new(0.5);
    (0..160).for_each(|i| assert_eq!(n.read(2047 + i % 30), 0.5, "small moves do not count"));
    assert!((speed(0.0) - 0.6).abs() < 1e-6 && (speed(0.5) - 1.0).abs() < 1e-6 && (speed(1.0) - 1.6).abs() < 1e-6);
}
