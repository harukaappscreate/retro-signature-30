#!/usr/bin/env python3
"""Compares the pins in src/wires.rs and src/main.rs with the netlist that KiCad made from the schematic, and the order of the 32 inputs.
Copyright (c) 2026 haruka_apps. MIT License."""
import os, re
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
text = open(f'{root}/../hardware/retro-signature-30.net', encoding='utf-8').read(); net = {}; chip = {}
for n in re.split(r'\(net \(code', text)[1:]:
    name = re.search(r'\(name "([^"]*)"', n)[1].split('/')[-1]
    for m in re.finditer(r'\(node \(ref "U3"\) \(pin "\d+"\) \(pinfunction "IO(\d+)', n): net[m[1]] = name
    for m in re.finditer(r'\(node \(ref "(U[45])"\) \(pin "(\d+)"\)', n): chip[m[1], int(m[2])] = name
read = lambda f: open(f'{root}/{f}', encoding='utf-8').read()
src = {m[1]: m[2] for m in re.finditer(r"GPIO(\d+)<'static>[,;]?\s*(?:// |/\* )(\w+)", read('src/wires.rs'))}
src |= {m[1]: m[2] for m in re.finditer(r"p\.GPIO(\d+)(?:[);]+|\), Level::\w+\);|,) // (\w+)", read('src/main.rs'))}
bad = [(g, n, net.get(g)) for g, n in src.items() if net.get(g) != n]
for f, want in (('Board::new', (39, 40, 38)), ('Knobs::new', (9, 8))):     # in main.rs they are named once more
    got = [int(g) for g in re.findall(r'p\.GPIO(\d+)', read('src/main.rs').split(f)[1][:200])][:len(want)]
    if got != list(want): bad.append((f, got, want))
missing = {g: n for g, n in net.items() if g not in src and not n.startswith('unconnected') and n not in ('BOOT', 'USB_DP', 'USB_DM', 'UART_TX', 'UART_RX')}
print(len(src), 'pins compared, wrong:', bad, 'not used:', missing); assert len(src) == 15 and not bad and not missing, len(src)
keys = eval('b"' + re.search(r'INPUTS: \[u8; 32\] = \*b"(.*?)";', read('../software/machine/src/lib.rs'))[1] + '"'); word = {1: 'LEVER', 8: 'BACK', 32: 'SPACE', 46: 'DOT', 45: 'DASH', 95: 'LINE'}
pins = [4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20]                                              # P00 to P07, P10 to P17
wrong = [(i, chr(k), chip[u, pins[i % 16]]) for i, k in enumerate(keys) for u in ['U4' if i < 16 else 'U5'] if chip[u, pins[i % 16]] != 'P_' + word.get(k, chr(k))]
print('32 inputs of the key readers, wrong:', wrong); assert len(keys) == 32 and not wrong
