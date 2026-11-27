"""운영 지표: 나중에 재방문율(D1/D7)·플레이 시간·첫 밤 생존율을 볼 수 있게 서버가 조용히 기록한다.

개인 정보 없음: 브라우저마다 만든 무작위 토큰의 해시와 날짜·시간만 남긴다. AI 주민은 세지 않는다.
날짜는 한국 시간(UTC+9) 기준.
"""
import hashlib
import json
import os
import time
from pathlib import Path

KST = 9 * 3600


def _day(ts):
    return int((ts + KST) // 86400)


def _date(day):
    return time.strftime("%Y-%m-%d", time.gmtime(day * 86400))


class Analytics:
    def __init__(self, path):
        self.path = Path(path) if path else None
        self.players = {}     # 토큰 해시 -> {"first": 날, "days": [날...], "play": 초, "sessions": n, "lives": n, "first_night": 0/1/None}
        self.open = {}        # 접속 id -> (토큰 해시, 시작 시각)
        self.deaths = {}      # 사인 -> 수 (사람만)
        if self.path and self.path.exists():
            try:
                d = json.loads(self.path.read_text(encoding="utf-8"))
                self.players, self.deaths = d.get("players", {}), d.get("deaths", {})
            except Exception as e:
                print("지표 파일을 읽지 못했습니다:", e)

    @staticmethod
    def _key(token):
        return hashlib.sha256(("seonsa:" + token).encode()).hexdigest()[:16]

    def session_start(self, conn_id, token, now=None):
        now = now or time.time()
        k = self._key(token)
        p = self.players.setdefault(k, {"first": _day(now), "days": [], "play": 0, "sessions": 0, "lives": 0})
        d = _day(now)
        if d not in p["days"]:
            p["days"].append(d)
        p["sessions"] += 1
        self.open[conn_id] = (k, now)

    def session_end(self, conn_id, now=None):
        k, start = self.open.pop(conn_id, (None, None))
        if k and k in self.players:
            self.players[k]["play"] += max(0, (now or time.time()) - start)

    def life_ended(self, token, cause, nights):
        if not token:
            return
        p = self.players.get(self._key(token))
        if p is None:
            return
        p["lives"] += 1
        if p["lives"] == 1:
            p["first_night"] = 1 if nights >= 1 else 0
        self.deaths[cause] = self.deaths.get(cause, 0) + 1

    def save(self):
        if not self.path:
            return
        now = time.time()
        for cid, (k, start) in list(self.open.items()):   # 접속 중인 시간도 반영해 두고 다시 잰다
            self.players[k]["play"] += now - start
            self.open[cid] = (k, now)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"players": self.players, "deaths": self.deaths}), encoding="utf-8")
        os.replace(tmp, self.path)

    def report(self, now=None):
        today = _day(now or time.time())
        ps = list(self.players.values())

        def retention(n):
            base = [p for p in ps if p["first"] + n <= today]
            if not base:
                return None, 0
            back = sum(1 for p in base if p["first"] + n in p["days"])
            return round(100 * back / len(base)), len(base)

        d1, d1n = retention(1)
        d7, d7n = retention(7)
        sessions = sum(p["sessions"] for p in ps)
        play = sum(p["play"] for p in ps)
        firsts = [p["first_night"] for p in ps if p.get("first_night") is not None]
        by_day = {}
        for p in ps:
            for d in p["days"]:
                by_day[d] = by_day.get(d, 0) + 1
        recent = [[_date(d), by_day.get(d, 0), sum(1 for p in ps if p["first"] == d)] for d in range(today - 13, today + 1)]
        return {
            "players": len(ps), "today": by_day.get(today, 0),
            "d1": d1, "d1_base": d1n, "d7": d7, "d7_base": d7n,
            "avg_session_min": round(play / sessions / 60, 1) if sessions else None,
            "avg_play_min": round(play / len(ps) / 60, 1) if ps else None,
            "first_night_survival": round(100 * sum(firsts) / len(firsts)) if firsts else None, "first_night_base": len(firsts),
            "deaths": sorted(self.deaths.items(), key=lambda e: -e[1]),
            "daily": recent,
        }
