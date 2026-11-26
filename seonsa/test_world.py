"""선사시대 규칙 검증. 실행: python -m unittest test_world (seonsa 폴더에서)"""
import asyncio
import json
import os
import socket
import base64
import struct
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world as W  # noqa: E402
from bots import spawn_bots  # noqa: E402

_WORLD = None


def fresh_world():
    """지형 생성이 몇 초 걸리므로 한 번 만든 지형을 재사용한다."""
    global _WORLD
    if _WORLD is None:
        _WORLD = W.World()
    w = W.World.__new__(W.World)
    w.__dict__.update({k: v for k, v in _WORLD.__dict__.items()})
    w.res, w.buckets = {}, {}
    w.fires, w.graves, w.people, w.tigers = {}, {}, {}, {}
    w.events, w.res_changed = [], set()
    w.used_names = set()
    w.t = W.DAY_LEN - 600
    w.next_train = w.t + 1
    w.night_index, w.was_night = -1, False
    w._gen_resources()
    return w


def arrive(w, name="시험", job="회사원"):
    p = w.create_person(name, job)
    p.connected = True
    w.next_train = w.t
    w.step()
    assert not p.waiting_train
    p.out.clear()
    return p


def run(w, secs):
    for _ in range(int(secs / W.TICK)):
        w.step()


