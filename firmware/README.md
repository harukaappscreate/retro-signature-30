# Firmware of RETRO SIGNATURE 30

For the ESP32-S3-WROOM-1 N16R8. Rust with esp-hal, no operating system.

**The board has not been manufactured, so this firmware has never run on it.**

| | |
|---|---|
| Tune, sound, paper, keys (`../software`) | 14 tests pass |
| The pins in `src/` and the order of the 32 inputs, against KiCad's netlist (`tools/check_pins.py`) | 15 of 15, 32 of 32 |
| Espressif's QEMU (`tools/run_qemu.py`) | It starts, a name types itself, the tune is played to its end. Then all 76,800 dots of the paper are the same as on the computer |
| Real keys, display, amplifier, knobs | **not tested**. Written from the data sheets |

This is an unofficial project, not affiliated with Espressif. No warranty.

## Put it on the board

`dist/retro-signature-30.bin` goes to address `0x0`:

    esptool --chip esp32s3 write-flash 0x0 retro-signature-30.bin

If the computer does not see the board, hold BOOT, press EN, let go of BOOT, and try again. Both are at the back edge of the deck.

## What it tells

On the USB port and on GPIO 43 and 44 (115200 baud): whether both key readers answered, the key and speed of each tune, its notes, and every 20 seconds how long a step took at most.

It types too, so you can try it before the keys work: letters, Enter = lever, Backspace. `?` sends the paper, as pairs of a count and a colour.

## How it works

- **Core 0** reads the keys every 5 ms, prints the paper, and sends to the display what has changed. A note is about 20 x 30 dots, that takes less than a millisecond.
- **Core 1** makes the sound, 4 ms at a time, 32 kHz, and has nothing else to do.
- Core 0 writes the list of all sounds of a tune, and tells core 1 to play it. There are two lists, so a new one is never written over the one that plays.
- `src/wires.rs` has the key readers and the knobs, `src/display.rs` the display, `src/sound.rs` the amplifier. What a key does is in `../software/machine`.
- **If a knob turns the wrong way round:** in `src/main.rs`, write `volume(1.0 - v.read(a))`, or the same with `speed`.
- **If the picture stands on its head:** the byte behind `0x36` in `src/display.rs` is `0xC0` then.
- The amplifier goes off after two seconds of silence.

## Build

Needs Rust with the `esp` toolchain ([espup](https://github.com/esp-rs/espup)) and `espflash`.

    ./build.sh               # tests, then dist/retro-signature-30.bin
    BARE=out.bin ./build.sh  # also one for qemu-system-xtensa -M esp32s3

## License

MIT (c) 2026 haruka_apps. The image in `dist/` contains software by others:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and `licenses/`.
