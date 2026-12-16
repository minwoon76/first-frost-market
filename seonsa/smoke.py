"""배포된 서버가 진짜로 살아 있는지 확인한다: 첫 화면, /health, WebSocket 연결.
사용: python smoke.py https://seonsa-minwoon76.fly.dev
"""
import base64
import json
import os
import socket
import ssl
import sys
import urllib.request
from urllib.parse import urlparse


def main(url):
    u = urlparse(url)
    page = urllib.request.urlopen(url + "/", timeout=20).read().decode("utf-8")
    assert "선사시대" in page, "첫 화면이 안 나온다"
    admin = urllib.request.urlopen(url + "/admin/", timeout=20).read().decode("utf-8")
    assert "운영실" in admin, "관리자 화면이 안 나온다"
    health = json.loads(urllib.request.urlopen(url + "/health", timeout=20).read())
    print("health:", health)
    port = u.port or (443 if u.scheme == "https" else 80)
    raw = socket.create_connection((u.hostname, port), timeout=20)
    s = ssl.create_default_context().wrap_socket(raw, server_hostname=u.hostname) if u.scheme == "https" else raw
    key = base64.b64encode(os.urandom(16)).decode()
    s.sendall(f"GET /ws HTTP/1.1\r\nHost: {u.hostname}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
              f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
    f = s.makefile("rb")
    assert b"101" in f.readline(), "WebSocket 연결 실패"
    while f.readline() not in (b"\r\n", b""):
        pass
    # 실제 세계에 점검용 사람을 남기지 않도록, 접속(WebSocket 연결)까지만 확인한다
    s.close()
    print("OK")

if __name__ == "__main__":
    main(sys.argv[1].rstrip("/"))
