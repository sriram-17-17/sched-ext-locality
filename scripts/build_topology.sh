#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCX_DIR="${SCX_DIR:-$HOME/scx-c-examples}"
OUT="$ROOT/build/topology"

mkdir -p "$OUT"

INCLUDES=(
    "-I$SCX_DIR/scheds/include"
    "-I$SCX_DIR/scheds/include/bpf-compat"
    "-I$SCX_DIR/scheds/include/lib"
    "-I$SCX_DIR/scheds/vmlinux"
    "-I$SCX_DIR/scheds/vmlinux/arch/x86"
    "-I$HOME/.local/include"
)

echo "[1/3] Compiling BPF..."
clang -g -O2 -Wall \
    -Wno-compare-distinct-pointer-types \
    -D__TARGET_ARCH_x86 \
    -mcpu=v3 \
    -mlittle-endian \
    -target bpf \
    "${INCLUDES[@]}" \
    -c "$ROOT/schedulers/topology/scx_topology.bpf.c" \
    -o "$OUT/scx_topology.bpf.o"

echo "[2/3] Generating skeleton..."
bpftool gen skeleton \
    "$OUT/scx_topology.bpf.o" \
    name scx_topology \
    > "$OUT/scx_topology.bpf.skel.h"

echo "[3/3] Building userspace scheduler..."
cc -std=gnu11 \
    "-I$SCX_DIR/scheds/include" \
    "-I$SCX_DIR/scheds/vmlinux" \
    "-I$OUT" \
    "-I$HOME/.local/include" \
    "$ROOT/schedulers/topology/scx_topology.c" \
    -o "$OUT/scx_topology" \
    "-L$HOME/.local/lib64" \
    -lbpf -lelf -lz -lzstd -lpthread

echo
echo "Built: $OUT/scx_topology"
