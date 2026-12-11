"""집어등 (삼백쉰일곱째 장 "집어등").

- 발명(invent): 집어등(유리 1 + 구리 1 + 쇠 1 + 끈 1, 돌도끼): 유리 알 속 구리 실이 하얗게 빛나는 등. 장대 끝에 매달아 물 위로 내민다.
  밤바다 오징어잡이 배의 그 불빛.
- 밤(어두울 때)에 집어등을 들고 낚시하면, 불빛에 물고기가 몰려 입질이 B["jip.bite"]배 (fishing._finish_fish → jip_bite).
  배 위에서라면 B["jip.boat"]배 더. 언 강 얼음 구멍에서도 된다.
- 가방 전지 하나가 B["jip.secs"]초 (p.jip_left). 밤에 낚싯줄을 드리운 동안만 닳고, 다 닳으면 가방 전지를 저절로 갈아 끼운다.
- 켜진 집어등은 둘레를 밝혀 밤 물가 어둠을 덜어 준다 (그림 gear "jipeo").
- 기록: jip_made, jip_casts(집어등 켜고 드리운 수), jip_fish(그때 낚은 수), jip_cells.
"""
from ..config import B
from ..terrain import WATER

LAMP, CELL = "집어등", "전지"


class JibeoSystem:
    def jip_made(self, p, name):
        if name != LAMP:
            return
        p.jip_made = getattr(p, "jip_made", 0) + 1
        if p.jip_made <= 1 and not p.bot:
            p.say("유리 알 속 구리 실에 전기를 이으니 하얗게 빛난다. 밤에 물가에서 켜면 물고기가 불빛에 몰려들 것이다.", "good")

    def jip_ready(self, p):
        return p.has(LAMP) and (getattr(p, "jip_left", 0.0) > 0 or p.has(CELL))

    def jip_lit(self, p):
        """밤 물가에서 집어등이 켜져 있는가 (그림)"""
        a = p.action
        return bool(a and a.get("kind") == "fish") and self.dark > 0.5 and self.jip_ready(p)

    def jip_bite(self, p):
        """fishing._finish_fish: 밤에 집어등을 켜고 낚으면 입질이 는다. 전기를 쓴다."""
        p.jip_on_ = False
        if self.dark <= 0.5 or not self.jip_ready(p):
            return 1.0
        use = B["fish.time"]
        if getattr(p, "jip_left", 0.0) < use and p.has(CELL):
            p.take(CELL)
            p.jip_left = getattr(p, "jip_left", 0.0) + B["jip.secs"]
            p.jip_cells = getattr(p, "jip_cells", 0) + 1
        p.jip_left = max(0.0, getattr(p, "jip_left", 0.0) - use)
        p.jip_casts = getattr(p, "jip_casts", 0) + 1
        p.jip_on_ = True
        k = B["jip.bite"]
        if not self.river_frozen and p.has("통나무배") and self.cell(p.x, p.y) == WATER:
            k *= B["jip.boat"]
        if p.jip_casts == 1 and not p.bot:
            p.say("집어등을 물 위로 내밀었다. 하얀 불빛 아래로 은빛 물고기 떼가 반짝이며 몰려든다!", "good")
        elif p.jip_left <= 0 and not p.has(CELL) and not p.bot:
            p.say("집어등 불빛이 가물가물 꺼졌다. 전지가 다 됐다.", "warn")
        return k

    def jip_caught(self, p):
        """fishing: 집어등 켜고 낚은 물고기"""
        if getattr(p, "jip_on_", False):
            p.jip_fish = getattr(p, "jip_fish", 0) + 1
