#!/bin/bash
# 시험 서버를 켜고 자동 플레이를 돌린다.  쓰기: bash seonsa/dev/play/run.sh SAVE.json [play.js 인자 환경변수는 그대로]
# SPEED=4 (배속), BAL=balance 덮어쓰기 json 파일, PORT=8770
set -u
DIR=$(cd "$(dirname "$0")/../.." && pwd)
SAVE=$1
pkill -f "^python3 server.py" 2>/dev/null; sleep 0.5
cd "$DIR"
SEONSA_SAVE=$SAVE SEONSA_BALANCE=${BAL:-} SEONSA_SPEED=${SPEED:-4} SEONSA_AUTOSTART=1 nohup python3 server.py > "${SAVE%.json}.server.log" 2>&1 &
for i in $(seq 1 40); do curl -s -o /dev/null http://127.0.0.1:8770/ && break; sleep 0.5; done
node "$DIR/dev/play/play.js"
pkill -f "^python3 server.py"
