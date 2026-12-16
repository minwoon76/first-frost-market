"""돌팔매 (백다섯째 장 "돌팔매").

- 가죽 한 조각에 끈 두 가닥을 단 **돌팔매**(끈 2, 가죽 1)로 돌을 던진다(sling). 돌 하나가 든다. 화살보다 싸고 흔한 돌을 쓴다.
- B["sling.range"]m 안 가장 가까운 것을 노린다 (누른 짐승이 있으면 그것). 맞힐 확률 B["sling.acc"] - 거리/B["sling.falloff"].
  토끼·꿩 같은 작은 짐승은 한 번에 잡고(데미지 B["sling.dmg"]), 큰 짐승은 놀라 달아난다. 반달곰은 건드리지 않는다.
- 밭의 참새 떼(86장)·메뚜기 떼(99장)에 던지면 쫓는다 (참새: 흩어짐, 메뚜기 떼: B["sling.locust"] 준다).
  늑대 떼(88장)가 오는 중이면 한 번 맞혀 물러서게 한다 (wolf "res"=1).
- 던진 돌은 B["sling.recover"] 확률로 곁에 떨어져 다시 줍는다.
- 기록: sling_throws, sling_hits, sling_kills, sling_scares.
"""
import math

from ..config import B
from ..terrain import dist
from ..entities import Animal, Grave


class SlingSystem:
    COMMANDS = {
        "sling": ("_cmd_sling", True),
    }

    def _cmd_sling(self, p, msg):
        if not p.has("돌팔매"):
            return p.say("돌팔매가 없다.")
        if not p.has("돌"):
            return p.say("던질 돌이 없다. 강가나 바위에서 줍자.")
        if p.action:
            return False
        rng = B["sling.range"]
        best, bd = None, rng
        aid = msg.get("id")
        aimed = self.animals.get(aid) if aid is not None else None
        if aimed is not None and aimed.kind != "bear" and dist(aimed.x, aimed.y, p.x, p.y) < rng:
            best, bd = aimed, dist(aimed.x, aimed.y, p.x, p.y)
        else:
            for a in self.animals.values():
                if a.kind == "bear" or a.hp <= 0:
                    continue
                d = dist(a.x, a.y, p.x, p.y)
                if d < bd:
                    best, bd = a, d
        pest = None
        for fid, v in getattr(self, "sparrows", {}).items():
            d = dist(v[0], v[1], p.x, p.y)
            if not v[2] and d < bd:
                pest, best, bd = ("sp", fid), None, d
        for lid, l in getattr(self, "locusts", {}).items():
            d = dist(l["x"], l["y"], p.x, p.y)
            if d < bd:
                pest, best, bd = ("lc", lid), None, d
        p.take("돌")
        p.action = {"kind": "swing", "end": self.t + 0.8, "dur": 0.8, "x": p.x, "y": p.y}
        p.sling_throws = getattr(p, "sling_throws", 0) + 1
        if best is None and pest is None:
            return p.say("휙- 돌을 돌려 던졌지만 노릴 것이 없다.")
        tx, ty = (best.x, best.y) if best is not None else ((self.sparrows[pest[1]][0], self.sparrows[pest[1]][1]) if pest[0] == "sp" else (self.locusts[pest[1]]["x"], self.locusts[pest[1]]["y"]))
        p.facing = math.atan2(ty - p.y, tx - p.x)
        self.broadcast("", "fx", p.x, p.y, 60, fx="stone", x=p.x, y=p.y, x3=tx, y3=ty)
        if self.rng.random() < B["sling.recover"]:
            g = Grave.bundle(self.nid(), tx + self.rng.uniform(-1.5, 1.5), ty + self.rng.uniform(-1.5, 1.5), {"돌": 1})
            self.graves[g.id] = g
            self.graves_changed = True
        if pest is not None:
            p.sling_scares = getattr(p, "sling_scares", 0) + 1
            if pest[0] == "sp":
                self.sparrows[pest[1]][2] = 1
                return p.say("휙! 돌이 날아가자 참새 떼가 후드득 흩어졌다.", "good")
            l = self.locusts[pest[1]]
            l["n"] -= B["sling.locust"]
            return p.say("휙! 돌에 맞은 메뚜기 떼가 흩어졌다가 다시 뭉친다.", "good")
        chance = B["sling.acc"] - bd / B["sling.falloff"] + self.bi_aim(p)   # 비석치기 눈대중 (biseok.py)
        if self.rng.random() > chance:
            if isinstance(best, Animal):
                best.flee_until = self.t + 3
                best.flee_dir = math.atan2(best.y - p.y, best.x - p.x)
            return p.say("빗나갔다! 돌이 풀숲에 떨어졌다.", "warn")
        p.sling_hits = getattr(p, "sling_hits", 0) + 1
        if best.kind in ("rabbit", "pheasant"):
            p.sling_kills = getattr(p, "sling_kills", 0) + 1
            self._hit_animal(p, best, B["sling.dmg"])
            return True
        best.flee_until = self.t + 6
        best.flee_dir = math.atan2(best.y - p.y, best.x - p.x)
        p.say("퍽! 돌에 맞은 짐승이 놀라 달아난다. 큰 짐승은 돌팔매로는 못 잡는다.", "info")
        return True
