"""운영자(관리자) 화면 /admin 과 그 API.

- 로그인: 비밀번호 → 12시간짜리 세션 쿠키. 5번 틀리면 5분 막힘.
  비밀번호 순서: 서버 디스크의 admin_password.json(관리자 화면에서 바꾼 것) > 환경 변수 SEONSA_ADMIN_PASSWORD > data/admin.json 의 기본 해시.
- 밸런스·테이블 바꾸기(검증 후 바로 적용), 변경 이력, 되돌리기, 내보내기·가져오기.
- 운영 도구: 공지, 날씨 바꾸기, 지금 저장, 저장 후 다시 켜기.
"""
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

from game import config as cfg

ROOT = Path(__file__).resolve().parent
ADMIN_UI = ROOT / "admin"
SESSION_SECS = 12 * 3600
FAIL_LIMIT, FAIL_WINDOW = 5, 300
MAX_BODY = 512 * 1024


def hash_password(pw, salt=None, rounds=200_000):
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), rounds).hex()
    return {"algo": "pbkdf2_sha256", "rounds": rounds, "salt": salt, "hash": h}


def check_hash(pw, rec):
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), rec["salt"].encode(), int(rec["rounds"])).hex()
    return hmac.compare_digest(h, rec["hash"])


class AdminAPI:
    def __init__(self, game):
        self.game = game
        self.sessions = {}     # 토큰 -> 만료 시각
        self.fails = {}        # ip -> [시각...]
        self.started = time.time()
        store = cfg.CONFIG.overrides_path.parent if cfg.CONFIG.overrides_path else ROOT / "save"
        self.pw_path = store / "admin_password.json"

    # ── 비밀번호 ──
    def _password_record(self):
        if self.pw_path.exists():
            try:
                return json.loads(self.pw_path.read_text(encoding="utf-8")), "changed"
            except Exception:
                pass
        env = os.environ.get("SEONSA_ADMIN_PASSWORD")
        if env:
            return {"plain": env}, "env"
        try:
            return json.loads((ROOT / "data" / "admin.json").read_text(encoding="utf-8"))["password"], "default"
        except Exception:
            return None, "none"

    def _check_password(self, pw):
        rec, _ = self._password_record()
        if not rec or not isinstance(pw, str) or not pw:
            return False
        if "plain" in rec:
            return hmac.compare_digest(pw.encode(), rec["plain"].encode())
        return check_hash(pw, rec)

    # ── 세션 ──
    def _session(self, headers):
        for part in headers.get("cookie", "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "seonsa_admin":
                exp = self.sessions.get(v)
                if exp and exp > time.time():
                    return v
        return None

    @staticmethod
    def _ip(headers, peer):
        return headers.get("fly-client-ip") or headers.get("x-forwarded-for", "").split(",")[0].strip() or peer

    # ── 요청 처리: (상태, 내용 종류, 몸통, 추가 헤더) 를 돌려준다 ──
    def handle(self, method, path, headers, body, peer):
        if path == "/admin":
            return 301, "text/plain", b"", {"Location": "/admin/"}
        if path == "/admin/":
            return self._file("index.html")
        if path.startswith("/admin/") and not path.startswith("/admin/api/"):
            return self._file(path[len("/admin/"):])
        name = path[len("/admin/api/"):]
        if method == "POST" and headers.get("x-admin") != "1":   # 다른 사이트에서 몰래 보내는 요청 막기
            return self._json(403, {"error": "잘못된 요청"})
        try:
            data = json.loads(body.decode("utf-8")) if body else {}
        except ValueError:
            return self._json(400, {"error": "JSON 이 아니다"})
        if not isinstance(data, dict):
            return self._json(400, {"error": "JSON 객체가 아니다"})
        if name == "login" and method == "POST":
            return self._login(data, headers, peer)
        if name == "logout" and method == "POST":
            tok = self._session(headers)
            self.sessions.pop(tok, None)
            return self._json(200, {"ok": True}, {"Set-Cookie": "seonsa_admin=; Path=/admin; Max-Age=0; HttpOnly; SameSite=Strict"})
        if not self._session(headers):
            return self._json(401, {"error": "로그인이 필요하다"})
        fn = getattr(self, f"api_{method.lower()}_{name}", None)
        if fn is None:
            return self._json(404, {"error": "없는 기능"})
        try:
            return self._json(200, fn(data))
        except cfg.ConfigError as e:
            return self._json(400, {"error": str(e)})
        except Exception as e:
            print("관리자 API 오류:", type(e).__name__, e)
            return self._json(500, {"error": f"{type(e).__name__}: {e}"})

    def _login(self, data, headers, peer):
        ip = self._ip(headers, peer)
        now = time.time()
        recent = [t for t in self.fails.get(ip, []) if now - t < FAIL_WINDOW]
        self.fails[ip] = recent
        if len(recent) >= FAIL_LIMIT:
            return self._json(429, {"error": "여러 번 틀려 5분 동안 막혔다"})
        if not self._check_password(data.get("password")):
            recent.append(now)
            return self._json(401, {"error": "비밀번호가 틀렸다"})
        self.fails.pop(ip, None)
        tok = secrets.token_urlsafe(32)
        self.sessions = {k: v for k, v in self.sessions.items() if v > now}
        self.sessions[tok] = now + SESSION_SECS
        secure = "; Secure" if headers.get("x-forwarded-proto") == "https" else ""
        _, source = self._password_record()
        return self._json(200, {"ok": True, "default_password": source == "default"},
                          {"Set-Cookie": f"seonsa_admin={tok}; Path=/admin; Max-Age={SESSION_SECS}; HttpOnly; SameSite=Strict{secure}"})

    def _file(self, rel):
        f = (ADMIN_UI / rel).resolve()
        if ADMIN_UI.resolve() not in f.parents or not f.is_file():
            return 404, "text/plain", b"not found", {}
        ctype = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                 ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}.get(f.suffix, "application/octet-stream")
        return 200, ctype, f.read_bytes(), {"X-Frame-Options": "DENY"}

    @staticmethod
    def _json(code, obj, extra=None):
        return code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode(), extra or {}

    # ── 현황 ──
    def api_get_state(self, data):
        g, w = self.game, self.game.world
        people = []
        for p in w.people.values():
            people.append({"id": p.id, "name": p.name, "job": p.job, "bot": getattr(p.bot, "role", None),
                           "online": p.connected or p.bot is not None, "alive": p.alive, "downed": p.downed,
                           "waiting": p.waiting_train, "hp": round(p.hp), "hunger": round(p.hunger),
                           "warmth": round(p.warmth), "x": round(p.x), "y": round(p.y),
                           "lived": round(w.t - p.born), "nights": p.nights,
                           "village": w.villages.get(getattr(p, "village", None), {}).get("name")})
        kinds = {}
        for a in w.animals.values():
            kinds[a.kind] = kinds.get(a.kind, 0) + 1
        return {
            "uptime": round(time.time() - self.started), "started": g.started,
            "day": w.day_no, "tod": round(w.tod), "night": w.is_night, "until_dusk": round(w.until_dusk()),
            "season": w.season, "weather": w.weather, "flood": round(w.flood, 1),
            "online": g.players_online(), "max_players": g.max_players, "connections": len(g.clients),
            "people": people, "fires": sum(1 for f in w.fires.values() if f.lit), "fire_spots": len(w.fires),
            "tigers": [[round(t.x), round(t.y), t.state] for t in w.tigers.values()], "animals": kinds,
            "structs": len(w.structs), "villages": [[v["name"], v["founder_name"], len(v["members"])] for v in w.villages.values()],
            "inventions": w.inventions, "lives": w.lives[:10], "graves": sum(1 for x in w.graves.values() if x.name),
            "config_version": cfg.CONFIG.version, "save_path": str(w.save_path) if w.save_path else None,
        }

    def api_get_metrics(self, data):
        return self.game.analytics.report()

    # ── 밸런스·테이블 ──
    def api_get_config(self, data):
        return cfg.CONFIG.describe()

    def api_post_config(self, data):
        v = cfg.CONFIG.change(balance=data.get("balance"), tables=data.get("tables"),
                              memo=data.get("memo", ""), who=data.get("who") or "관리자")
        if data.get("tables"):
            self.game.push_content()
        return {"ok": True, "version": v, "config": cfg.CONFIG.describe()}

    def api_get_history(self, data):
        return {"version": cfg.CONFIG.version,
                "history": [{k: h[k] for k in ("v", "at", "ts", "who", "memo", "changes", "rollback_to") if k in h}
                            for h in reversed(cfg.CONFIG.history)]}

    def api_post_rollback(self, data):
        v = cfg.CONFIG.rollback(int(data.get("version", -1)))
        self.game.push_content()
        return {"ok": True, "version": v}

    def api_post_reset(self, data):
        v = cfg.CONFIG.change(reset="all", memo=data.get("memo") or "모든 값을 기본값으로")
        self.game.push_content()
        return {"ok": True, "version": v}

    def api_get_export(self, data):
        return cfg.CONFIG.export()

    def api_post_import(self, data):
        o = data.get("overrides")
        if not isinstance(o, dict):
            raise cfg.ConfigError("내보낸 파일의 overrides 가 없다")
        new = cfg.Config._clean(o)
        errs = cfg.CONFIG.validate(new)
        if errs:
            raise cfg.ConfigError("; ".join(errs[:8]))
        v = cfg.CONFIG._commit(new, data.get("memo") or "파일에서 가져옴", "관리자")
        self.game.push_content()
        return {"ok": True, "version": v}

    # ── 운영 도구 ──
    def api_post_announce(self, data):
        text = str(data.get("text", "")).strip()[:200]
        if not text:
            raise cfg.ConfigError("공지 내용이 비었다")
        self.game.world.broadcast(f"[알림] {text}", "legend")
        return {"ok": True}

    def api_post_weather(self, data):
        if not self.game.world.set_weather(data.get("weather"), float(data.get("secs", 600))):
            raise cfg.ConfigError("모르는 날씨")
        return {"ok": True}

    def api_post_save(self, data):
        w = self.game.world
        if not w.save_path:
            raise cfg.ConfigError("저장 경로가 없다")
        w.save()
        return {"ok": True, "path": str(w.save_path)}

    def api_post_restart(self, data):
        self.game.request_restart()
        return {"ok": True}

    def api_post_password(self, data):
        if not self._check_password(data.get("old")):
            raise cfg.ConfigError("지금 비밀번호가 틀렸다")
        new = data.get("new")
        if not isinstance(new, str) or len(new) < 10:
            raise cfg.ConfigError("새 비밀번호는 10자 이상")
        self.pw_path.parent.mkdir(parents=True, exist_ok=True)
        self.pw_path.write_text(json.dumps(hash_password(new)), encoding="utf-8")
        try:
            os.chmod(self.pw_path, 0o600)
        except OSError:
            pass
        return {"ok": True}
