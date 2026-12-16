"""운동회 달리기 (사백서른넷째 장 "운동회").

- **청백기**(Struct "청백기", place "track": 나뭇가지 4 + 삼베 1 + 쪽물 1): 출발선에 꽂는 파랑·하양 깃발. 초등학교 가을 운동회.
- 시합 열기(race_open{id}): 깃발 곁(B["race.join"]m)에 선 사람(주민 포함, 둘 이상)이 함께 출발한다.
  결승선은 깃발에서 동쪽으로 B["race.len"]m (view raceGoal). B["race.secs"]초 안에 닿아야 한다.
  · 사람은 직접 달린다: 결승선 B["race.finish"]m 안에 들어오면 들어온 차례가 적힌다.
  · 주민(bot)은 제 걸음으로 달린 셈 친다: 걸리는 시간 = 거리 / (달리기 속도 × 0.75~1.05).
- 끝나면 1등은 기쁨(joy)과 상(조가비 B["race.prize"]개, 깃발 주인이 없으면 하늘에서)과 race_wins,
  모두 서로 이름을 알게 되고(known), 뛴 사람은 달리기 솜씨(race_runs)가 붙는다:
  race_runs 하나마다 달리기 기력 소모 × (1 - B["race.fit"]), 최대 B["race.fit_max"] (survival 달리기 기력).
- 기록: race_built, race_runs, race_wins, race_opened.
"""
import math

from ..config import B
from ..terrain import dist

FLAG = "청백기"


class UndonghoeSystem:
    COMMANDS = {"race_open": ("_cmd_race_open", True)}

    def race_built(self, p, name):
        if name != FLAG:
            return
        p.race_built = getattr(p, "race_built", 0) + 1
        if p.race_built <= 1 and not p.bot:
            p.say("파랑·하양 깃발을 출발선에 꽂았다. 청군 이겨라, 백군 이겨라! 가을 운동회 달리기가 떠오른다.", "good")

    def _races(self):
        r = getattr(self, "races", None)
        if r is None:
            r = self.races = {}
        return r

    def race_goal(self, s):
        return s.x + B["race.len"], s.y

    def _cmd_race_open(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != FLAG or dist(s.x, s.y, p.x, p.y) > B["race.join"]:
            return p.say("청백기 곁에서 시합을 연다.")
        rc = self._races()
        if s.id in rc:
            return p.say("벌써 달리고 있다!")
        runners = [o for o in self.people.values() if o.alive and o.present and not o.downed and dist(o.x, o.y, s.x, s.y) <= B["race.join"]]
        if len(runners) < 2:
            return p.say("함께 뛸 사람이 곁에 있어야 한다. 이웃을 불러 모으자.")
        gx, gy = self.race_goal(s)
        bots = {}
        for o in runners:
            if o.bot:
                d = dist(o.x, o.y, gx, gy)
                bots[o.id] = self.t + d / (B["person.run_speed"] * (0.75 + 0.3 * self.rng.random()))
        rc[s.id] = {"by": p.id, "start": self.t, "until": self.t + B["race.secs"], "runners": [o.id for o in runners], "bots": bots, "order": []}
        p.race_opened = getattr(p, "race_opened", 0) + 1
        self.broadcast("\"제자리에- 준비- 땅!\" 청백기 앞에서 달리기 시합이 시작됐다!", "sound", s.x, s.y, 40, snd="bell")
        for o in runners:
            if not o.bot:
                o.say(f"땅! 동쪽 {int(B['race.len'])}m 결승선까지 달려라! (뛰기)", "good")
        return True

    def _step_undonghoe(self, dt):
        rc = getattr(self, "races", None)
        if not rc:
            return
        for sid, r in list(rc.items()):
            s = self.structs.get(sid)
            if not s:
                del rc[sid]
                continue
            gx, gy = self.race_goal(s)
            for pid in r["runners"]:
                if pid in r["order"]:
                    continue
                o = self.people.get(pid)
                if not o or not o.alive:
                    continue
                if o.bot:
                    if self.t >= r["bots"].get(pid, math.inf):
                        r["order"].append(pid)
                elif dist(o.x, o.y, gx, gy) <= B["race.finish"]:
                    r["order"].append(pid)
                    o.say(f"결승선! {len(r['order'])}등으로 들어왔다. ({self.t - r['start']:.1f}초)", "good")
            if len(r["order"]) >= len(r["runners"]) or self.t >= r["until"]:
                del rc[sid]
                self._race_end(s, r)

    def _race_end(self, s, r):
        names = []
        for i, pid in enumerate(r["order"]):
            o = self.people.get(pid)
            if o:
                names.append(f"{i + 1}등 {o.name}")
        runners = [self.people[pid] for pid in r["runners"] if pid in self.people]
        for o in runners:
            o.race_runs = getattr(o, "race_runs", 0) + 1
            for q in runners:
                if q is not o:
                    o.known.add(q.id)
        if r["order"]:
            w = self.people.get(r["order"][0])
            if w:
                w.race_wins = getattr(w, "race_wins", 0) + 1
                w.joy = max(getattr(w, "joy", 0.0), B["yut.joy"])
                prize = int(B["race.prize"])
                owner = self.people.get(s.owner)
                if owner is not None and owner is not w and owner.inv.get("조가비", 0) >= prize:
                    owner.take("조가비", prize)
                if prize:
                    w.add("조가비", prize)
                if not w.bot:
                    w.say(f"1등이다! 상으로 조가비 {prize}개를 받았다. 손등에 도장 대신 숯 동그라미.", "good")
        msg = "달리기 끝! " + (", ".join(names) if names else "아무도 결승선에 닿지 못했다.")
        self.broadcast(msg, "world", s.x, s.y, 60)

    def race_fit(self, p):
        """survival 달리기 기력 소모에 곱한다."""
        n = getattr(p, "race_runs", 0)
        return 1.0 - min(B["race.fit_max"], n * B["race.fit"])

    def race_view(self, viewer):
        """곁의 달리기: [깃발 id, 결승 x, y, 남은 초, 들어온 수, 뛰는 수, 내 등수(0 아직)]"""
        out = []
        for sid, r in (getattr(self, "races", None) or {}).items():
            s = self.structs.get(sid)
            if not s or (viewer.id not in r["runners"] and dist(s.x, s.y, viewer.x, viewer.y) > 60):
                continue
            gx, gy = self.race_goal(s)
            mine = r["order"].index(viewer.id) + 1 if viewer.id in r["order"] else 0
            out.append([sid, round(gx, 1), round(gy, 1), max(0, int(r["until"] - self.t)), len(r["order"]), len(r["runners"]), mine, viewer.id in r["runners"]])
        return out
