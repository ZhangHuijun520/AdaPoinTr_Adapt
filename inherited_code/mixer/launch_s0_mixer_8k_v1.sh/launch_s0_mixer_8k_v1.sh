#!/bin/bash
set -eu
umask 077
stage=/tmp/pv_scale_s0_grad_attr_v8ot2r_v2
[ "$#" -eq 1 ]
[[ "$1" =~ ^[a-f0-9]{64}$ ]]
unset PYTHONHOME PYTHONPATH LD_PRELOAD DISPLAY WAYLAND_DISPLAY
exec /usr/bin/timeout --signal=TERM --kill-after=15s 900s /opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -u "$stage/run_s0_mixer_8k_v1.py" "$stage/s0_mixer_8k_request_v1.json" "$1"
