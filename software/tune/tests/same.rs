//! The same tunes as the first draft in JavaScript, note by note.
use signature_tune::{Name, Tune};

#[test]
fn same_tunes() {
    let mut n = 0;
    for l in include_str!("vectors.txt").lines() {
        let f: Vec<&str> = l.split('|').collect();
        let name = Name::new(f[0]);
        let t = Tune::of(name);
        let s = t.style;
        let got = [
            f[0].to_string(),
            name.text().to_string(),
            name.number().to_string(),
            t.key().name.to_string(),
            (t.minor as u8).to_string(),
            t.key().midi.to_string(),
            t.bpm.to_string(),
            format!("{} {} {} {} {}", s.lead, s.bass, s.arp, s.drum, s.swing as u8),
            t.chords.map(|c| c.to_string()).join(" "),
            t.notes().iter().map(|n| format!("{},{},{},{}", n.at, n.len, n.step, n.midi)).collect::<Vec<_>>().join(" "),
        ];
        assert_eq!(got.to_vec(), f, "{}", f[0]);
        n += 1;
    }
    println!("{n} names");
    assert!(n >= 30);
}
