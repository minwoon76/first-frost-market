# 선사시대 서버를 인터넷에 올리기

서버는 파이썬 프로그램 하나(`server.py`)가 계속 켜져 있으면서 브라우저와 WebSocket으로 이어지는 구조입니다. 그래서 **계속 켜 둘 수 있는 서버(VPS, 클라우드 서버, 컨테이너 호스팅)**가 필요합니다. PHP·워드프레스용 일반 웹호스팅(파일만 올리는 방식)에서는 돌아가지 않습니다.

필요한 것: CPU 1개, 메모리 512MB, 디스크 1GB면 30명까지 충분합니다. 세계는 `SEONSA_SAVE` 파일 하나에 30초마다 저장됩니다.

## 설정 값 (환경 변수)

| 이름 | 기본값 | 뜻 |
|---|---|---|
| `SEONSA_HOST` | 127.0.0.1 | 공개 서버에서는 `0.0.0.0` |
| `SEONSA_PORT` | 8770 | 서버가 듣는 포트 |
| `SEONSA_SAVE` | `save/world.json` | 세계 저장 파일 (지워지지 않는 디스크에 둘 것) |
| `SEONSA_MAX_PLAYERS` | 30 | 동시에 들어올 수 있는 사람 수 |
| `SEONSA_MAX_CLIENTS` | 60 | 동시에 열린 접속 수 |

상태 확인 주소: `/health` (예: `https://도메인/health`).

## 방법 1. Docker가 되는 곳 (대부분의 VPS, 클라우드)

```
cd seonsa
docker build -t seonsa .
docker run -d --name seonsa --restart unless-stopped -p 80:8080 -v seonsa_data:/data seonsa
```

끌 때(`docker stop`) 세계를 저장하고 끕니다. 다시 켜면 이어집니다.

## 방법 2. 리눅스 VPS에 그냥 올리기 (Docker 없이)

Python 3.8 이상만 있으면 됩니다.

```
git clone https://github.com/minwoon76/first-frost-market.git
cd first-frost-market/seonsa
SEONSA_HOST=0.0.0.0 SEONSA_PORT=8080 python3 server.py
```

계속 켜 두려면 `/etc/systemd/system/seonsa.service`:

```
[Unit]
Description=seonsa game server
After=network.target

[Service]
WorkingDirectory=/home/ubuntu/first-frost-market/seonsa
Environment=SEONSA_HOST=127.0.0.1 SEONSA_PORT=8080 SEONSA_SAVE=/home/ubuntu/seonsa-save/world.json
ExecStart=/usr/bin/python3 server.py
Restart=always
KillSignal=SIGTERM
TimeoutStopSec=20

[Install]
WantedBy=multi-user.target
```

`sudo systemctl enable --now seonsa`

### 도메인과 https (Caddy를 앞에 두는 경우)

`/etc/caddy/Caddyfile`:

```
game.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

Caddy가 인증서를 자동으로 받고 WebSocket도 그대로 넘깁니다. nginx를 쓴다면 `/ws` 위치에 `proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; proxy_read_timeout 3600s;`를 넣습니다.

## 방법 3. Fly.io

`fly.toml`이 들어 있습니다(도쿄, 512MB, 저장 디스크 `/data`).

```
cd seonsa
fly launch --copy-config --no-deploy   # 앱 이름 정하기
fly volumes create seonsa_data --region nrt --size 1
fly deploy
```

## 공개 서버에서 막아 둔 것

- 한 접속이 1초에 보낼 수 있는 명령 수 제한, 너무 큰 메시지 차단
- 동시 접속 수·사람 수 상한 (넘으면 "자리가 없다" 안내)
- 이상한 명령이 와도 서버가 멈추지 않음
- 아직 없음: 계정·비밀번호(브라우저에 저장된 열쇠로 캐릭터를 이어 감), 욕설 거르기, 관리자 화면