class Rules(unittest.TestCase):
    def test_train_arrival_and_names_hidden(self):
        w = fresh_world()
        a, b = arrive(w, "가나", "간호사"), arrive(w, "다라", "요리사")
        self.assertLess(W.dist(a.x, a.y, *W.WRECK), 20)
        self.assertEqual(w.label_for(a, b), "낯선 사람 (앞치마 차림)")
        b.x, b.y = a.x + 1, a.y
        w.command(a, {"t": "greet", "id": b.id})
        self.assertEqual(w.label_for(b, a), "가나")
        self.assertEqual(w.label_for(a, b), "낯선 사람 (앞치마 차림)")  # 한쪽만 알게 된다

    def test_gather_craft_build_light_fire(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP
        p.inv.update({"나뭇가지": 5, "돌": 5, "부싯돌": 1, "마른풀": 4})
        w.command(p, {"t": "craft", "r": "돌날"})
        run(w, 2.2)
        self.assertTrue(p.has("돌날"))
        w.command(p, {"t": "craft", "r": "모닥불 자리"})
        run(w, 5.5)
        self.assertEqual(len(w.fires), 1)
        f = next(iter(w.fires.values()))
        w.rng.seed(1)
        for _ in range(20):
            if f.lit:
                break
            w.command(p, {"t": "light", "id": f.id})
            run(w, 3.2)
        self.assertTrue(f.lit)
        fuel = f.fuel
        w.command(p, {"t": "fuel", "id": f.id, "item": "나뭇가지"})
        self.assertGreater(f.fuel, fuel + 50)
        # 불 곁은 따뜻하고, 가지를 넣지 않으면 꺼진다
        p.warmth = 30
        run(w, 5)
        self.assertGreater(p.warmth, 33)
        f.fuel = 1
        run(w, 1.5)
        self.assertFalse(f.lit)

    def test_resource_regrows(self):
        w = fresh_world()
        p = arrive(w)
        r = w.res_near(p.x, p.y, 200, "grass")[0][1]
        p.x, p.y = r.x, r.y
        for _ in range(r.max):
            w.command(p, {"t": "gather", "id": r.id})
            run(w, 1.0)
        self.assertEqual(r.amt, 0)
        self.assertEqual(p.inv.get("마른풀"), r.max)
        run(w, W.GATHER["grass"][3] + 2)
        self.assertEqual(r.amt, 1)

    def test_tiger_hunts_in_dark_but_not_in_firelight(self):
        w = fresh_world()
        safe, lone = arrive(w, "불곁"), arrive(w, "혼자")
        f = W.Fire(w.nid(), W.CAMP[0], W.CAMP[1], safe.id)
        f.lit, f.fuel = True, 900
        w.fires[f.id] = f
        safe.x, safe.y = f.x + 1, f.y
        lone.x, lone.y = f.x + 80, f.y + 40
        w.t = W.DAY_LEN + 10
        w.was_night = True
        tg = W.Tiger(w.nid(), lone.x - 60, lone.y)
        w.tigers[tg.id] = tg
        for _ in range(int(120 / W.TICK)):
            safe.x, safe.y = f.x + 1, f.y
            w.step()
            if lone.downed:
                break
        self.assertTrue(lone.downed)
        self.assertEqual(lone.cause, "호랑이")
        self.assertFalse(safe.downed)
        self.assertGreater(W.dist(tg.x, tg.y, f.x, f.y), f.radius - 0.1)
        run(w, W.DOWNED_TIME + 1)
        self.assertFalse(lone.alive)
        g = next(iter(w.graves.values()))
        self.assertEqual(g.name, "혼자")
        self.assertTrue(any(e["k"] == "dead" for e in lone.out))

    def test_revive_saves_downed(self):
        w = fresh_world()
        a, b = arrive(w, "구조", "간호사"), arrive(w, "환자")
        b.x, b.y = a.x + 1, a.y
        w._down(b, "호랑이")
        w.command(a, {"t": "revive", "id": b.id})
        run(w, 2.2)
        self.assertFalse(b.downed)
        self.assertTrue(b.alive)
        self.assertIn(a.id, b.known)

    def test_death_then_next_train_new_character(self):
        w = fresh_world()
        p = arrive(w, "첫째", "회사원")
        token = p.token = "tok"
        w._die(p, "추위")
        self.assertFalse(p.alive)
        p.next_job, p.next_name = "간호사", "둘째"
        w.command(p, {"t": "respawn"})
        w.next_train = w.t
        w.step()
        new = next(q for q in w.people.values() if q.token == token)
        self.assertNotEqual(new.id, p.id)
        self.assertEqual((new.name, new.job), ("둘째", "간호사"))
        self.assertTrue(new.alive and not new.waiting_train)
        self.assertEqual(len(w.graves), 1)   # 예전 몸은 무덤으로 남는다

    def test_steal_and_witness(self):
        w = fresh_world()
        thief, victim, seer = arrive(w, "도둑"), arrive(w, "주인"), arrive(w, "목격")
        victim.inv = {"열매": 1}
        thief.x, thief.y = victim.x + 1, victim.y
        seer.x, seer.y = victim.x + 5, victim.y
        w.command(thief, {"t": "steal", "id": victim.id})
        run(w, 2.2)
        self.assertEqual(thief.inv.get("열매"), 1)
        self.assertNotIn("열매", victim.inv)
        self.assertTrue(any(e["k"] == "memory" and "훔쳤다" in e["m"] for e in seer.out))

    def test_bots_survive_first_night_with_fire(self):
        w = fresh_world()
        w.t = W.DAY_LEN - W.DUSK_IN
        w.next_train = w.t + 1
        bots = spawn_bots(w)
        end = W.CYCLE + 30
        lit_at_dusk = None
        while w.t < end:
            for b in bots:
                b.think()
            w.step()
            if lit_at_dusk is None and w.is_night:
                lit_at_dusk = any(f.lit for f in w.fires.values())
            for p in w.people.values():
                p.out.clear()
        self.assertTrue(lit_at_dusk, "불지기가 해 지기 전에 불을 피워야 한다")
        self.assertEqual(len(w.bots), 4)


class Server(unittest.TestCase):
    def test_http_and_websocket(self):
        port = 8899
        env = dict(os.environ, SEONSA_PORT=str(port))
        import subprocess
        proc = subprocess.Popen([sys.executable, str(Path(__file__).parent / "server.py"), "--port", str(port)],
                                env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                try:
                    s = socket.create_connection(("127.0.0.1", port), timeout=1)
                    break
                except OSError:
                    time.sleep(0.2)
            s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
            data = b""
            while True:
                chunk = s.recv(65536)
                if not chunk:
                    break
                data += chunk
            self.assertIn("선사시대".encode(), data)
            s = socket.create_connection(("127.0.0.1", port), timeout=10)
            key = base64.b64encode(os.urandom(16)).decode()
            s.sendall(f"GET /ws HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                      f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
            f = s.makefile("rb")
            line = f.readline()
            self.assertIn(b"101", line)
            while f.readline() not in (b"\r\n", b""):
                pass
            payload = json.dumps({"t": "join", "name": "시험", "job": "간호사", "new": True}).encode()
            mask = os.urandom(4)
            s.sendall(struct.pack("!BBH", 0x81, 0x80 | 126, len(payload)) + mask
                      + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

            def read_msg():
                b1, b2 = f.read(2)
                ln = b2 & 0x7F
                if ln == 126:
                    ln = struct.unpack("!H", f.read(2))[0]
                elif ln == 127:
                    ln = struct.unpack("!Q", f.read(8))[0]
                return json.loads(f.read(ln))
            kinds = set()
            me = None
            deadline = time.time() + 20
            while time.time() < deadline:
                m = read_msg()
                kinds.add(m["t"])
                if m["t"] == "s" and m.get("me") and not m["me"]["waiting"]:
                    me = m["me"]
                    break
            self.assertIn("welcome", kinds)
            self.assertIsNotNone(me, "열차가 도착해 캐릭터가 깨어나야 한다")
            self.assertEqual(me["job"], "간호사")
        finally:
            proc.terminate()
            proc.wait()


if __name__ == "__main__":
    unittest.main()
