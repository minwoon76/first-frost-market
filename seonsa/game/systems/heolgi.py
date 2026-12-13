"""헐기 (바탕 기능: 잘못 지은 것을 헐어 재료 반을 거둬 옮겨 짓는다).

- 잘못 지은 것, 이제 안 쓰는 것을 헐 수 있다 (hrm_tear{id}). 내 것(짝의 것 포함)만, 곁(B["hrm.r"]m)에서.
  만들기 창(재료 카드 밑) "곁에 있는 내 것 헐기"에서 두 번 눌러 헌다 (실수로 헐지 않게).
- 지을 때 든 재료(recipes need)의 B["hrm.refund"] 만큼(내림)을 거둬들인다. 가방에 안 들어가는 건 그 자리에 짐으로 남긴다.
- 창고·금고처럼 물건을 넣어 두는 곳은 비워야 헐린다. 밭에 심은 것, 닭장 닭 같은 속은 함께 사라진다.
- 헐면 고단하다 (fatigue +B["hrm.fat"]).
- 기록: hrm_n, hrm_kinds.
"""
from ..config import B, RECIPES, ITEMS
from ..entities import Grave
from ..terrain import dist
from .village import struct_role

HOLDS = ("store", "vault")


class HeolgiSystem:
    COMMANDS = {"hrm_tear": ("_cmd_hrm_tear", True)}

    def hrm_mine(self, p, s):
        return s.owner is not None and (s.owner == p.id or (getattr(p, "spouse", None) == s.owner and self.spouse_of(p)))

    def hrm_refund(self, kind):
        need = (RECIPES.get(kind) or {}).get("need") or {}
        return {k: int(n * B["hrm.refund"]) for k, n in need.items() if int(n * B["hrm.refund"]) > 0}

    def hrm_full(self, s):
        """물건을 넣어 두는 곳에 아직 물건이 있나."""
        if struct_role(s.kind) not in HOLDS:
            return False
        return any(k in ITEMS and isinstance(v, (int, float)) and v > 0 for k, v in (s.inv or {}).items())

    def _cmd_hrm_tear(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or dist(s.x, s.y, p.x, p.y) > B["hrm.r"]:
            return p.say("헐 것 곁에 서야 한다.") or True
        if not RECIPES.get(s.kind, {}).get("place") or not self.hrm_mine(p, s):
            return p.say("내가 지은 것만 헐 수 있다.") or True
        if self.hrm_full(s):
            return p.say(f"{s.kind} 안에 아직 물건이 있다. 먼저 비우자.") or True
        back = self.hrm_refund(s.kind)
        kind, x, y = s.kind, s.x, s.y
        self._remove_struct(s)
        left = {}
        for k, n in back.items():
            got = max(0, p.add(k, n))
            if n - got > 0:
                left[k] = n - got
        if left:
            g = Grave.bundle(self.nid(), x, y, left)
            self.graves[g.id] = g
            self.graves_changed = True
        p.fatigue = min(100.0, getattr(p, "fatigue", 0.0) + B["hrm.fat"])
        p.hrm_n = getattr(p, "hrm_n", 0) + 1
        got_s = ", ".join(f"{k} {n}" for k, n in back.items())
        p.say(f"{kind}을(를) 헐었다." + (f" 쓸 만한 것을 추렸다: {got_s}." if got_s else " 건질 게 없었다.")
              + (" 가방에 다 안 들어가 나머지는 그 자리에 쌓아 두었다." if left else ""), "info")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {kind}을(를) 헐었다.", x, y)
        return True

    def hrm_view(self, p):
        if p.bot:
            return None
        out = []
        for s in self.structs.values():
            if dist(s.x, s.y, p.x, p.y) <= B["hrm.r"] and RECIPES.get(s.kind, {}).get("place") and self.hrm_mine(p, s):
                back = self.hrm_refund(s.kind)
                out.append([s.id, s.kind, [[k, n] for k, n in back.items()], 1 if self.hrm_full(s) else 0])
        out.sort(key=lambda e: e[0])
        return out[:6] or None
