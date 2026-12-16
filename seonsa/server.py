"""선사시대 실시간 서버.

Python 3.8+ 표준 라이브러리만 쓴다 (설치할 것 없음).
- HTTP: static/ 폴더의 화면 파일
- WebSocket(/ws): 실시간 이동·행동·상태
- /admin: 운영자 화면 (밸런스 실시간 조정, 이력, 되돌리기, 공지) — admin_api.py
실행: python server.py [--open] [--port 8770] [--host 127.0.0.1]
"""
import argparse
import asyncio
import base64
import hashlib
import json
import mimetypes
import os
import secrets
import signal
import struct
import sys
import time
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from game.world import World  # noqa: E402
from game.terrain import TICK  # noqa: E402
from bots import spawn_bots  # noqa: E402
from admin_api import AdminAPI, MAX_BODY  # noqa: E402
from analytics import Analytics  # noqa: E402

ROOT = Path(__file__).resolve().parent
mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("font/woff", ".woff")
mimetypes.add_type("image/webp", ".webp")
STATIC = ROOT / "static"
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
FULL_EVERY = int(os.environ.get("SEONSA_FULL_EVERY", "3"))   # 전체 화면은 세 번에 한 번, 나머지는 가벼운 화면
SLOW_MS = float(os.environ.get("SEONSA_SLOW_MS", "0"))   # 시험용 일부러 느리게 (실서버에선 0)
MAX_DT = float(os.environ.get("SEONSA_MAX_DT", "0.2"))   # 늦을 때 한 번에 진행하는 가장 긴 시간
SEND_EVERY = 2          # 20틱/초 시뮬레이션, 10회/초 전송
MAX_MSG = 16 * 1024
MAX_CLIENTS = int(os.environ.get("SEONSA_MAX_CLIENTS", "60"))    # 동시에 열린 접속 수
MAX_PLAYERS = int(os.environ.get("SEONSA_MAX_PLAYERS", "30"))    # 동시에 접속한 사람 수
MSG_RATE = 40.0                                                  # 접속 하나가 1초에 보낼 수 있는 명령 수


class Client:
    def __init__(self, reader, writer):
        self.reader, self.writer = reader, writer
        self.person = None
        self.closed = False
        self.need_full_graves = True
        self.joins = 0
        self.allow = MSG_RATE
        self.last_msg = time.monotonic()

    def rate_ok(self):
        now = time.monotonic()
        self.allow = min(MSG_RATE, self.allow + (now - self.last_msg) * MSG_RATE)
        self.last_msg = now
        if self.allow < 1:
            return False
        self.allow -= 1
        return True

    async def send(self, obj):
        if self.closed:
            return
        data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
        try:
            self.writer.write(ws_frame(data))
            if self.writer.transport.get_write_buffer_size() > 2_000_000:
                raise ConnectionError("slow client")
            await self.writer.drain()
        except Exception:
            self.closed = True


def ws_frame(payload, op=1):
    n = len(payload)
    if n < 126:
        head = struct.pack("!BB", 0x80 | op, n)
    elif n < 65536:
        head = struct.pack("!BBH", 0x80 | op, 126, n)
    else:
        head = struct.pack("!BBQ", 0x80 | op, 127, n)
    return head + payload


async def ws_recv(reader):
    buf = b""
    while True:
        b1, b2 = await reader.readexactly(2)
        op, ln = b1 & 0x0F, b2 & 0x7F
        if ln == 126:
            ln = struct.unpack("!H", await reader.readexactly(2))[0]
        elif ln == 127:
            ln = struct.unpack("!Q", await reader.readexactly(8))[0]
        if ln > MAX_MSG:
            raise ConnectionError("too big")
        mask = await reader.readexactly(4) if b2 & 0x80 else b"\0\0\0\0"
        data = bytearray(await reader.readexactly(ln))
        for i in range(ln):
            data[i] ^= mask[i & 3]
        if op == 8:
            return None
        if op == 9:
            return ("ping", bytes(data))
        if op == 10:
            continue
        buf += data
        if len(buf) > MAX_MSG:
            raise ConnectionError("too big")
        if b1 & 0x80:
            return buf.decode("utf-8", "replace")


