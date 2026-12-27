# Third-party notices

## Hardware

- Most symbols and footprints come from the KiCad libraries (CC-BY-SA 4.0 with the KiCad library exception,
  https://www.kicad.org/libraries/license/). `hardware/lib` holds copies of them. Some are changed: the ESP32-S3 module (without the keep-out area at the
  antenna, because no radio is used), the knobs (their two feet are soldered), one pin type of the amplifier, 3D shapes, silkscreen.
- The 3D shapes in `hardware/lib` were drawn from the makers' data sheets.
- The letters on the boards are drawn from two fonts, which are in `hardware/tools/fonts` with their licenses:
  Special Elite (Astigmatic, Apache License 2.0) and Courier Prime (Copyright 2015 The Courier Prime Project Authors, SIL Open Font License 1.1).

## The page in the browser (`docs/`)

- [three.js](https://threejs.org) 0.188.0, MIT License, Copyright (c) 2010-2026 three.js authors: `software/page/licenses/LICENSE-three.txt`
- Special Elite, Apache License 2.0, as a font of the page (`software/page/elite.woff2`) and as dots on the paper (`software/machine/src/font.bin`): `software/page/licenses/LICENSE-SpecialElite.txt`
- Rust's `core` library (MIT OR Apache-2.0) and the crate `libm` (MIT); texts in `firmware/licenses/`.
- It loads nothing from other places.

## Firmware (`firmware/dist/`)

- The image contains ESP-IDF's boot program, Rust crates and others:
  [firmware/THIRD_PARTY_NOTICES.md](firmware/THIRD_PARTY_NOTICES.md), texts in `firmware/licenses/`.

## By haruka_apps (MIT, as this repository)

- the idea of the fan and the way to show a machine in 3D from https://github.com/harukaappscreate/Typewriter3D
- the circuits for USB-C, 3.3 V and the ESP32-S3 from https://github.com/harukaappscreate/retro-giant-68k
- the circuits of the display and the key readers from https://github.com/harukaappscreate/retro-game-pad-16
- the amplifier from https://github.com/harukaappscreate/retro-disk-525

The names ESP32-S3, TCA9555 and others belong to their owners. They are used here only to say what is meant.
