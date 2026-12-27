# checks

Reports of KiCad 10.0.9 for the files in this repository (2026-12-27).

- `ERC.rpt` (schematic): 0 errors, 0 warnings.
- `DRC.rpt` (board): 0 errors, 0 warnings, 0 unconnected pads.

More is checked by the scripts [`check_boards.py`](../tools/check_boards.py) (the finished board file: shape, bridges, the 30 lines, directions of the parts)
and [`check_fit.py`](../tools/check_fit.py) (the machine put together, with all parts and screws).

A clean report does not mean that the board works. It has not been manufactured.
