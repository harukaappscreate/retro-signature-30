# tools

The scripts that made this board. They were written for KiCad 7.0.11 on Linux (`pcbnew`, `kicad-cli`), with NumPy, Shapely, fontTools (with Brotli), ezdxf, trimesh, manifold3d and a C++
compiler, and run in this folder. `make_all.sh` makes everything in `../` again. Comments are partly in Japanese.

0. `mend_panel.py` mends the panel of the first plan (`../shape`). Its result is in `../data`, so it does not have to run again.
1. `layout.py`: where every piece lies on the panel, from `../data`. A piece's own millimetres become millimetres on the panel, also for the pieces that lie turned or mirrored.
2. `design.py`: every part, what it is wired to, and where it is. The rest is made from this file. It also writes `../data/keymap.json`, the order of the 32 inputs.
3. `make_3d.py`, `make_lib.py`: the library `../lib` with a copy of every symbol and footprint, so that it looks the same in each version of KiCad. Switch, knob, bars, tabs and slots are my own.
4. `check.py`: does every pin exist, is every net used twice? `make_sch.py`: the schematic (`run_sch.sh`). `netcmp.py` compares its netlist with `design.py`.
5. `place.py`: puts all parts in their places and looks for overlaps, parts over an edge, and solder where the paper stands.
6. `fixed.py`: the 30 lines from the keys through the fan and the resistors to the chips, without a router. The gold line around the deck.
7. `route_prep.py`, `route.cpp`: the router for the rest (`run_route.sh`). `route_best.txt` and `route_best.json` are its result.
8. `art.py`: gold and print on all pieces. `lever.py`: the two wires in the side plate. `frame.py`, `frame_words.py`: marks, holes and words on the frame.
9. `make_pcb.py` puts it all into the board. `fill.py` fills the areas and runs KiCad's design rule check. `stackup.py`: layers and colours.
10. `check_boards.py` reads the finished board again: the shape against `panel.dxf`, the bridges, the 30 lines, the directions of the parts. `check_fit.py` puts the machine together and looks for things that touch.
11. `fab.py`: Gerber and drill files, parts list with shops (`sources.csv`), positions. `export_model.py`: the numbers for the 3D machine on the page.

`from_my_earlier_boards/` holds the footprint of the ESP32-S3 module from [retro-giant-68k](https://github.com/harukaappscreate/retro-giant-68k). It starts from KiCad's library.
