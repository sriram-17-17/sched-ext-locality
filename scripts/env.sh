#!/usr/bin/env bash

export SCX_DIR="${SCX_DIR:-$HOME/scx-c-examples}"
export PKG_CONFIG_PATH="$HOME/.local/lib64/pkgconfig:${PKG_CONFIG_PATH:-}"
export LD_LIBRARY_PATH="$HOME/.local/lib64:${LD_LIBRARY_PATH:-}"
