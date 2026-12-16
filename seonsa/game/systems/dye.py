"""물들이기 (서른아홉째 장 "쪽빛 물들이기").

- 들판의 **쪽**(자원 "indigo", 덤불 곁, core._gen_indigo, INDIGO_ID0)에서 쪽 잎을 뜯는다.
- 쪽 잎 4나 열매 5를 물 토기에 우려 끓이면 **쪽물**·**열매물** (items.json dye = 물들일 색, 토기는 돌려받는다).
- 물감을 쓰면(use) 윗옷이 그 색으로 물든다 (p.dye, 직업 겉모습은 그대로, 화면 gear 에 "dye:#색").
  처음 물들이면 기분이 좋다 (B["dye.joy"]). 기록 dyes.
- 물감을 이웃(주민)에게 건네면 그 자리에서 옷을 물들이고 좋아한다 (dye_gifts).
"""
from ..config import B, ITEMS


class DyeSystem:
    def dye_with(self, p, item):
        color = (ITEMS.get(item) or {}).get("dye")
        if not color or not p.has(item):
            return False
        p.take(item)
        same = getattr(p, "dye", "") == color
        p.dye = color
        p.dyes = getattr(p, "dyes", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["dye.joy"])
        if not p.bot:
            p.say(("옷을 한 번 더 담가 빛깔이 더 짙어졌다." if same else f"윗옷을 {item}에 담갔다 말렸다. 물이 곱게 들었다! ")
                  + ("회색 작업복만 입던 때가 언제였나 싶다." if not same else ""), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}의 옷 빛깔이 달라졌다. 곱다!", p.x, p.y)
        return True

    def dye_gift(self, p, o, item):
        if not (ITEMS.get(item) or {}).get("dye"):
            return
        p.dye_gifts = getattr(p, "dye_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 2
            self.dye_with(o, item)
            o.bot.line("dye")
