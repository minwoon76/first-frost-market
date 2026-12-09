"""가마솥 (일흔째 장 "가마솥").

- 청동을 부어 만든 커다란 **가마솥**(Struct "가마솥", place "sot")을 모닥불 곁(B["sot.fire"] m 안)에 건다.
- 가마솥 곁(B["sot.range"] m)에서 불에 익히는 먹을 것은 B["sot.speed"] 배 시간에 된다 (crafting 이 sot_speed 를 부른다).
- 국·죽은 한 솥에 B["sot.extra"] 그릇 더 끓는다 (sot_bonus). 나눠 먹으라고 만든 솥이다.
- 기록: sot_cooks(가마솥으로 익힌 수), sot_extra(더 끓인 그릇 수).
"""
from ..config import B, ITEMS, RECIPES
from ..terrain import dist

POT = "가마솥"


def soupy(name):
    return name.endswith("국") or name.endswith("죽")


class SotSystem:
    def sot_check_place(self, p):
        if not any(dist(f.x, f.y, p.x, p.y) <= B["sot.fire"] for f in self.fires.values()):
            return f"가마솥은 모닥불 곁({int(B['sot.fire'])}m 안)에 걸어야 끓는다."
        return None

    def sot_near(self, p):
        return next((s for s in self.structs.values() if s.kind == POT and dist(s.x, s.y, p.x, p.y) <= B["sot.range"]), None)

    def _sot_food(self, name):
        rec = RECIPES.get(name) or {}
        return bool(rec.get("fire")) and bool((ITEMS.get(name) or {}).get("food")) and not rec.get("place")

    def sot_speed(self, p, name):
        return B["sot.speed"] if self._sot_food(name) and self.sot_near(p) else 1.0

    def sot_share(self, p, o, item):
        """social._give 가 부른다: 가마솥에 끓인 국·죽을 이웃에게 건넸다."""
        if soupy(item) and getattr(p, "sot_extra", 0) and o is not p:
            p.sot_shared = getattr(p, "sot_shared", 0) + 1

    def sot_bonus(self, p, name):
        if not self._sot_food(name) or not self.sot_near(p):
            return 0
        p.sot_cooks = getattr(p, "sot_cooks", 0) + 1
        if not soupy(name):
            return 0
        got = max(0, p.add(name, int(B["sot.extra"])))
        if got:
            p.sot_extra = getattr(p, "sot_extra", 0) + got
            p.out.append({"k": "got", "m": f"+{name} {got} (가마솥)", "item": name})
            if not p.bot:
                p.say(f"가마솥 가득 {name}이(가) 설설 끓는다. {1 + got}그릇이나 나왔다. 이웃과 나눠 먹자.", "good")
        return got
