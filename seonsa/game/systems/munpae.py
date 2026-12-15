"""문패 (칠백예순일곱째 장 "문패").

- 문패(레시피: 장작 1 + 숯 1, 돌날): 판판하게 깎은 나무판에 숯으로 제 이름을 꾹꾹 눌러 쓴다.
- 문패 달기 (mnp_hang): 내 집(shelter) 곁(B["mnp.reach"]m)에서 → 집 inv "문패" = 내 이름. 집 하나에 하나.
- 문패 단 집 곁(B["mnp.read"]m)을 지나가는 사람(주민 포함)은 아직 모르던 집주인 이름을 알게 된다 (known 에 더함).
  사람이면 "OO네 집이구나" 알림. 집주인은 이름 알린 사람 수를 센다 (mnp_known).
  이웃들이 이름을 먼저 알고 다가오니, 낯선 사람 신세를 빨리 벗는다.
- 기록: mnp_hung, mnp_known(내 문패로 이름을 알게 된 사람 수), mnp_read(남의 문패를 읽은 번).
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

PLATE = "문패"


class MunpaeSystem:
    COMMANDS = {"mnp_hang": ("_cmd_mnp_hang", True)}

    def _mnp_home_near(self, p, r):
        best = None
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                d = dist(s.x, s.y, p.x, p.y)
                if d <= r and (best is None or d < best[0]):
                    best = (d, s)
        return best[1] if best else None

    def mnp_can_hang(self, p):
        if not p.has(PLATE):
            return False
        s = self._mnp_home_near(p, B["mnp.reach"])
        return s is not None and not s.inv.get(PLATE)

    def _cmd_mnp_hang(self, p, msg):
        if not p.has(PLATE):
            return p.say("문패가 없다. 나무판에 숯으로 이름을 써서 만들자.") or True
        s = self._mnp_home_near(p, B["mnp.reach"])
        if s is None:
            return p.say("내 집 문간으로 가서 달자.") or True
        if s.inv.get(PLATE):
            return p.say("이 집엔 벌써 문패가 달려 있다.") or True
        p.take(PLATE)
        s.inv[PLATE] = p.name
        self.structs_changed = True
        p.mnp_hung = getattr(p, "mnp_hung", 0) + 1
        p.say(f"문간 기둥에 '{p.name}' 문패를 못 박듯 꾹 걸었다. 이제 지나가는 사람마다 여기가 누구네 집인지 안다.", "good")
        self.chr_add(f"{p.name}이(가) 집에 문패를 달았다")
        return True

    def _step_munpae(self, dt):
        self._mnp_acc = getattr(self, "_mnp_acc", 0.0) + dt
        if self._mnp_acc < 3.0:
            return
        self._mnp_acc = 0.0
        homes = [s for s in self.structs.values() if s.inv.get(PLATE) and s.owner is not None]
        if not homes:
            return
        lit = self.dark < 0.6
        for o in self.people.values():
            if not o.alive or not getattr(o, "active", True):
                continue
            for s in homes:
                if s.owner == o.id or s.owner in o.known:
                    continue
                if dist(s.x, s.y, o.x, o.y) > B["mnp.read"] or (not lit and not self.lit_by(s.x, s.y)):
                    continue
                owner = self.people.get(s.owner)
                if owner is None or not owner.alive:
                    continue
                o.known.add(owner.id)
                owner.mnp_known = getattr(owner, "mnp_known", 0) + 1
                if not o.bot:
                    o.mnp_read = getattr(o, "mnp_read", 0) + 1
                    o.say(f"문간에 '{owner.name}' 문패가 걸려 있다. {owner.name}네 집이구나.", "info")

    def mnp_view(self, p):
        """[내 집에 문패 달았나 1/0, 지금 달 수 있나 1/0, 가까운 내 집 x, y, 이름 알린 사람 수] 또는 None."""
        if p.bot:
            return None
        mine = [s for s in self.structs.values() if s.owner == p.id and struct_role(s.kind) == "shelter"]
        if not mine:
            return None
        hung = any(s.inv.get(PLATE) for s in mine)
        h = min(mine, key=lambda s: dist(s.x, s.y, p.x, p.y))
        return [1 if hung else 0, 1 if self.mnp_can_hang(p) else 0, round(h.x, 1), round(h.y, 1), getattr(p, "mnp_known", 0)]
