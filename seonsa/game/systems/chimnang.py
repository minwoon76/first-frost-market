"""침낭 (삼백여든째 장 "침낭").

- 발명(invent): 침낭(솜 3 + 가죽 1 + 삼베 2, 돌도끼; 가방에 넣고 다니는 물건):
  삼베 두 겹 사이에 솜을 누비고 바닥에 가죽을 댄 자루. 회사 다닐 때 한 번 가 본 캠핑장의 그 미라 같은 자루.
- 불도 지붕도 없는 바깥에서도 침낭이 있으면 눈을 붙일 수 있다 (물 위는 안 된다).
  다만 바깥은 지켜 주는 것이 없다: 깨어 있는 호랑이가 B["bag.tiger"]m 안에 들면 소스라쳐 깬다.
- 침낭 속에서 자면 밤에도, 한겨울 낮에도 체온이 B["bag.sleep"]배로만 식는다 (짚방석과 겹친다).
- 침낭 속에서 아침까지 자면 B["bag.joy"]초 기쁨 (하루 한 번). 바깥에서 무사히 넘긴 밤은 bag_outside로 센다.
- 기록: bag_made, bag_nights, bag_outside, bag_woken.
"""
from ..config import B
from ..terrain import dist, WATER

BAG = "침낭"


class ChimnangSystem:
    COMMANDS = {}

    def bag_made(self, p, name):
        if name != BAG:
            return
        p.bag_made = getattr(p, "bag_made", 0) + 1
        if p.bag_made <= 1 and not p.bot:
            p.say("삼베 두 겹 사이에 솜을 누비고 바닥엔 가죽을 댔다. 캠핑장에서 본 그 자루다. 이제 어디서든 잘 수 있다.", "good")

    def _bag_tiger(self, p):
        for tg in self.tigers.values():
            if tg.state in ("home", "waking", "trapped", "flee", "fed"):
                continue
            if dist(tg.x, tg.y, p.x, p.y) < B["bag.tiger"]:
                return tg
        return None

    def bag_ok(self, p):
        """sleep: 침낭이 있으면 바깥에서도 잘 수 있다."""
        if not p.inv.get(BAG) or self.cell(p.x, p.y) == WATER:
            return False
        return self._bag_tiger(p) is None

    def bag_sleep_place(self, p, safe):
        """sleep._sleep_place_ok 보탬: 지킴 없는 곳이면 침낭 갈래."""
        if safe:
            return True
        if self.bag_ok(p):
            return True
        a = p.action
        if a and a.get("kind") == "sleep" and p.inv.get(BAG) and self._bag_tiger(p) and not p.bot:
            p.bag_woken = getattr(p, "bag_woken", 0) + 1
            p.say("부스럭... 침낭 속에서 눈이 번쩍 뜨였다. 가까이 호랑이 기척이다!", "warn")
        return False

    def bag_cold(self, p):
        """survival: 자는 동안 체온 식는 배율."""
        a = p.action
        if not a or a.get("kind") != "sleep" or not p.inv.get(BAG):
            return 1.0
        self.bag_note(p)
        return B["bag.sleep"]

    def bag_note(self, p):
        """sleep: 침낭 속에서 자는 밤을 센다 (불 곁이어도)."""
        if not p.inv.get(BAG):
            return
        if getattr(p, "bag_night", -1) != self.day_no:
            p.bag_night = self.day_no
            p.bag_nights = getattr(p, "bag_nights", 0) + 1
            p.bag_out_tonight = self.is_safe(p) not in ("fire", "shelter", "wreck", "fence")
            if p.bag_nights <= 1 and not p.bot:
                p.say("침낭 지퍼... 아니, 끈을 목까지 조였다. 솜 속이 금세 훈훈해진다.", "info")

    def bag_wake(self, p):
        """sleep: 아침에 깼을 때."""
        if not p.inv.get(BAG) or getattr(p, "bag_night", -1) not in (self.day_no, self.day_no - 1):
            return
        if getattr(p, "bag_joy_day", -1) == self.day_no:
            return
        p.bag_joy_day = self.day_no
        p.joy = max(getattr(p, "joy", 0.0), B["bag.joy"])
        if getattr(p, "bag_out_tonight", False):
            p.bag_outside = getattr(p, "bag_outside", 0) + 1
            p.bag_out_tonight = False
            if not p.bot:
                p.say("하늘을 지붕 삼아 침낭에서 밤을 넘겼다. 이슬 젖은 아침 공기가 달다.", "good")
