# RETRO SIGNATURE 30 (rev 0.1)

**Type a name. It plays that name's theme song.**

![A black and gold typewriter. On its paper is the tune of HARUKA_APPS](images/machine.jpg)

A typewriter whose whole body is circuit board: 57 pieces of one panel that plug into each other. You type a name, push the gold lever on the left, and hear its tune with the sound of an old game console, while the notes are printed on
the paper one by one. **The same name gives the same tune, always and on every machine.**

### ▶ [Type your name in the browser](https://harukaappscreate.github.io/retro-signature-30/)

[![HARUKA is typed, each key lights up its gold line, the lever goes down, and the tune appears on the paper](images/playing.gif)](https://harukaappscreate.github.io/retro-signature-30/)

*All pictures are 3D drawings, not photos. What you see on the boards comes from the files for the factory.*

An entry for **Retro Board Jam 2026** (fabPlane) by haruka_apps.

> **This is an unofficial project by one person, not affiliated with fabPlane, Espressif, or any maker of typewriters.**
> **Nothing of it has been manufactured or tested yet.** Use at your own risk. No warranty.

## The gold fan is the wiring

![The fan from above: 30 gold lines run from the keys to 30 bars, and the bars meet in a half circle](images/fan.jpg)

In an old typewriter, each key throws up a bar with a letter on it, and all bars lie in a fan. Here the fan is made of copper with gold on it, and each bar is a piece of a wire: key, line, bar, a 1 k resistor, and one input of the chip in
the middle. **Thirty lines, all on the front of the board, without one hole on the way.**

That works because the order is right. From left to right the bars are `Q A Z W S X E D C R F V T G B Y H N U J M I K . O L - P ← _`, and the two chips take them in the same order. With the lever on the left end and the space bar on the right
end, they are 32 wires for 32 inputs. The board, the firmware and the page all read this order [from one table](hardware/data/keymap.json).

On the page, a line lights up when you press its key.

## One board becomes a typewriter

![The flat panel breaks into its pieces, they fly up, and plug together to the machine](images/board.gif)

![The pieces in the air, before they are plugged together](images/apart.jpg)

| The panel, front | Back |
|---|---|
| ![The panel with all 57 pieces, the fan in the lower left](images/panel_front.jpg) | ![The other side, mostly dark, with the marks for building](images/panel_back.jpg) |

One panel of 250 x 421.5 mm, 1.6 mm, **2 layers**, matte black, white silkscreen, ENIG. The deck, the sides, the five slats of the platen, the paper, the lever, the wheels and the key tops are all circuit board. Tabs go through slots with
gold around them, and solder holds them.

- **The lever is a spring.** It has no axis. The board bends by half a millimetre and presses a switch on the side plate.
- **That switch is on another piece than the rest of the circuit.** Two solder joints at a tab carry its two wires over.
- **Every part is on the front**, so the factory solders one side, in one go.
- **The ribbon spools are the knobs:** left for the volume, right for the speed.

## How a name becomes a tune

Composers have hidden names in music for centuries. One of their ways, used in 1909 for the name of Haydn: fold the alphabet into rows of seven, and each letter is a note.

| la | si | do | re | mi | fa | sol |
|---|---|---|---|---|---|---|
| A H O V | B I P W | C J Q X | D K R Y | E L S Z | F M T | G N U |

1. **The first two bars are the name**, letter by letter (up to 8 letters of the first word).
2. Bars 3 and 4 say it again, a step or two higher or lower. Bars 5 and 6 belong to the second word. If there is none, they turn the name upside down.
3. Bar 7 says the name once more, bar 8 goes home.
4. A number made from the whole name (FNV-1a) decides everything around it: key, speed, major or minor, bass, drums. There is no chance in it.
5. For the chords, the program tries every way through the eight bars and takes the one that fits the melody best.

Four voices and a drum, all made from arithmetic, as in the machines of the eighties. No recorded sound. [340 lines](software/tune/src/lib.rs) of whole numbers make the tune, so it is the same everywhere.

## Using it

| | |
|---|---|
| **A key** | Prints a letter, and plays its note. Up to 16 letters |
| **←** | Takes one back |
| **The lever** | Plays the tune. While it plays: stops it |
| **A key after the tune** | The paper moves up, a new sheet comes in |
| **Left spool, right spool** | Volume, speed (0.6 to 1.6 times) |

**Easy on the eyes:** there is no lamp on the board, and nothing blinks. The paper has the colour of paper, not of a lamp: three resistors keep its light below 22 mA, whatever the program does. After three minutes without a key it goes dark within two seconds, not at once.

## The parts

| Part | What it does |
|---|---|
| ESP32-S3-WROOM-1 N16R8 | Tune, sound, paper |
| 33 x Wuerth 430182095816, 9.5 mm high | 30 keys, two under the space bar, one for the lever |
| 2 x TCA9555PWR | Read 32 wires |
| 8 x YC124-JR-071KL | 1 k in each of them, because the gold can be touched |
| Newhaven NHD-2.8-240320AF-CSXP-F | The paper: 2.8 inch, 240 x 320, upright |
| MAX98357A, speaker Same Sky CMS-28528N-L152 | The sound, 28 mm, 8 ohm |
| 2 x Bourns PTV09A-4015F-B103 | Volume and speed |
| USB-C, fuse, two protection parts, AP2112K | 5 V and 3.3 V. There is no battery, and no radio is used |

All with a shop and a link in the [parts list](hardware/manufacturing/retro-signature-30_bom.csv).

| GPIO | |
|---|---|
| 39, 40, 38 | Key readers: SDA, SCL, interrupt |
| 41, 42, 3, 2, 1, 45 | Display: SCK, MOSI, CS, DC, RST, backlight |
| 16, 17, 18, 21 | Amplifier: DIN, BCLK, LRC, on |
| 9, 8 | Volume, speed |
| 0, 19, 20, 43, 44 | BOOT, USB, serial port on the test points |

## Building one

Nobody has built it yet, so take this as the plan. It needs a soldering iron and patience: 24 tabs are soldered, 12 on each side of the machine.

1. **Order the panel with assembly on the front.** `hardware/manufacturing/retro-signature-30_gerbers.zip`: 2 layers, 250 x 421.5 mm, 1.6 mm, matte black, white silkscreen, ENIG, plated slots of 1.9 mm. Parts are in `..._bom.csv`, their places in
   `..._positions.csv`.
2. **Write this into the notes of the order:** *"This is one panel with bridges and breaking holes, please deliver it in one piece. All parts are on the deck (lower left) and one switch is on the left side plate (lower right). The gold fan must stay free of solder
   and solder mask."* **Ask for the price first:** a factory may count the pieces as 57 different designs, and that can cost three times as much. `WayWayWay` is printed on the frame. PCBWay puts the order number there if you choose "Specify a location".
3. **Buy with it:** the display, the speaker, three M3 screws (25, 16 and 14 mm) with low heads, not higher than 1.65 mm, one flat nut, two self-locking nuts, two spacers of 10 mm, nine washers of 0.5 mm, two-part epoxy, double-sided tape of 0.2 mm.
4. **Test the deck before you break anything.** Plug in USB-C, measure 5V and 3.3V against GND at the test points on the back, write `firmware/dist/retro-signature-30.bin` to address `0x0` ([how](firmware/README.md#put-it-on-the-board)). On the serial port it says whether it found the keys.
5. **Break out the pieces,** and file what is left of the bridges off the tabs. **Leave the 30 key tops in their frame.**
6. **Speaker:** tape it to the back of the deck where it is drawn, and solder its two wires.
7. **Display:** push its cable into the connector from behind. The connector looks to the back and has contacts on both sides. Let the display lie for now.
8. **Screws first, nobody can reach them later:** from the inside, the 25 mm one goes through the middle of the round end of the left side plate, the 14 mm one through the right side plate. The flat nut lies inside on the other
   hole of the left one. Hold all three with a drop of epoxy, and keep it off the threads.
9. **The body:** plug deck, front, back, ruler, slats and paper into the right side plate, and close it with the left one. The opening at the foot of the paper goes over the cable. Look that it stands straight, fix each piece with one drop of solder, then solder all tabs from the outside.
   **The tab in the middle of the deck on the left has two joints. They must not touch:** they are the wires of the lever.
10. **Now tape the display** to the back of the paper, picture to the window.
11. **The lever:** solder the paddle into its slot. Put the lever on the left side plate, over the two spacers, with the 16 mm screw from the outside. Then five washers, the wheel of three boards and a self-locking nut on the long screw.
    On the right: four washers, the other wheel, the other nut. Do not tighten the two nuts all the way, so the wheels can turn.
12. **Glue the keys, all 30 at once:** they lie in the panel exactly as on the machine. When the glue is hard, cut the frame away. Then the space bar, and the spools on the two shafts.

## What has been checked, and what has not

| | |
|---|---|
| Schematic and board in KiCad 10.0.9 ([reports](hardware/checks)) | 0 errors, 0 unconnected |
| [The shape of the panel](hardware/tools/check_boards.py) against the plan | At most 0.01 mm off. Each of the 57 pieces hangs on at least two bridges, and no bridge is weaker than 0.75 mm of board between its holes |
| The 30 lines | Each goes from its own key through its own bar to its own input. All on the front, no hole |
| [The assembled machine](hardware/tools/check_fit.py), calculated with all pieces, parts and screws | Nothing touches that should not. 183 x 139 x 142 mm |
| The tune in Rust against the first draft in JavaScript | 30 names in the test, 20,000 more while it was written: every note the same |
| The sound against the draft | Loudness every 20 ms, less than 2 % apart. It never clips |
| The paper | Nothing is left behind, whichever way a page was reached. At most one note is red |
| The pins of the firmware and the order of the 32 inputs, against the schematic | 15 of 15, 32 of 32 |
| The firmware in Espressif's QEMU | A name types itself and is played to the end. Then all 76,800 dots of the paper are as they should be |
| The page, in Chrome, on a computer and in the size of a phone | Typing, playing, stopping, saving, all views, no errors |
| Parts, looked up on 2026-12-27 | Every part was in stock somewhere, for at least five boards |
| **The board: power, keys, display, sound** | **not made, not tested** |
| **How strong the soldered frame is, how the lever feels** | **not tested.** About 3 N were calculated for the lever, an eighth of what would break it |
| **How bright the paper is** | Estimated from the current, about 125 cd/m² |
| **Whether static electricity on the gold can hurt a chip** | The resistors help. Not tested |
| **Which way round the knobs turn** | The data sheet leaves room for doubt. One line in the firmware changes it |

## Is it new?

Partly. The [Typatune](https://www.thehenryford.org/collections/explore/artifact/304811) was a toy typewriter of 1945 with a note for each key.
[How does your name sound?](https://www.deseret.com/faith/2021/2/25/22297651/rootstech-connect-genealogy-virtual-how-does-your-name-sound-other-new-innovations-technology) by Kawai and FamilySearch turned names into music on a web page,
and [TypeDrummer](https://fastcompany.com/3046091/what-your-name-sounds-like-as-a-hip-hop-beat) turns words into beats. Ravel, Debussy and others wrote pieces on the name of Haydn, with the alphabet in rows of seven. Adafruit has
[a 3D-printed one](https://learn.adafruit.com/not-a-typewriter) that clacks and rings while you type on another keyboard.

When I searched on 2026-12-27, in English and Japanese, I found no typewriter that is put together from circuit boards, and none that plays the theme of a name. I may have missed one.

**From my own earlier work:** the way the page shows a machine in 3D and the idea of the type bars as a fan come from my [Typewriter3D](https://github.com/harukaappscreate/Typewriter3D), which was public before the jam. The circuits for power and the ESP32-S3
come from [retro-giant-68k](https://github.com/harukaappscreate/retro-giant-68k), display and key readers from [retro-game-pad-16](https://github.com/harukaappscreate/retro-game-pad-16), the amplifier from
[retro-disk-525](https://github.com/harukaappscreate/retro-disk-525). The panel, the machine, the wiring and the music are new.

## Files

| Folder | |
|---|---|
| [hardware](hardware) | KiCad project (made with KiCad 7, checked with KiCad 10), [schematic as PDF](hardware/retro-signature-30-schematic.pdf), `manufacturing/` with Gerbers, parts list and positions, `data/` with the shapes, [checks](hardware/checks), and the [scripts](hardware/tools) that made it |
| [software](software) | Tune, sound, paper and keys, in Rust. The page and the firmware both use it |
| [firmware](firmware) | Source for the ESP32-S3, how to build, and `dist/` with the file to flash |
| [docs](docs) | The page |

## How AI was used

Two AI assistants worked on this. I chose the idea, the name, the colours and the look from what they offered, and ran the checks in KiCad 10 on my computer.

- **An AI chat** worked out the first draft with me: the shapes of the 57 pieces and how they lie on the panel, the rules of the music, a prototype of the page, the parts and their shops.
- **Claude** (Anthropic) made the board: the scripts that make the schematic, the board and the Gerber files (`hardware/tools`), and a router for the wires. It moved music and paper to Rust, and wrote the firmware, the page and the tests.

What we learned:

- The hardest wires became the easiest ones. Thirty lines into two chips looked like a case for four layers, until the chips stood upright and took the keys in the order of the fan.
- The keys of the panel lie as they will lie on the machine. So 30 pieces are glued in one go.
- A computer without ears can still hear a mistake: the drum was right at the start and late at the end, because a number of 32 bits lost a little with each sample. The comparison of the loudness showed it.
- Numbers said that every piece hangs on two bridges. A picture showed two wheels that hung on 0.2 mm. Now a script measures how much board is really there.
- The imitated ESP32-S3 found what the tests had missed: the firmware waited for an empty queue at the end of the tune, and that queue is never empty.

## License

MIT (c) 2026 haruka_apps. Parts by others: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The names of parts and companies belong to their owners. They are used here only to say what is meant.
