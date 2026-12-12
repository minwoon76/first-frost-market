"""소쿠리 (삼백열아홉째 장 "소쿠리").

- 소쿠리(대나무 2 + 끈 1): 대오리를 성글게 엮은 둥근 바구니. 허리춤에 끼고 다닌다 (gear "sokuri").
- 가방에 소쿠리가 있으면 열매·도토리·버섯·뽕잎을 딸 때 B["so.extra"] 확률로 한 줌을 더 담는다
  (그 자리에 남은 것이 있으면 하나 더 덜어 온다. 손으로 쥐면 흘리던 것을 바구니에 받는다).
- 더 담을 때마다 닳아 B["so.uses"]번이면 대오리가 터져 버린다. 다시 엮자.
- 기록: so_made, so_extra, so_broken.
"""
from ..config import B

BASKET = "소쿠리"
KINDS = ("bush", "acorn", "mushroom", "mulberry")


class SokuriSystem:
    COMMANDS = {}

    def so_made(self, p, name):
        if name != BASKET:
            return
        p.so_made = getattr(p, "so_made", 0) + 1
        if p.so_made <= 1 and not p.bot:
            p.say("대오리를 엮어 둥근 소쿠리를 만들었다. 허리춤에 끼면 열매·도토리·버섯을 흘리지 않고 한 줌씩 더 담는다.", "good")

    def so_pick(self, p, r, item):
        """gathering 이 열매·도토리·버섯·뽕잎을 딴 뒤 부른다. 더 담았으면 True."""
        if r.kind not in KINDS or not p.has(BASKET) or r.amt < 1:
            return False
        if self.rng.random() >= B["so.extra"]:
            return False
        if p.add(item) <= 0:
            return False
        r.amt -= 1
        if r.regrow_at is None:
            r.regrow_at = self.t + self.regrow_secs(r.kind)
        self.res_changed.add(r.id)
        p.so_extra = getattr(p, "so_extra", 0) + 1
        p.out.append({"k": "got", "m": f"+{item} (소쿠리)", "item": item})
        if p.so_extra <= 1 and not p.bot:
            p.say(f"소쿠리에 {item}을(를) 한 줌 더 받았다. 손으로 쥘 때보다 넉넉하다.", "good")
        p.so_wear = getattr(p, "so_wear", 0) + 1
        if p.so_wear >= B["so.uses"]:
            p.so_wear = 0
            p.take(BASKET)
            p.so_broken = getattr(p, "so_broken", 0) + 1
            if not p.bot:
                p.say("뚝, 소쿠리 대오리가 터졌다. 너무 많이 담았나 보다. 대나무로 다시 엮자.", "warn")
        return True
