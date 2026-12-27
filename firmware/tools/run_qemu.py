#!/usr/bin/env python3
"""Runs the firmware in Espressif's QEMU: a name types itself, the lever goes down, the tune plays to its end. Then the paper of the imitated
ESP32-S3 is compared, dot by dot, with the paper of the same program on this computer.
  BARE=/tmp/bare.bin ./build.sh ; PICTURES=/tmp/pic (cd ../software && cargo test --release) ; tools/run_qemu.py qemu-system-xtensa /tmp/bare.bin /tmp/pic/over.ppm
Copyright (c) 2026 haruka_apps. MIT License."""
import os, re, subprocess, sys, tempfile, threading, time
Q, image, want = sys.argv[1:4]; f = tempfile.NamedTemporaryFile(suffix='.bin', delete=False); f.write(open(image, 'rb').read().ljust(16 << 20, b'\xff')); f.close()
p = subprocess.Popen([Q, '-nographic', '-M', 'esp32s3', '-m', '8M', '-drive', f'file={f.name},if=mtd,format=raw', '-monitor', 'none', '-serial', 'stdio'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); buf = b''
def read():
    global buf
    while b := p.stdout.read1(4096): buf += b
threading.Thread(target=read, daemon=True).start()
def until(pattern, t, start=0):
    e = time.time() + t
    while time.time() < e:
        if m := re.search(pattern, buf[start:]): return m
        time.sleep(.1)
    print(buf.decode('latin1')[-1500:]); p.kill(); sys.exit(f'nothing like {pattern}')
try:
    until(rb'RETRO SIGNATURE 30 \S+\r', 60); print(until(rb'"HARUKA_APPS".*?\r', 60)[0].decode().strip()); print(until(rb'(?s)notes\r\n(.*?)over', 150)[1].decode().strip().replace('\r', '')); print(until(rb'in 20 s.*?\r', 60)[0].decode().strip())
    at = len(buf); p.stdin.write(b'?'); p.stdin.flush(); m = until(rb'(?s)PAPER (.*?) END', 240, at)[1].decode().split()
    dots = [int(c, 16) for r in m for n, c in [r.split('.')] for _ in range(int(n, 16))]; src = open(os.path.dirname(os.path.abspath(__file__)) + '/../../software/machine/src/sheet.rs').read()
    mix = lambda a, b, k: (a * (15 - k) + b * k + 7) // 15; paper = [0xf4, 0xec, 0xd6]; pens = [[0x26, 0x24, 0x2a], [0x7d, 0x73, 0x62], [0xb0, 0x48, 0x34], [0xa3, 0x9a, 0x86]]; col = [[mix(paper[k], pens[i // 16][k], i % 16) for k in range(3)] for i in range(64)]
    got = bytes(v for c in dots for v in col[c]); ref = open(want, 'rb').read().split(b'255\n', 1)[1]; assert len(ref) == 240 * 320 * 3
    n = sum(got[i:i + 3] != ref[i:i + 3] for i in range(0, len(ref), 3)) if len(got) == len(ref) else -1; print(len(dots), 'dots of paper,', n, 'different'); sys.exit(n != 0)
finally: p.kill(); os.unlink(f.name)
