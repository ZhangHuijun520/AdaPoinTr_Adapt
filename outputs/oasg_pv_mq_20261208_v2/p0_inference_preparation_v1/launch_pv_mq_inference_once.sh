#!/bin/bash
set -euo pipefail
umask 077
[[ $# == 1 && "$1" =~ ^[0-9a-f]{64}$ ]]
s=/tmp/pv_mq_p0_inference_way2lg_v1
unset PYTHONHOME PYTHONPATH LD_PRELOAD DISPLAY WAYLAND_DISPLAY
exec /usr/bin/timeout --signal=TERM --kill-after=15s 600s \
  /opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -u \
  "$s/pv_mq_p0_inference_once.py" "$s/PV_MQ_P0_INFERENCE_request_v1.json" "$1"
