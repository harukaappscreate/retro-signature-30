# shape

The numbers of the machine: these scripts calculated the 57 pieces, how they plug together, how they lie on the panel and where the bridges are. Their result is in
[`../data`](../data), and everything else reads it from there. Python 3 with `shapely`, `numpy` and `ezdxf`.

- `geom.py`: keys, lines and bars of the fan, slope of the deck
- `parts.py`: every piece, its outline and its place in the machine
- `nest.py`: all pieces on one panel
- `tabs.py`: 115 bridges, so that everything hangs together
- `export_spec.py`: writes `geometry.json`, `panel.json` and `panel.dxf` into `out/spec/data`

Afterwards, [`../tools/mend_panel.py`](../tools/mend_panel.py) mended what this first plan had wrong: two bridges were right under the solder joints of the space bar, two wheels
and the paddle hung on almost nothing, and the slot for the paddle cut the head of the lever nearly off. It starts from the files that these scripts write.
