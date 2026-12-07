#!/bin/bash
set -eu
umask 077
stage=/tmp/pv_scale_s0_grad_attr_nv0dr7_v1
[ "$#" -eq 1 ]
[[ "$1" =~ ^[a-f0-9]{64}$ ]]
unset PYTHONHOME PYTHONPATH LD_PRELOAD DISPLAY WAYLAND_DISPLAY
exec /usr/bin/timeout --signal=TERM --kill-after=15s 900s /opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -u "$stage/run_attribution_once_v1.py" "$stage/request.json" "$1"
