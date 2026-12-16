"""망루 (쉰째 장 "망루").

- **망루**(Struct, place "tower"): 높은 나무 기둥 위 망보는 자리.
- 곁에서 올라가면(tower_climb, 다시 누르거나 B["tower.reach"] m 밖으로 걸으면 내려온다) 멀리 본다:
  - 화면에 짐승이 B["tower.sight"] m 까지 보인다 (view.py, p.on_tower).
  - 오를 때 사냥감·멧돼지가 어느 쪽에 몇 마리 있는지 알려 준다 (기록 tower_looks).
- 망루는 사람이 없어도 마을을 지킨다: 호랑이가 B["tower.range"] m 안으로 다가오면 망루 둘레 B["tower.hear"] m 사람들에게
  한 번 알린다 (호랑이 하나에 B["tower.gap"] 초마다 한 번, 기록 tower_warns 는 망루 주인에게). 주민은 불가로 피한다.
"""
import math

from ..config import B
from ..terrain import dist

TOWER = "망루"
DIRS = ("동", "남동", "남", "남서", "서", "북서", "북", "북동")


def direction(dx, dy):
    a = math.atan2(dy, dx)
    return DIRS[int(round(a / (math.pi / 4))) % 8]


class TowerSystem:
    COMMANDS = {
        "tower_climb": ("_cmd_tower_climb", True),
    }

    def init_tower(self):
        self._tower_acc = 0.0
        self._tower_warned = {}   # (망루 id, 호랑이 id) -> 알린 때

    def on_tower(self, p):
        sid = getattr(p, "on_tower", None)
        s = self.structs.get(sid) if sid is not None else None
        return s if s and s.kind == TOWER and dist(s.x, s.y, p.x, p.y) <= B["tower.reach"] else None

    def _cmd_tower_climb(self, p, msg):
        if self.on_tower(p):
            p.on_tower = None
            return p.say("망루에서 내려왔다.")
        s = self._struct_near(p, msg.get("id"), B["tower.reach"])
        if not s or s.kind != TOWER:
            return p.say("망루 곁에서 오를 수 있다.")
        p.on_tower = s.id
        p.x, p.y = s.x, s.y + 0.3   # 사다리를 타고 발판 위로
        p.tower_looks = getattr(p, "tower_looks", 0) + 1
        seen = {}   # 짐승 이름 -> [가장 가까운 거리, 쪽, 마릿수]
        for a in self.animals.values():
            d = dist(a.x, a.y, s.x, s.y)
            k = {"deer": "사슴", "rabbit": "토끼", "boar": "멧돼지"}.get(a.kind)
            if not k or d >= B["tower.sight"]:
                continue
            e = seen.setdefault(k, [1e9, "", 0])
            e[2] += 1
            if d < e[0]:
                e[0], e[1] = d, direction(a.x - s.x, a.y - s.y)
        tig = [tg for tg in self.tigers.values() if tg.state not in ("waking",) and dist(tg.x, tg.y, s.x, s.y) < B["tower.sight"]]
        bits = [f"{k} {n}마리({dr}쪽 {int(d)}m)" for k, (d, dr, n) in seen.items()]
        if tig:
            bits.append(f"호랑이({direction(tig[0].x - s.x, tig[0].y - s.y)}쪽)!")
        p.say("망루에 올랐다. 바람이 시원하다. " + (" · ".join(bits) if bits else "둘러봐도 짐승이 보이지 않는다.") + " (다시 누르면 내려온다)", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 망루에 올라 멀리 살핀다.", p.x, p.y)
        return True

    def _step_tower(self, dt):
        self._tower_acc += dt
        if self._tower_acc < 2.0:
            return
        self._tower_acc = 0.0
        for p in self.people.values():
            if getattr(p, "on_tower", None) is not None and not self.on_tower(p):
                p.on_tower = None
        towers = [s for s in self.structs.values() if s.kind == TOWER]
        if not towers or not self.tigers:
            return
        for s in towers:
            for tg in self.tigers.values():
                if tg.state in ("waking", "flee", "trapped", "fed") or dist(tg.x, tg.y, s.x, s.y) > B["tower.range"]:
                    continue
                key = (s.id, tg.id)
                if self.t - self._tower_warned.get(key, -1e9) < B["tower.gap"]:
                    continue
                self._tower_warned[key] = self.t
                dr = direction(tg.x - s.x, tg.y - s.y)
                heard = 0
                for o in self.people.values():
                    if not o.alive or not o.present or dist(o.x, o.y, s.x, s.y) > B["tower.hear"]:
                        continue
                    heard += 1
                    if o.bot:
                        o.bot.on_tiger(tg)
                    elif self.t - getattr(o, "_tower_heard", -1e9) >= B["tower.hear_gap"]:   # 재미 시험: 망루·호랑이마다 따로 알려 한 사람에게 하룻밤 130번 넘게 → 사람마다 간격
                        o._tower_heard = self.t
                        o.out.append({"k": "warn", "m": f"망루에서 딱딱이 소리! 호랑이가 {dr}쪽에서 다가온다. 불가로 모이자!", "snd": "bell", "x": tg.x, "y": tg.y})
                owner = self.people.get(s.owner)
                if owner and heard:
                    owner.tower_warns = getattr(owner, "tower_warns", 0) + 1
