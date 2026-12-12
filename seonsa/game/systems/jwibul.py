"""쥐불놀이 (여든넷째 장 "쥐불놀이").

- 겨울·이른 봄 밤(어둠 > B["jwibul.dark"]), 불 붙은 횃불을 들고 **빈 밭·논**(심은 것 없는) 곁에서 쥐불을 놓는다(jwibul{id}).
  마른 밭둑 풀을 태우면 땅심이 B["jwibul.soil"] 오르고, 해충 알과 쥐구멍이 탄다:
  그 뒤 B["jwibul.days"]일 동안 내 창고에 쥐가 꾀는 확률이 B["jwibul.mice"]배가 된다 (grainjar).
- 밭 하나는 한 해(24일)에 한 번만. 횃불이 B["jwibul.torch"]초 닳는다.
- 밭 곁 B["jwibul.tree_gap"]m 안에 나무가 있으면 B["jwibul.spark"] 확률로 불똥이 튀어 산불이 난다 (wildfire).
- 곁의 주민은 구경하며 고마워한다. 한 밤에 태운 밭 수가 jwibul_best.
- 기록: jwibul_fields, jwibul_best, jwibul_day, jwibul_sparks.
"""
from ..config import B
from ..terrain import dist

FIELDS = ("밭", "논")
CROPS = ("씨앗", "콩", "볍씨")
YEAR = 24


class JwibulSystem:
    COMMANDS = {
        "jwibul": ("_cmd_jwibul", True),
    }

    def jwibul_year(self):
        return (self.day_no - 1) // YEAR

    def jwibul_mice(self, owner):
        """grainjar: 쥐불을 놓은 지 얼마 안 된 사람의 창고엔 쥐가 덜 꾄다"""
        if owner is None:
            return 1.0
        d = getattr(owner, "jwibul_day", None)
        return B["jwibul.mice"] if d is not None and 0 <= self.day_no - d < B["jwibul.days"] else 1.0

    def _cmd_jwibul(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 4.0)
        if not s or s.kind not in FIELDS:
            return p.say("밭이나 논 곁에서 쥐불을 놓는다.")
        if not self.may_use(p, s):
            return p.say("남의 밭이다. 주인 허락 없이 불을 놓을 순 없다.")
        if self.season not in ("겨울", "봄"):
            return p.say("쥐불은 겨울 끝, 봄 갈이 전에 놓는다.")
        if self.dark < B["jwibul.dark"]:
            return p.say("쥐불은 해가 진 뒤에 놓아야 불길이 잘 보인다.")
        if p.torch <= 0 or self.flash_lit(p):
            return p.say("불 붙은 횃불이 있어야 한다. 모닥불에서 횃불에 불을 옮기자.")
        if any(s.inv.get(k) for k in CROPS):
            return p.say("심어 둔 것이 있다. 빈 밭에만 쥐불을 놓는다.")
        if s.inv.get("쥐불") == self.jwibul_year() + 1:
            return p.say("이 밭은 올해 벌써 태웠다.")
        s.inv["쥐불"] = self.jwibul_year() + 1
        s.inv["땅심"] = round(min(100.0, s.inv.get("땅심", 100.0) + B["jwibul.soil"]), 1)
        self.structs_changed = True
        p.torch = max(1.0, p.torch - B["jwibul.torch"])
        p.jwibul_fields = getattr(p, "jwibul_fields", 0) + 1
        if getattr(p, "jwibul_day", None) != self.day_no:
            p.jwibul_day, p.jwibul_tonight = self.day_no, 0
        p.jwibul_tonight = getattr(p, "jwibul_tonight", 0) + 1
        p.jwibul_best = max(getattr(p, "jwibul_best", 0), p.jwibul_tonight)
        crowd = 0
        for o in self.people.values():
            if o.bot and o is not p and o.active and dist(o.x, o.y, s.x, s.y) < 12:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                crowd += 1
        p.say(f"횃불을 휘둘러 밭둑 마른풀에 불을 놓았다. 불길이 둑을 따라 빙 돈다. 땅심 {int(s.inv['땅심'])}."
              + (f" 이웃 {crowd}명이 쥐불 구경을 한다." if crowd else "") + " 올해는 쥐가 덜 꾀겠다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 밭둑에 쥐불을 놓는다. 불길이 빙 돈다.", s.x, s.y)
        trees = [r for r in self.res.values() if r.kind == "tree" and r.amt > 0 and dist(r.x, r.y, s.x, s.y) < B["jwibul.tree_gap"]]
        if trees and self.rng.random() < B["jwibul.spark"]:
            r = min(trees, key=lambda r: dist(r.x, r.y, s.x, s.y))
            if self.wildfire_ignite(r, p):
                p.jwibul_sparks = getattr(p, "jwibul_sparks", 0) + 1
                p.out.append({"k": "warn", "m": "불똥이 밭가 나무로 튀었다! 산불이 번지기 전에 물을 끼얹자."})
        return True
