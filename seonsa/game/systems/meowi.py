"""머위 (오백예순둘째 장 "머위").

- 봄·여름, 강가(강 가운데에서 B["mwi.bank"]m 안) 풀숲을 뒤지면 B["mwi.find"] 확률로 머위 1~2 (gathering mwi_find).
- 머위는 쌉싸름하다 (items.json food). 먹으면:
  - 체했으면 쓴맛이 꽉 막힌 속을 뚫는다 (chehada che_block 은 머위를 막지 않는다, _che_end).
  - 입맛이 돈다: B["mwi.secs"]초 안에 다른 것을 먹으면 배가 B["mwi.side"] 더 찬다 (items._eat mwi_side, 한 번).
- 기록: mwi_found, mwi_eaten, mwi_cured, mwi_sides.
"""
from ..config import B
from ..terrain import river_x

ITEM = "머위"


class MeowiSystem:
    COMMANDS = {}

    def mwi_find(self, p, r):
        """gathering 이 풀숲을 뒤진 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season not in ("봄", "여름"):
            return False
        if abs(r.x - river_x(r.y)) > B["mwi.bank"] or self.rng.random() >= B["mwi.find"]:
            return False
        got = p.add(ITEM, 1 + int(self.rng.random() * 2))
        if got <= 0:
            return False
        p.mwi_found = getattr(p, "mwi_found", 0) + got
        p.out.append({"k": "got", "m": f"+{ITEM} {got}", "item": ITEM})
        if p.mwi_found <= 4:
            p.say("물가 그늘에 둥글넓적한 머위 잎이 우산처럼 펼쳐져 있다. 쌉싸름한 게 입맛 돋우는 나물이다.", "good")
        return True

    def mwi_ate(self, p, item):
        if p.bot or item != ITEM:
            return
        p.mwi_eaten = getattr(p, "mwi_eaten", 0) + 1
        p.mwi_until = self.t + B["mwi.secs"]
        if hasattr(self, "che_on") and self.che_on(p):
            p.mwi_cured = getattr(p, "mwi_cured", 0) + 1
            self._che_end(p, "쌉싸름한 머위 즙이 꽉 막힌 명치를 쑥 뚫었다. 꺼억~ 살 것 같다!")
        else:
            p.say("쓰다! 그런데 쓴맛 끝에 침이 고이고 입맛이 확 돈다. 지금 밥을 먹으면 꿀맛이겠다.", "info")

    def mwi_side(self, p, item):
        """items._eat: 머위로 입맛이 돈 뒤 먹으면 배가 더 찬다."""
        if p.bot or item == ITEM or self.t >= getattr(p, "mwi_until", 0.0):
            return 0.0
        p.mwi_until = 0.0
        p.mwi_sides = getattr(p, "mwi_sides", 0) + 1
        return B["mwi.side"]
