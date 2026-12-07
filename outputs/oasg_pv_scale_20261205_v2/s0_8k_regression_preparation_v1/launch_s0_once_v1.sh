#!/bin/bash
set -eu
umask 077
stage=/tmp/pv_scale_s0_8k_nv0dr7_v1
python=/opt/conda/envs/adapointr-mamba/bin/python3.10
[ "$#" -eq 1 ]
[[ "$1" =~ ^[a-f0-9]{64}$ ]]
unset PYTHONHOME PYTHONPATH LD_PRELOAD DISPLAY WAYLAND_DISPLAY
exec /usr/bin/timeout --signal=TERM --kill-after=15s 1200s "$python" -I -S -B -u "$stage/s0_regression_once_v1.py" "$stage/request.json" "$1"
