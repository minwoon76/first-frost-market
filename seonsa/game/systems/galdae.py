"""갈대 (이백스물여덟째 장 "갈대").

- 가을 강가 풀숲(yeon_bank: 강물 B["yeon.near"]m 안)에서 풀을 베다 보면 B["gal.find"] 확률로 **갈대** B["gal.n"]대를 벤다.
- 갈대발(레시피, place "reedblind", 갈대 6 + 끈 2): 갈대를 엮어 기둥 둘에 건 발. 곁 B["gal.r"]m 안은 그늘이라
  여름 땡볕 더위가 B["gal.shade_k"]배로만 쌓인다 (heat.py). 바람은 통한다.
- 갈대 빗자루(레시피, 갈대 3 + 끈 1): 마당을 쓸면(명령 gal_sweep, 집·창고 곁) 그날 B["gal.sweep_joy"] 기쁨, 마을 곁 사람도 깨끗해진 마당에 웃는다. 하루 한 번.
- 기록: gal_found, gal_built, gal_shaded(그늘에서 보낸 초), gal_sweeps.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

REED = "갈대"
BLIND = "갈대발"
BROOM = "갈대 빗자루"


class GaldaeSystem:
    COMMANDS = {"gal_sweep": ("_cmd_gal_sweep", True)}

    def gal_find(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season != "가을" or self.rng.random() >= B["gal.find"]:
            return False
        if not self.yeon_bank(r.x, r.y):
            return False
        n = p.add(REED, int(B["gal.n"]))
        if n <= 0:
            return False
        p.gal_found = getattr(p, "gal_found", 0) + 1
        p.out.append({"k": "got", "m": f"+갈대 {n}", "item": REED})
        if p.gal_found <= 2:
            p.say("강가에 하얀 갈대꽃이 물결친다. 질긴 갈대를 몇 대 벴다. 엮으면 그늘 드리우는 발, 묶으면 빗자루.", "good")
        return True

    def gal_built(self, p, name):
        if name == BLIND:
            p.gal_built = getattr(p, "gal_built", 0) + 1
            if p.gal_built <= 1:
                p.say("갈대를 촘촘히 엮어 기둥에 걸었다. 발 그늘 밑은 바람이 솔솔 통하고 볕이 가려진다. 여름 땡볕에 쉬어 가자.", "good")

    def gal_shade(self, p):
        """heat 가 부른다: 곁에 갈대발이 있으면 그늘."""
        r = B["gal.r"]
        for s in self.structs.values():
            if s.kind == BLIND and abs(s.x - p.x) <= r and abs(s.y - p.y) <= r and dist(s.x, s.y, p.x, p.y) <= r:
                p.gal_shaded = getattr(p, "gal_shaded", 0.0) + 1.0
                return B["gal.shade_k"]
        return 1.0

    def _cmd_gal_sweep(self, p, msg):
        if not p.has(BROOM):
            return p.say("빗자루가 있어야 한다. 갈대 셋을 끈으로 묶자.")
        if getattr(p, "gal_sweep_day", None) == self.day_no:
            return p.say("오늘 마당은 이미 쓸었다.")
        home = next((s for s in self.structs.values() if self.may_use(p, s) and struct_role(s.kind) in ("shelter", "store") and dist(s.x, s.y, p.x, p.y) <= B["gal.sweep_r"]), None)
        if not home:
            return p.say("쓸 마당이 없다. 내 집이나 창고 곁에서 쓸자.")
        p.gal_sweep_day = self.day_no
        p.gal_sweeps = getattr(p, "gal_sweeps", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["gal.sweep_joy"])
        seen = 0
        for o in self.people.values():
            if o is p or not o.active or dist(o.x, o.y, p.x, p.y) > B["gal.sweep_r"] * 2:
                continue
            o.joy = max(getattr(o, "joy", 0.0), B["gal.sweep_joy"] * 0.5)
            seen += 1
        p.say("갈대 빗자루로 마당을 싹싹 쓸었다. 흙바닥에 빗살 무늬가 곱게 남았다. 마음까지 개운하다." + (" 지나던 이웃도 웃는다." if seen else ""), "good")