class Game:
    def __init__(self):
        self.world = World(int(os.environ.get("SEONSA_SEED", "20261126")))
        self.save_path = Path(os.environ.get("SEONSA_SAVE", str(ROOT / "save" / "world.json")))
        self.loaded = False
        if self.save_path.exists() and os.environ.get("SEONSA_FRESH") != "1":
            try:
                self.world.load(self.save_path)
                try:
                    gone = self.world.prune_old(int(os.environ.get("SEONSA_KEEP_GRAVES", "300")), int(os.environ.get("SEONSA_KEEP_DROPS", "300")))
                    print(f"오래된 무덤·꾸러미 {gone}개를 덜어 냈다", flush=True)
                except Exception as e:   # 덜어 내기가 탈 나도 세계는 그대로 쓴다
                    print("무덤 덜어 내기 오류:", e, flush=True)
                self.loaded = True
                print(f"저장된 세계를 불러왔습니다: {self.world.day_no}일째, {len(self.world.people)}명")
            except Exception as e:  # 저장 파일이 깨졌으면 새로 시작하고 옛 파일은 남겨 둔다
                print("저장 파일을 읽지 못해 새 세계로 시작합니다:", e)
                self.save_path.rename(self.save_path.with_suffix(".broken"))
                self.world = World(int(os.environ.get("SEONSA_SEED", "20261126")))
        self.world.save_path = self.save_path
        self.clients = set()
        self.by_token = {}
        self.bots = spawn_bots(self.world)
        self.tick_n = 0
        self.max_players = MAX_PLAYERS
        self.content_pending = False
        self.stop = None          # main() 이 넣는 종료 신호
        self.restart = False
        self.admin = AdminAPI(self)
        self.analytics = Analytics(self.save_path.with_name("analytics.json"))
        self.world.on_life_end = lambda p, cause: self.analytics.life_ended(p.token, cause, p.nights)
        # 사람이 한 번이라도 들어온 세계만 다시 켜자마자 시계가 돈다
        self.started = os.environ.get("SEONSA_AUTOSTART") == "1" or (
            self.loaded and any(getattr(q, "bot_role", None) is None for q in self.world.people.values()))

    def push_content(self):
        """관리자가 테이블을 바꾸면 다음 전송 때 접속한 모두에게 새 레시피·물건·직업을 보낸다."""
        self.content_pending = True

    def request_restart(self):
        self.restart = True
        if self.stop:
            asyncio.get_running_loop().call_later(0.5, self.stop.set)   # 응답을 먼저 보내고 끈다

    def players_online(self):
        return sum(1 for c in self.clients if c.person is not None and not c.closed)

    def attach(self, client, msg):
        w = self.world
        token = str(msg.get("token") or "")[:64]
        p = None
        if token:
            p = w.people.get(self.by_token.get(token))
            if p is None:  # 다음 열차로 바뀐 캐릭터, 또는 저장에서 불러온 사람
                p = next((q for q in w.people.values() if q.token == token), None)
        if p is None or msg.get("new"):
            if p is not None:
                # 같은 사람이 처음부터 다시 시작: 예전 몸은 세계에서 사라진다
                w.people.pop(p.id, None)
            token = token or secrets.token_hex(12)
            p = w.create_person(msg.get("name"), msg.get("job"), token)
            if not self.started:
                # 첫 사람이 들어오는 순간 세계의 시계가 돈다. AI 주민 4명도 같은 열차에 탄다.
                self.started = True
                w.t = w.DAY_LEN_START
                w.next_train = w.t + 3.0
            else:
                w.next_train = min(w.next_train, w.t + 4.0)   # 오래 기다리지 않게
        elif p is not None:
            try:
                w.away_back(p)   # 그동안 (away.py)
            except Exception:
                self._log_crash("away_back")
        p.connected = True
        p.client = client
        self.by_token[token] = p.id
        client.person = p
        return token, p

    async def handle(self, reader, writer):
        try:
            head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 10)
        except Exception:
            writer.close()
            return
        lines = head.decode("latin-1").split("\r\n")
        try:
            method, path, _ = lines[0].split(" ", 2)
        except ValueError:
            writer.close()
            return
        headers = {}
        for ln in lines[1:]:
            if ":" in ln:
                k, v = ln.split(":", 1)
                headers[k.strip().lower()] = v.strip()
        if path.startswith("/ws") and headers.get("upgrade", "").lower() == "websocket":
            await self.websocket(reader, writer, headers)
            return
        body = b""
        try:
            n = int(headers.get("content-length", "0") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > MAX_BODY:
            writer.close()
            return
        if n:
            try:
                body = await asyncio.wait_for(reader.readexactly(n), 10)
            except Exception:
                writer.close()
                return
        await self.http(writer, method, path, headers, body)

    async def http(self, writer, method, path, headers=None, body=b""):
        path = path.split("?", 1)[0]
        extra = {}
        if path == "/admin" or path.startswith("/admin/"):
            peer = (writer.get_extra_info("peername") or ("?",))[0]
            code, ctype, body, extra = self.admin.handle(method, path, headers or {}, body, peer)
            code = {200: "200 OK", 301: "301 Moved Permanently", 400: "400 Bad Request", 401: "401 Unauthorized", 403: "403 Forbidden",
                    404: "404 Not Found", 429: "429 Too Many Requests"}.get(code, "500 Internal Server Error")
        elif path == "/health":
            body = json.dumps({"ok": True, "people": len(self.world.people), "clients": len(self.clients), "time": self.world.t, "lag_ms": round(getattr(self, "lag_ms", 0.0), 1)}).encode()
            ctype = "application/json"
            code = "200 OK"
        else:
            rel = "index.html" if path in ("/", "") else path.lstrip("/")
            f = (STATIC / rel).resolve()
            if STATIC.resolve() not in f.parents and f != STATIC.resolve() or not f.is_file():
                body, ctype, code = b"not found", "text/plain", "404 Not Found"
            else:
                body = f.read_bytes()
                ctype = mimetypes.guess_type(str(f))[0] or "application/octet-stream"
                if ctype.startswith("text/") or ctype.endswith("javascript"):
                    ctype += "; charset=utf-8"
                code = "200 OK"
                if rel.startswith("fonts/") or (rel.startswith("art/") and not rel.endswith(".json")):   # 글꼴·그림 파일은 잘 안 바뀌니 브라우저가 일주일 기억하게
                    extra["Cache-Control"] = "public, max-age=86400"
        extra.setdefault("Cache-Control", "no-store")
        more = "".join(f"{k}: {v}\r\n" for k, v in extra.items())
        writer.write(f"HTTP/1.1 {code}\r\nContent-Type: {ctype}\r\nContent-Length: {len(body)}\r\n"
                     f"{more}Connection: close\r\n\r\n".encode() + (body if method != "HEAD" else b""))
        try:
            await writer.drain()
        finally:
            writer.close()

    async def websocket(self, reader, writer, headers):
        key = headers.get("sec-websocket-key", "")
        accept = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
        writer.write(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                      f"Sec-WebSocket-Accept: {accept}\r\n\r\n").encode())
        await writer.drain()
        if len(self.clients) >= MAX_CLIENTS:
            writer.write(ws_frame(json.dumps({"t": "full", "m": "지금은 접속이 너무 많습니다. 잠시 뒤에 다시 와 주세요."}, ensure_ascii=False).encode()))
            writer.write(ws_frame(b"", 8))
            try:
                await writer.drain()
            finally:
                writer.close()
            return
        c = Client(reader, writer)
        self.clients.add(c)
        try:
            while not c.closed:
                raw = await ws_recv(reader)
                if raw is None:
                    break
                if isinstance(raw, tuple):
                    writer.write(ws_frame(raw[1], 10))
                    continue
                try:
                    msg = json.loads(raw)
                except ValueError:
                    continue
                if not isinstance(msg, dict):
                    continue
                if not c.rate_ok():
                    continue
                if msg.get("t") == "join":
                    c.joins += 1
                    if c.joins > 3:
                        continue
                    if c.person is None and self.players_online() >= MAX_PLAYERS:
                        await c.send({"t": "full", "m": f"지금 {MAX_PLAYERS}명이 살고 있어 자리가 없습니다. 잠시 뒤에 다시 와 주세요."})
                        continue
                    token, p = self.attach(c, msg)
                    self.analytics.session_end(id(c))
                    self.analytics.session_start(id(c), token)
                    await c.send({"t": "token", "token": token})
                    await c.send(self.world.welcome(p))
                    c.need_full_graves = True
                    continue
                if c.person is not None:
                    p = self._current(c)
                    if p and msg.get("t") == "respawn":
                        p.next_job = msg.get("job") if msg.get("job") else p.job
                        p.next_name = msg.get("name")
                    if p:
                        try:
                            self.world.command(p, msg)
                        except Exception as e:   # 이상한 명령 하나가 서버 전체를 멈추지 않게
                            print("명령 처리 오류:", type(e).__name__, e, str(msg)[:200])
        except (asyncio.IncompleteReadError, ConnectionError, OSError):
            pass
        finally:
            c.closed = True
            self.clients.discard(c)
            self.analytics.session_end(id(c))
            p = self._current(c) if c.person else None
            if p:
                p.connected = False
                p.mx = p.my = 0
                try:
                    self.world.away_leave(p)
                except Exception:
                    self._log_crash("away_leave")
            try:
                writer.close()
            except Exception:
                pass

    def _current(self, c):
        """다음 열차로 캐릭터가 바뀌어도 같은 접속을 따라간다."""
        p = c.person
        w = self.world
        if p.id in w.people:
            return p
        nid = getattr(p, "replaced_by", None)
        while nid is not None and nid not in w.people:
            nid = None
        if nid:
            c.person = w.people[nid]
            c.need_full_graves = True
            return c.person
        return None

    def _log_crash(self, where):
        import traceback
        self.crashes = getattr(self, "crashes", 0) + 1
        if self.crashes <= 50 or self.crashes % 1000 == 0:
            print(f"[오류 {self.crashes}] {where}\n{traceback.format_exc()}", flush=True)

    async def loop(self):
        w = self.world
        nxt = time.perf_counter()
        scale = float(os.environ.get("SEONSA_SPEED", "1"))
        fast = 1.0
        self.lag_ms = 0.0
        while True:
            # 서버가 늦으면 (작은 서버·사람 많음) 한 번에 조금 더 길게 진행해서 세계 시계가 실제 시간을 따라가게 한다.
            # 예전엔 늦은 만큼 시간을 버려서 실서버 시계가 실제의 0.2배로 흘렀고, 걸음이 1초씩 뒤로 당겨졌다 (2026-12-16).
            dt = TICK
            behind = time.perf_counter() - nxt
            if behind > TICK and scale * fast <= 1.0:   # 배속 시험·밤 빨리 감기는 예전대로
                dt = min(MAX_DT, TICK + behind)
            self.lag_ms = self.lag_ms * 0.98 + max(0.0, behind) * 1000 * 0.02
            nxt += dt / (scale * fast)
            if SLOW_MS:   # 시험용: 작은 서버처럼 일부러 느리게
                time.sleep(SLOW_MS / 1000)
            if self.started:
                # 한 주민이나 한 규칙에서 탈이 나도 세계 시계는 멈추지 않는다 (기록만 남긴다)
                for b in self.bots:
                    try:
                        b.think()
                    except Exception:
                        self._log_crash("bot " + getattr(b, "role", "?"))
                try:
                    w.step(dt)
                except Exception:
                    self._log_crash("step")
                try:
                    fast = w.sleep_skip()   # 모두 잠든 밤은 빨리 (sleep.py)
                except Exception:
                    fast = 1.0
                    self._log_crash("sleep_skip")
            self.tick_n += 1
            if self.tick_n % 1200 == 0:
                self.analytics.save()
            if self.tick_n % (SEND_EVERY * max(1, int(fast))) == 0:
                try:
                    await self.broadcast()
                except Exception:
                    self._log_crash("broadcast")
            delay = nxt - time.perf_counter()
            if delay < -1:
                nxt = time.perf_counter()
            await asyncio.sleep(max(0.0, delay))

    async def broadcast(self):
        w = self.world
        res_diff = [[rid, w.res[rid].amt] for rid in w.res_changed] if w.res_changed else None
        w.res_changed.clear()
        graves = w.graves_list() if w.graves_changed else None
        w.graves_changed = False
        structs = w.structs_list() if w.structs_changed else None
        w.structs_changed = False
        events = w.events
        w.events = []
        sends = []
        if self.content_pending:
            self.content_pending = False
            content = w.content_message()
            for c in list(self.clients):
                if c.person is not None:
                    sends.append(c.send(content))
        for c in list(self.clients):
            if c.person is None:
                continue
            p = self._current(c)
            g, st = graves, structs
            if c.need_full_graves:
                g, st = w.graves_list(), w.structs_list()
                c.need_full_graves = False
            try:
                c.snap_n = getattr(c, "snap_n", 0) + 1
                base = getattr(c, "snap_base", None)
                if base is not None and getattr(c, "snap_for", None) is p and c.snap_n % FULL_EVERY:
                    snap = w.snapshot_light(p, base, res_diff, g, st)   # 사이사이엔 움직이는 것만 새로 (view.py)
                else:
                    snap = w.snapshot(p, res_diff, g, st)
                    c.snap_base, c.snap_for = snap, p
            except Exception:   # 한 사람 화면 만들다 탈이 나도 다른 사람은 계속 받는다
                self._log_crash("snapshot")
                continue
            if events:
                snap["ev"] = events + snap.get("ev", [])
            sends.append(c.send(snap))
        for p in w.people.values():
            p.out = []
        if sends:
            await asyncio.gather(*sends)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=os.environ.get("SEONSA_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("SEONSA_PORT", "8770")))
    ap.add_argument("--open", action="store_true")
    a = ap.parse_args()
    game = Game()
    server = await asyncio.start_server(game.handle, a.host, a.port)
    url = f"http://{'127.0.0.1' if a.host in ('0.0.0.0', '') else a.host}:{a.port}"
    print(f"선사시대 서버가 열렸습니다: {url}")
    print("이 창을 닫으면 게임이 꺼집니다.")
    if a.open:
        webbrowser.open(url)
    stop = asyncio.Event()
    game.stop = stop
    loop = asyncio.get_running_loop()
    for sig in (getattr(signal, "SIGTERM", None), getattr(signal, "SIGINT", None)):
        if sig is None:
            continue
        try:   # 클라우드 서버가 끌 때 보내는 신호를 받으면 저장하고 끝낸다
            loop.add_signal_handler(sig, stop.set)
        except (NotImplementedError, RuntimeError):
            pass   # Windows
    tasks = [asyncio.ensure_future(server.serve_forever()), asyncio.ensure_future(game.loop()),
             asyncio.ensure_future(stop.wait())]
    try:
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for t in done:
            if not t.cancelled() and t.exception():
                raise t.exception()
    finally:
        game.world.save()
        game.analytics.save()
        print("세계를 저장했습니다.")
        for t in tasks:
            t.cancel()
        # 열린 접속을 먼저 끊어야 서버가 기다리지 않고 바로 꺼진다 (Python 3.12+)
        server.close()
        for c in list(game.clients):
            try:
                c.writer.transport.abort()
            except Exception:
                pass
        try:
            await asyncio.wait_for(server.wait_closed(), 5)
        except Exception:
            pass
    return game

if __name__ == "__main__":
    g = None
    try:
        g = asyncio.run(main())
    except KeyboardInterrupt:
        pass
    if g is not None and g.restart:   # 관리자 화면의 "저장하고 다시 켜기"
        print("서버를 다시 켭니다...")
        os.execv(sys.executable, [sys.executable] + [a for a in sys.argv if a != "--open"])
