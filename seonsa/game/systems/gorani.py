"""고라니 (이백일흔째 장 "고라니").

- 겨울이 아닌 밤(어둠 B["gor.dark"] 넘어), 하룻밤에 한 번 고라니가 밭으로 내려온다.
  싹이 자란(자람 B["gor.min"] 넘어) 밭마다 B["gor.raid"] 확률로 잎을 뜯어 먹어 자람이 B["gor.bite"]만큼 줄어든다 (토끼는 포기를 갉고, 고라니는 잎을 뜯는다).
  마을 울타리 안 밭, 곁(farm.guard_range)에 사람이 있는 밭은 오지 않는다.
- 뜯어 먹을 때 "끼에에엑-" 비명 같은 울음이 B["gor.hear"]m 안 사람에게 들린다 (gor_heard).
- 조가비 딸랑이 줄(레시피, place "rattle", 끈 2 + 조가비 6): 밭 곁 B["gor.range"]m 안에 치면 고라니가 줄을 건드려 딸랑딸랑, 놀라 달아난다 (gor_saved).
- 기록: gor_lost, gor_saved, gor_heard, gor_built.
"""
from ..config import B
from ..terrain import DAY_LEN, dist
from .farming import planted

RATTLE = "딸랑이 줄"


class GoraniSystem:
    def gor_built(self, p, name):
        if name == RATTLE:
            p.gor_built = getattr(p, "gor_built", 0) + 1

    def rattle_near(self, x, y):
        for s in self.structs.values():
            if s.kind == RATTLE and dist(s.x, s.y, x, y) < B["gor.range"]:
                return s
        return None

    def _gor_hear(self, x, y, msg, snd):
        for p in self.people.values():
            if p.active and not p.bot and dist(p.x, p.y, x, y) <= B["gor.hear"]:
                p.out.append({"k": "sound", "m": msg, "snd": snd, "x": x, "y": y})
                if snd == "gorani":
                    p.gor_heard = getattr(p, "gor_heard", 0) + 1

    def _step_gorani(self, dt):
        if self.season == "겨울" or self.tod < DAY_LEN or self.dark < B["gor.dark"]:
            return
        if getattr(self, "_gor_night", None) == self.day_no:
            return
        self._gor_night = self.day_no
        for s in list(self.structs.values()):
            if s.kind != "밭":
                continue
            crop, n = planted(s)
            if not crop or s.inv.get("자람", 0) < B["gor.min"] or s.inv.get("자람", 0) >= 100 or s.inv.get("온실"):
                continue
            if self.in_fence(s.x, s.y) or self.tjj_hedge(s) or any(p.active and dist(p.x, p.y, s.x, s.y) < B["farm.guard_range"] for p in self.people.values()):
                continue
            if self.rng.random() >= B["gor.raid"]:
                continue
            o = self.people.get(s.owner)
            if self.ef_guard(s, "고라니"):   # 전기 울타리 (jeongi.py)
                continue
            r = self.rattle_near(s.x, s.y)
            if r:
                r.inv["울림"] = r.inv.get("울림", 0) + 1
                self.structs_changed = True
                if o:
                    o.gor_saved = getattr(o, "gor_saved", 0) + 1
                self._gor_hear(r.x, r.y, "딸랑딸랑-! 밭가 조가비 줄이 울린다. 어둠 속으로 무언가 껑충껑충 달아난다.", "rattle")
                continue
            g = s.inv.get("자람", 0)
            s.inv["자람"] = round(max(0.0, g - B["gor.bite"]), 1)
            self.structs_changed = True
            self._gor_hear(s.x, s.y, "끼에에엑-! 어둠 속 밭 쪽에서 비명 같은 울음이 찢어진다... 고라니다.", "gorani")
            if o:
                o.gor_lost = getattr(o, "gor_lost", 0) + 1
                if o.active and not o.bot:
                    o.out.append({"k": "warn", "m": f"고라니가 밭의 {crop} 잎을 뜯어 먹었다 (자람 {round(g)}→{round(s.inv['자람'])}). 끈에 조가비를 꿰어 밭가에 딸랑이 줄을 치자."})
