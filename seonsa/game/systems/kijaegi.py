"""키 재기 (오백일흔한째 장 "키 재기").

- 걸음마를 뗀 아이(agi.py b["walked"])를 집 기둥에 세우고 머리 위에 돌날로 금을 긋는다 (kjg_mark{id}).
  내 집(짝의 집 포함) 곁(B["kjg.r"]m)에서, 철마다 한 번 (같은 철엔 한 번만).
- 키는 아이 안에 쌓인다 (b["cm"], b["marks"] [[날, cm]]): 처음 B["kjg.start"]cm, 그 뒤 지난 날 × B["kjg.grow"]cm 안팎.
  집 짐 "키눈금" 은 그은 금 수 (그림: 문설주에 금이 층층이). 집을 헐면 금도 사라진다.
- 금을 그을 때마다 기쁘고 외로움이 B["kjg.ease"] 덜하다. 처음 그은 날과 B["kjg.chr"]번째마다 마을 이야기에 남는다.
- 기록: kjg_n.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

NOTCH = "키눈금"


class KijaegiSystem:
    COMMANDS = {"kjg_mark": ("_cmd_kjg_mark", True)}

    def _kjg_season(self):
        return (self.day_no - 1) // int(B["time.season_days"])

    def _kjg_child(self, p):
        b = getattr(p, "baby", None)
        return b if b and b.get("walked") else None

    def _kjg_home(self, p):
        sp = getattr(p, "spouse", None)
        best = None
        for s in self.structs.values():
            if struct_role(s.kind) == "shelter" and s.owner is not None and s.owner in (p.id, sp):
                d = dist(s.x, s.y, p.x, p.y)
                if best is None or d < best[0]:
                    best = (d, s)
        return best

    def kjg_can(self, p, b):
        return b.get("kjg_season") != self._kjg_season()

    def _cmd_kjg_mark(self, p, msg):
        b = self._kjg_child(p)
        if not b:
            return p.say("키를 잴 아이가 없다. 걸음마를 떼면 기둥에 세워 보자.") or True
        s = self.structs.get(msg.get("id"))
        h = self._kjg_home(p)
        if s is None and h:
            s = h[1]
        if not s or struct_role(s.kind) != "shelter" or s.owner not in (p.id, getattr(p, "spouse", None)) or dist(s.x, s.y, p.x, p.y) > B["kjg.r"]:
            return p.say("우리 집 기둥 곁에서 잰다.") or True
        if not self.kjg_can(p, b):
            return p.say(f"이번 철엔 벌써 쟀다. 다음 철에 얼마나 컸나 보자.") or True
        marks = b.get("marks") if isinstance(b.get("marks"), list) else []
        if marks:
            last_day, last_cm = marks[-1]
            grow = max(1.0, (self.day_no - last_day) * B["kjg.grow"] * self.rng.uniform(0.7, 1.3))
            cm = round(last_cm + grow, 1)
        else:
            cm, grow = float(B["kjg.start"]), 0.0
        marks.append([self.day_no, cm])
        b["marks"], b["cm"], b["kjg_season"] = marks, cm, self._kjg_season()
        s.inv[NOTCH] = int(s.inv.get(NOTCH, 0)) + 1
        self.structs_changed = True
        p.kjg_n = getattr(p, "kjg_n", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["kjg.joy"])
        self.lonely_ease(p, B["kjg.ease"])
        name = b["name"]
        if grow:
            line = f"{name}을(를) 기둥에 등 붙여 세우고 머리 위에 금을 그었다. {cm:g}cm. 지난번 금보다 {round(grow, 1):g}cm 위다! \"나 컸어?\" 발뒤꿈치를 든다."
        else:
            line = f"{name}을(를) 기둥에 등 붙여 세우고 머리 위에 돌날로 첫 금을 그었다. {cm:g}cm. 철마다 재 보자."
        p.say(line, "good")
        n = len(marks)
        if n == 1 or n % int(B["kjg.chr"]) == 0:
            self.chr_add(f"{p.name}네 기둥에 {name}의 키 금이 {n}줄 그어졌다 ({cm:g}cm)")
        return True

    def kjg_view(self, p):
        if p.bot:
            return None
        b = self._kjg_child(p)
        if not b:
            return None
        h = self._kjg_home(p)
        if not h:
            return None
        s = h[1]
        marks = b.get("marks") if isinstance(b.get("marks"), list) else []
        return [s.id, round(s.x, 1), round(s.y, 1), 1 if self.kjg_can(p, b) else 0, 1 if h[0] <= B["kjg.r"] else 0,
                len(marks), b.get("cm"), b["name"]]
