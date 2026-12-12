"""줄타기 (사백일흔여섯째 장 "줄타기").

- **줄타기 줄**(Struct, place "tightrope": 장작 4 + 끈 4, 돌도끼): 동서로 B["jtg.len"]m 떨어진 두 기둥 사이에 맨 줄.
- 서쪽 기둥 곁(B["jtg.reach"]m)에서 줄에 오르면(jtg_on{id}) 부채를 펴 들고 동쪽으로 한 발 한 발 (B["jtg.speed"]m/초) 걸어간다.
  몸이 기우는 정도(sway, -1 왼쪽 ~ 1 오른쪽)는 저절로 커지고(B["jtg.grav"]) 바람이 흔든다(B["jtg.wind"], 비·폭풍이면 더).
  부채를 기울여(jtg_lean{d: -1 왼쪽 | 1 오른쪽}) 반대로 버티자. |sway|가 1에 닿으면 떨어진다 (체력 B["jtg.fall_hp"], jtg_fall).
- 끝까지 건너면 큰 기쁨(B["jtg.joy"]초). 곁(B["jtg.see"]m)에서 지켜본 이웃마다 조가비 B["jtg.tip"]개를 던져 준다 (주민은 세 명까지).
  사람이 줄에 오르면 곁의 주민이 구경하러 모인다.
- 출근길 만원 지하철에서 손잡이도 못 잡고 버티던 균형 감각이 여기서 쓸모 있을 줄이야.
- 기록: jtg_cross(건넌 수), jtg_fall(떨어진 수).
"""
import math

from ..config import B
from ..terrain import dist

ROPE = "줄타기 줄"


class JultagiSystem:
    COMMANDS = {"jtg_on": ("_cmd_jt_on", True), "jtg_lean": ("_cmd_jt_lean", True)}

    def jtg_on(self, p):
        return getattr(p, "jtg", None) is not None

    def jtg_ends(self, s):
        h = B["jtg.len"] / 2
        return (s.x - h, s.y), (s.x + h, s.y)

    def jtg_view(self, p):
        j = getattr(p, "jtg", None)
        if not j:
            return None
        return [j["sid"], round(j["pos"] / B["jtg.len"], 3), round(j["sway"], 3)]

    def jtg_gear(self, p):
        j = getattr(p, "jtg", None)
        return f"jtg:{int(round(j['sway'] * 100))}" if j else None

    def _cmd_jt_on(self, p, msg):
        if self.jtg_on(p):
            return p.say("이미 줄 위다.")
        s = self.structs.get(msg.get("id"))
        if s is None:
            cands = [s for s in self.structs.values() if s.kind == ROPE]
            s = min(cands, key=lambda s: dist(self.jtg_ends(s)[0][0], s.y, p.x, p.y)) if cands else None
        if not s or s.kind != ROPE:
            return p.say("줄타기 줄이 없다.")
        (wx, wy), _ = self.jtg_ends(s)
        if dist(wx, wy, p.x, p.y) > B["jtg.reach"]:
            return p.say("서쪽 기둥 곁에서 줄에 오르자.")
        if self.dark >= 0.7:
            return p.say("어두워서 줄이 안 보인다. 날이 밝으면 타자.")
        p.jtg = {"sid": s.id, "pos": 0.0, "sway": 0.0, "vs": 0.0, "lean": -1e9}
        p.action = None
        p.x, p.y = wx, wy
        p.say("부채를 촤르르 펴 들고 줄 위에 올라섰다. 아래는 보지 말자. 몸이 기울면 반대로 부채를 기울이자.", "info")
        return True

    def _cmd_jt_lean(self, p, msg):
        j = getattr(p, "jtg", None)
        if not j:
            return
        if self.t - j["lean"] < B["jtg.lean_gap"]:
            return True
        d = -1 if (msg.get("d") or 0) < 0 else 1
        j["lean"] = self.t
        j["vs"] += d * B["jtg.push"]
        return True

    def _jt_off(self, p, s, ok):
        j = p.jtg
        p.jtg = None
        if ok:
            p.jtg_cross = getattr(p, "jtg_cross", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["jtg.joy"])
            tip, bots = 0, 0
            for o in self.people.values():
                if o is p or not o.alive or not o.present or dist(o.x, o.y, s.x, s.y) > B["jtg.see"]:
                    continue
                if o.bot:
                    if bots >= 3:
                        continue
                    bots += 1
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.joy = max(getattr(o, "joy", 0.0), B["jtg.joy"] * 0.5)
                o.known.add(p.id)
                p.known.add(o.id)
                tip += int(B["jtg.tip"])
            if tip:
                p.add("조가비", tip)
            p.say("끝까지 건넜다! 줄에서 훌쩍 뛰어내리자 " + (f"구경꾼들이 \"얼씨구!\" 손뼉을 치며 조가비 {tip}개를 던져 준다." if tip else "아무도 못 봤지만 가슴이 벅차다."), "good")
        else:
            p.jtg_fall = getattr(p, "jtg_fall", 0) + 1
            p.hp = max(1.0, p.hp - B["jtg.fall_hp"])
            side = "왼쪽" if j["sway"] < 0 else "오른쪽"
            p.say(f"앗! 몸이 {side}으로 기울더니 줄에서 떨어졌다. 엉덩방아를 찧었다. 기울 땐 반대로 부채를 기울이자.", "warn")
            p.y += 0.8 if j["sway"] > 0 else -0.8

    def _step_jultagi(self, dt):
        on = [p for p in self.people.values() if getattr(p, "jtg", None)]
        crowd_hosts = set()
        for p in on:
            j = p.jtg
            s = self.structs.get(j["sid"])
            if not s or not p.alive or not p.present or p.downed:
                p.jtg = None
                continue
            stormy = self.weather in ("rain", "storm")
            push = (self.rng.random() - 0.5) * 2 * B["jtg.wind"] * (2.0 if stormy else 1.0)
            j["vs"] += (j["sway"] * B["jtg.grav"] + push) * dt
            j["vs"] *= max(0.0, 1.0 - B["jtg.damp"] * dt)
            j["sway"] += j["vs"] * dt
            j["pos"] += B["jtg.speed"] * dt
            (wx, wy), _ = self.jtg_ends(s)
            p.x, p.y = wx + j["pos"], wy
            p.action = None
            if abs(j["sway"]) >= 1.0:
                self._jt_off(p, s, False)
                continue
            if j["pos"] >= B["jtg.len"]:
                self._jt_off(p, s, True)
                continue
            if not p.bot:
                crowd_hosts.add((p.id, s.id))
        for pid, sid in crowd_hosts:   # 구경꾼이 모인다
            host, s = self.people[pid], self.structs[sid]
            host.gather_until, host.gather_at = self.t + 3, (s.x, s.y + 3.5)
            if sum(1 for o in self.people.values() if o.bot and getattr(o.bot, "listen_to", None) == host.id) < 2:
                for o in sorted((o for o in self.people.values() if o.bot and o.alive and o.present and not o.downed
                                 and o.bot.role != "thief" and getattr(o.bot, "listen_to", None) is None
                                 and dist(o.x, o.y, s.x, s.y) < B["jtg.call"]), key=lambda o: dist(o.x, o.y, s.x, s.y))[:2]:
                    o.bot.listen_to = host.id
