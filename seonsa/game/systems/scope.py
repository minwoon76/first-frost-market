"""망원경 (백스물아홉째 장 "망원경").

- 유리 2(볼록 알 둘)와 한지 1(말아 붙인 통), 끈 1로 **망원경**을 만든다.
- 망원경으로 멀리 보기(scope_look): B["scope.secs"]초 동안 B["scope.sight"]m 밖까지 짐승이 보인다 (view.py: 화면 밖 짐승 표시).
  망루 위에서 보면 B["scope.tower"]배 멀리 본다. 걸음을 옮기면 눈을 뗀다.
- 볼 때 호랑이·곰·멧돼지와 사냥감이 어느 쪽 몇 m인지 알려 주고, 보이는 곳의 온천은 찾은 것으로 친다.
- 기록: scope_looks, scope_tigers (먼저 본 호랑이 수).
"""
from ..config import B
from ..terrain import dist
from .tower import direction

SCOPE = "망원경"
NAMES = {"deer": "사슴", "rabbit": "토끼", "boar": "멧돼지", "bear": "곰"}


class ScopeSystem:
    COMMANDS = {
        "scope_look": ("_cmd_scope_look", True),
    }

    def scoping(self, p):
        at = getattr(p, "scope_at", None)
        return bool(at and self.t < getattr(p, "scope_until", 0) and dist(at[0], at[1], p.x, p.y) < 1.5)

    def scope_sight(self, p):
        return B["scope.sight"] * (B["scope.tower"] if self.on_tower(p) else 1.0)

    def _cmd_scope_look(self, p, msg):
        if not p.has(SCOPE):
            return p.say("망원경이 있어야 한다.")
        if self.scoping(p):
            p.scope_until = 0
            return p.say("망원경에서 눈을 뗐다.")
        p.scope_at = (p.x, p.y)
        p.scope_until = self.t + B["scope.secs"]
        p.scope_looks = getattr(p, "scope_looks", 0) + 1
        far = self.scope_sight(p)
        seen = {}
        for a in self.animals.values():
            k = NAMES.get(a.kind)
            d = dist(a.x, a.y, p.x, p.y)
            if not k or d >= far:
                continue
            e = seen.setdefault(k, [1e9, "", 0])
            e[2] += 1
            if d < e[0]:
                e[0], e[1] = d, direction(a.x - p.x, a.y - p.y)
        tig = sorted((dist(tg.x, tg.y, p.x, p.y), tg) for tg in self.tigers.values() if tg.state != "waking" and dist(tg.x, tg.y, p.x, p.y) < far)
        bits = [f"{k} {n}마리({dr}쪽 {int(d)}m)" for k, (d, dr, n) in seen.items()]
        if tig:
            d, tg = tig[0]
            p.scope_tigers = getattr(p, "scope_tigers", 0) + 1
            bits.insert(0, f"호랑이! {direction(tg.x - p.x, tg.y - p.y)}쪽 {int(d)}m")
        found = list(getattr(p, "onsen_found", None) or [])
        for i, sp in enumerate(self.onsen):
            if dist(sp[0], sp[1], p.x, p.y) < far and i not in found:
                found.append(i)
                p.onsen_found = found
                bits.append(f"김 나는 온천({direction(sp[0] - p.x, sp[1] - p.y)}쪽 {int(dist(sp[0], sp[1], p.x, p.y))}m)")
        p.say("망원경 너머로 " + (", ".join(bits) if bits else "멀리까지 조용하다. 짐승 그림자 하나 없다") + ".", "danger" if tig else "info")
