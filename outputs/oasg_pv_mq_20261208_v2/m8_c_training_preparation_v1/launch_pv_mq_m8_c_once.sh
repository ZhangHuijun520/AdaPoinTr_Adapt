#!/bin/bash
set -euo pipefail
umask 077
[[ $# == 1 && "$1" =~ ^[0-9a-f]{64}$ ]]
s=/tmp/pv_mq_m8_c_way2lg_v1
unset PYTHONHOME PYTHONPATH LD_PRELOAD DISPLAY WAYLAND_DISPLAY
exec /usr/bin/timeout --signal=TERM --kill-after=15s 7200s \
  /opt/conda/envs/adapointr-mamba/bin/python3.10 -I -S -B -u \
  "$s/pv_mq_m8_c_train.py" "$s/PV_MQ_M8_C_request_v1.json" "$1"
