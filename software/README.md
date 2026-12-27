# Tune, sound, paper and keys

| Folder | |
|---|---|
| `tune` | Rust, `no_std`, whole numbers only. A name becomes a tune of eight bars |
| `sound` | Four voices and a drum. `Score` is the list of all sounds, `Player` turns it into samples, a few at a time, and the speed may change while it plays |
| `machine` | What the keys and the lever do, the paper (240 x 320 dots), the light, clean presses and knobs. It knows neither the ESP32-S3 nor the browser |
| `web`, `page` | The page. `web` is the program above as WebAssembly, `page/app.js` shows the machine in 3D with [three.js](https://threejs.org) |

`build.sh` runs the tests, `build.sh web` also makes `../docs/index.html`, one file with everything in it. It needs Rust, and for the page a nightly Rust with its source, Node, Python 3 with OpenCV, and `gerbv`.

| Test | |
|---|---|
| `tune/tests/same.rs` | 30 names, every note as in the first draft in JavaScript |
| `sound/tests/play.rs` | As loud as the draft every 20 ms. Never too loud, quiet at the end, keeps time, stops softly |
| `machine/tests/desk.rs` | Typing, playing, stopping, a new sheet. The paper is the same whichever way it was reached. The order of the inputs is the one of the board. The light never jumps |
| `page/test_page.py` | Uses the finished page like a person, in the size of a computer and of a phone |

`page/pictures` has the scripts for the pictures of the README: `machine.py` (Blender) and `gifs.py` (films the page with a clock that goes step by step).
`page/make_textures.py` turns the Gerber files into what you see on the boards of the 3D machine.
