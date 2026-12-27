#!/bin/bash
# Tests the program, and with "web" builds the page into ../docs.
#
#     ./build.sh
#     ./build.sh web
#
# "web" needs a nightly Rust with its source (rustup component add rust-src);
# TOOLCHAIN=+nightly picks it. Python 3 with OpenCV, gerbv and Node for the page.
#
# Copyright (c) 2026 haruka_apps. MIT License.
set -e
cd "$(dirname "$0")"
cargo test --release --workspace --exclude signature-web
if [ "$1" = web ]; then
    # Folder names of this computer do not go into the program.
    REMAP="--remap-path-prefix=$PWD=software --remap-path-prefix=${CARGO_HOME:-$HOME/.cargo}=cargo --remap-path-prefix=$(rustc $TOOLCHAIN --print sysroot)=rust"
    RUSTFLAGS="-C link-arg=-zstack-size=65536 $REMAP" cargo $TOOLCHAIN build --release -Zbuild-std=core,panic_abort --target wasm32-unknown-unknown -p signature-web
    T=$(mktemp -d)
    python3 page/make_textures.py ../hardware/manufacturing/gerber "$T"
    (cd page && { [ -d node_modules ] || npm install; } && node build.mjs "${CARGO_TARGET_DIR:-../target}/wasm32-unknown-unknown/release/signature_web.wasm" "$T" ../../docs)
    rm -r "$T"
fi
