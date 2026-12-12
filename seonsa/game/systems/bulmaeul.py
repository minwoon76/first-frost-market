"""불 켜진 마을 (삼백예순째 장 "불 켜진 마을").

- 새 물건이 아니라 지금껏 쌓은 전기로 이루는 마을의 밤.
- 밤에 전기 길(grid_near) 위에서 켜진 전등이 서로 B["bm.r"]m 안에 B["bm.lamps"]개 넘게 모이면 "불 켜진 마을"이 된다.
  - 그 둘레 B["bm.r"] + B["bm.ward"]m 안에 들어온 호랑이는 눈부신 불빛에 놀라 달아난다 (_tiger_flee, B["bm.flee"]초).
  - 그 안의 사람(주민 포함)은 밤에도 마음이 놓여 기쁨(joy)이 B["bm.joy"] 오른다.
  - 밤마다 한 번, 그 안에 있던 사람은 bm_nights. 처음 켜진 밤은 온 땅에 전설로 전해진다.
- 기록: bm_nights(불 켜진 마을에서 보낸 밤), bm_scares(쫓은 호랑이), bm_first(처음 마을에 불을 켠 사람이면 1).
"""
from ..config import B
from ..terrain import dist

LAMP = "전등"


class BulmaeulSystem:
    def bm_cores(self):
        """불 켜진 마을의 가운데 전등들 (전기 길 위 켜진 전등이 bm.r 안에 bm.lamps개 넘게)"""
        lit = [s for s in self.structs.values() if s.kind == LAMP and s.inv.get("불", 0) > 0 and self.grid_near(s.x, s.y)]
        need = int(B["bm.lamps"])
        return [s for s in lit if sum(1 for o in lit if dist(o.x, o.y, s.x, s.y) <= B["bm.r"]) >= need]

    def bm_lit_at(self, x, y, pad=0.0):
        return any(dist(c.x, c.y, x, y) <= B["bm.r"] + pad for c in self.bm_cores())

    def _step_bulmaeul(self, dt):
        self._bm_acc = getattr(self, "_bm_acc", 0.0) + dt
        if self._bm_acc < 3.0:
            return
        self._bm_acc = 0.0
        if self.dark <= 0.5:
            return
        cores = self.bm_cores()
        if not cores:
            return
        for tg in list(self.tigers.values()):
            if tg.state in ("trapped", "flee"):
                continue
            c = min(cores, key=lambda c: dist(c.x, c.y, tg.x, tg.y))
            if dist(c.x, c.y, tg.x, tg.y) <= B["bm.r"] + B["bm.ward"]:
                self._tiger_flee(tg, c, B["bm.flee"])
                o = self.people.get(c.owner)
                if o is not None:
                    o.bm_scares = getattr(o, "bm_scares", 0) + 1
        for q in self.people.values():
            if not q.active or not q.alive:
                continue
            if not any(dist(c.x, c.y, q.x, q.y) <= B["bm.r"] for c in cores):
                continue
            q.joy = max(getattr(q, "joy", 0.0), B["bm.joy"])
            if getattr(q, "bm_night", None) != self.day_no:
                q.bm_night = self.day_no
                q.bm_nights = getattr(q, "bm_nights", 0) + 1
                if q.bm_nights == 1 and not q.bot:
                    q.say("집집마다 전등이 환하다. 밤인데도 마을이 대낮 같다. 어둠 속 호랑이 눈이 멀찍이서 물러난다.", "good")
        if not getattr(self, "_bm_first", False):
            self._bm_first = True
            o = self.people.get(cores[0].owner)
            if o is not None:
                o.bm_first = 1
            self.broadcast(f"{o.name if o else '누군가'}의 마을에 밤새 전깃불이 켜졌다. 이 땅에서 처음으로 불 켜진 마을이다.", "legend")
