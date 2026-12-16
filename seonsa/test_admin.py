"""데이터 테이블·라이브 밸런스·관리자 API 시험. 실행: python -m unittest test_admin (seonsa 폴더에서)"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ["SEONSA_BALANCE"] = ""
from game import config as cfg  # noqa: E402
from game.config import B, RECIPES, ITEMS, JOBS  # noqa: E402
import test_world as TW  # noqa: E402


class Tables(unittest.TestCase):
    def test_default_tables_are_valid(self):
        c = cfg.Config(cfg.DATA_DIR, None)
        self.assertEqual(c.validate({"balance": {}, "tables": {}}), [])
        # 밸런스 기본값은 범위 안에 있고, 정수 값은 정수다
        for k, it in c.schema.items():
            self.assertTrue(it["min"] <= it["default"] <= it["max"], k)
            self.assertTrue(it["label"], k)

    def test_recipe_items_exist(self):
        for name, r in RECIPES.items():
            for item in list(r["need"]) + r.get("tools", []):
                self.assertIn(item, ITEMS, f"{name}의 {item}")


class LiveConfig(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.c = cfg.Config(cfg.DATA_DIR, os.path.join(self.dir, "balance_overrides.json"))

    def tearDown(self):
        cfg.load(None)   # 다른 시험을 위해 기본값으로
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_change_history_rollback_and_reload(self):
        v1 = self.c.change(balance={"tiger.bite_damage": 30}, memo="약하게")
        self.assertEqual(B["tiger.bite_damage"], 30)
        v2 = self.c.change(balance={"tiger.bite_damage": 60, "person.inv_limit": 30})
        self.assertEqual((B["tiger.bite_damage"], B["person.inv_limit"]), (60, 30))
        self.assertEqual(v2, v1 + 1)
        # 다시 켜도 남아 있다
        c2 = cfg.Config(cfg.DATA_DIR, os.path.join(self.dir, "balance_overrides.json"))
        self.assertEqual(c2.version, v2)
        self.assertEqual(B["tiger.bite_damage"], 60)
        # 되돌리기
        c2.rollback(v1)
        self.assertEqual(B["tiger.bite_damage"], 30)
        self.assertEqual(B["person.inv_limit"], 24)
        self.assertEqual(c2.history[-1]["rollback_to"], v1)
        c2.rollback(0)
        self.assertEqual(B["tiger.bite_damage"], 45.0)

    def test_validation_rejects_bad_values(self):
        for bad in ({"tiger.bite_damage": -1}, {"tiger.bite_damage": "많이"}, {"person.inv_limit": 2.5},
                    {"없는값": 1}, {"tiger.stalk_min": 20, "tiger.stalk_max": 5}):
            with self.assertRaises(cfg.ConfigError, msg=bad):
                self.c.change(balance=bad)
        with self.assertRaises(cfg.ConfigError):
            self.c.change(tables={"recipes": {"돌창": dict(RECIPES["돌창"], need={"없는물건": 1})}})
        with self.assertRaises(cfg.ConfigError):
            self.c.change(tables={"recipes": {"새레시피": {"need": {"돌": 1}, "time": 1, "hint": ""}}})
        self.assertEqual(self.c.version, 0)
        self.assertEqual(B["tiger.bite_damage"], 45.0)

    def test_table_edit_goes_live_and_keeps_only_diff(self):
        e = json.loads(json.dumps(RECIPES["돌창"]))
        e["time"] = 2.0
        e["need"]["나뭇가지"] = 1
        self.c.change(tables={"recipes": {"돌창": e}})
        self.assertEqual(RECIPES["돌창"]["time"], 2.0)
        self.assertEqual(RECIPES["돌창"]["need"], {"돌날": 1, "나뭇가지": 1, "끈": 1})
        self.assertEqual(set(self.c.overrides["tables"]["recipes"]["돌창"]), {"time", "need"})
        self.c.change(tables={"recipes": {"돌창": None}})
        self.assertEqual(RECIPES["돌창"]["time"], 4.0)
        self.assertNotIn("recipes", self.c.overrides["tables"])

    def test_world_uses_new_values_without_restart(self):
        w = TW.fresh_world()
        cfg.listen(w._on_config_changed)
        p = TW.arrive(w, "가나", "회사원")
        self.c.change(balance={"person.inv_limit": 5})
        p.inv = {}
        self.assertEqual(p.add("돌", 10), 5)
        # 직업 재능: 간호사는 일으키는 시간이 기본값의 절반, 기본값을 바꿔도 재능 값은 그대로
        self.c.change(balance={"person.revive_time": 8.0})
        n = TW.arrive(w, "다라", "간호사")
        self.assertEqual(p.perk("person.revive_time"), 8.0)
        self.assertEqual(n.perk("person.revive_time"), JOBS["간호사"]["perks"]["person.revive_time"])
        # 자원 최대량을 줄이면 이미 있는 자원도 맞춰진다
        self.c.change(tables={"resources": {"grass": dict(self.c.defaults_tables["resources"]["grass"], max=1)}})
        self.assertTrue(all(r.max == 1 and r.amt <= 1 for r in w.res.values() if r.kind == "grass"))


class WS:
    """시험용 아주 작은 WebSocket 손님"""

    def __init__(self, port):
        import base64
        import socket
        self.s = socket.create_connection(("127.0.0.1", port), timeout=10)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(f"GET /ws HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                       f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        self.f = self.s.makefile("rb")
        assert b"101" in self.f.readline()
        while self.f.readline() not in (b"\r\n", b""):
            pass

    def send(self, obj):
        import struct
        payload = json.dumps(obj).encode()
        mask = os.urandom(4)
        self.s.sendall(struct.pack("!BBH", 0x81, 0x80 | 126, len(payload)) + mask
                       + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def recv(self):
        import struct
        b1, b2 = self.f.read(2)
        ln = b2 & 0x7F
        if ln == 126:
            ln = struct.unpack("!H", self.f.read(2))[0]
        elif ln == 127:
            ln = struct.unpack("!Q", self.f.read(8))[0]
        return json.loads(self.f.read(ln))

    def until(self, pred, secs=15):
        import time
        end = time.time() + secs
        while time.time() < end:
            m = self.recv()
            if pred(m):
                return m
        raise AssertionError("기다린 메시지가 오지 않았다")

    def close(self):
        self.f.close()
        self.s.close()


class AdminHTTP(unittest.TestCase):
    """실제 서버를 띄워 로그인·권한·값 바꾸기·화면 전송을 확인한다."""

    @classmethod
    def setUpClass(cls):
        import socket
        import subprocess
        import time
        cls.dir = tempfile.mkdtemp()
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        cls.port = s.getsockname()[1]
        s.close()
        env = dict(os.environ, SEONSA_PORT=str(cls.port), SEONSA_SAVE=os.path.join(cls.dir, "w.json"),
                   SEONSA_ADMIN_PASSWORD="test-password-123", SEONSA_BALANCE=os.path.join(cls.dir, "bo.json"))
        cls.proc = subprocess.Popen([sys.executable, "server.py"], cwd=str(Path(__file__).resolve().parent), env=env,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(150):
            try:
                cls.req("GET", "/health")
                break
            except OSError:
                time.sleep(0.2)

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(10)
        shutil.rmtree(cls.dir, ignore_errors=True)

    @classmethod
    def req(cls, method, path, body=None, cookie=None, csrf=True):
        import http.client
        h = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=10)
        headers = {"Content-Type": "application/json"}
        if csrf:
            headers["X-Admin"] = "1"
        if cookie:
            headers["Cookie"] = cookie
        h.request(method, path, json.dumps(body).encode() if body is not None else None, headers)
        r = h.getresponse()
        data = r.read()
        try:
            data = json.loads(data)
        except ValueError:
            pass
        return r.status, data, r.getheader("Set-Cookie")

    def login(self):
        code, _, ck = self.req("POST", "/admin/api/login", {"password": "test-password-123"})
        self.assertEqual(code, 200)
        return ck.split(";")[0]

    def test_auth(self):
        self.assertEqual(self.req("GET", "/admin/api/state")[0], 401)
        self.assertEqual(self.req("POST", "/admin/api/login", {"password": "틀림"})[0], 401)
        code, body, _ = self.req("GET", "/admin/")
        self.assertEqual(code, 200)
        ck = self.login()
        self.assertEqual(self.req("GET", "/admin/api/state", cookie=ck)[0], 200)
        # 다른 사이트가 몰래 보내는 POST(X-Admin 머리글 없음)는 막는다
        self.assertEqual(self.req("POST", "/admin/api/announce", {"text": "x"}, cookie=ck, csrf=False)[0], 403)
        self.assertEqual(self.req("GET", "/admin/../server.py")[0], 404)

    def test_change_and_push_to_players(self):
        ck = self.login()
        ws = WS(self.port)
        ws.send({"t": "join", "name": "관리시험", "job": "요리사"})
        ws.until(lambda m: m.get("t") == "welcome")
        e = dict(self.req("GET", "/admin/api/config", cookie=ck)[1]["tables"]["items"]["열매"])
        e["desc"] = "새 설명"
        code, body, _ = self.req("POST", "/admin/api/config", {"tables": {"items": {"열매": e}}, "memo": "시험"}, cookie=ck)
        self.assertEqual(code, 200, body)
        m = ws.until(lambda m: m.get("t") == "content")
        self.assertEqual(m["items"]["열매"], "새 설명")
        code, body, _ = self.req("POST", "/admin/api/config", {"balance": {"tiger.hp": 9999}}, cookie=ck)
        self.assertEqual(code, 400)
        h = self.req("GET", "/admin/api/history", cookie=ck)[1]
        self.assertEqual(h["history"][0]["memo"], "시험")
        self.assertEqual(self.req("POST", "/admin/api/announce", {"text": "안녕하세요"}, cookie=ck)[0], 200)
        ws.until(lambda m: any("안녕하세요" in e.get("m", "") for e in m.get("ev", [])))
        self.assertGreaterEqual(self.req("GET", "/admin/api/metrics", cookie=ck)[1]["players"], 1)
        ws.close()


if __name__ == "__main__":
    unittest.main()
