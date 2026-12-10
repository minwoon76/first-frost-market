"""들말 (예순째 장 "들말 길들이기").

- 너른 풀밭에 들말 무리(animals.json "horse")가 산다. 사슴처럼 놀라 달아나지만, 콩을 쥔 사람은 덜 무서워한다
  (animals 가 spec["calm"] 을 지닌 사람에겐 알아채는 거리를 B["horse.calm"] 배로).
- 곁(B["horse.reach"] m)에서 콩을 건네면(horse_feed) 믿음이 B["horse.trust"] 씩 오른다. 100 이 되면 내 말이 된다:
  들판의 말은 사라지고 가방에 "말"(무게 없음)이 생긴다 (기록 horses_tamed).
- 말이 있으면 뭍에선 말을 타고 다닌다: 풀밭·자갈은 B["horse.speed"] 배, 숲은 B["horse.forest"] 배 빠르다.
  물에선 내려서 고삐를 끈다. 짐도 B["horse.cap"] 개 더 싣는다 (entities.inv_cap). 탄 거리 horse_walk.
"""
from ..config import B
from ..terrain import dist, WATER, FOREST

HORSE = "말"
FEED = "콩"
CART = "달구지"


class HorseSystem:
    COMMANDS = {
        "horse_feed": ("_cmd_horse_feed", True),
    }

    def riding(self, p):
        return bool(p.inv.get(HORSE)) and self.cell(p.x, p.y) != WATER

    def carting(self, p):
        """말이 달구지를 끈다 (예순하나째 장 "달구지": 짐 B["cart.cap"] 개 더, entities.inv_cap)."""
        return bool(p.inv.get(HORSE)) and bool(p.inv.get(CART))

    def cart_note(self, p, stored=0):
        """달구지로 나른 짐을 센다: 한 번에 실은 가장 많은 짐(cart_haul), 창고에 부린 짐(cart_stored)."""
        if not self.carting(p):
            return
        p.cart_haul = max(getattr(p, "cart_haul", 0), p.count())
        if stored:
            p.cart_stored = getattr(p, "cart_stored", 0) + stored

    def horse_speed(self, p):
        if not self.riding(p):
            return 1.0
        k = B["horse.forest"] if self.cell(p.x, p.y) == FOREST else B["horse.speed"]
        return k * (B["cart.slow"] if self.carting(p) else 1.0)   # 달구지를 끌면 조금 느리다

    def _cmd_horse_feed(self, p, msg):
        a = self.animals.get(msg.get("id"))
        if a is None or a.kind != "horse" or dist(a.x, a.y, p.x, p.y) > B["horse.reach"]:
            return p.say("말이 너무 멀다. 살금살금 다가가자.")
        if p.inv.get(HORSE):
            return p.say("이미 내 말이 있다. 한 마리면 충분하다.")
        if not p.take(FEED):
            return p.say("말에게 줄 콩이 없다.")
        a.flee_until = 0.0
        a.rest_until = self.t + 4.0   # 콩을 먹느라 잠깐 선다
        trust = getattr(a, "trust", {})
        trust[p.id] = trust.get(p.id, 0) + B["horse.trust"]
        a.trust = trust
        if trust[p.id] < 100:
            return p.say(f"들말이 콩을 받아먹고 코를 킁킁댄다. 조금 마음을 연 것 같다. (믿음 {min(99, int(trust[p.id]))}%)", "good")
        del self.animals[a.id]
        p.inv[HORSE] = 1
        p.horses_tamed = getattr(p, "horses_tamed", 0) + 1
        p.say("들말이 고개를 숙여 이마를 비빈다. 이제 내 말이다! 등에 올라 달려 보자. (뭍에선 말을 탄다)", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 들말을 길들였다!", p.x, p.y)
        if not getattr(self, "_first_horse", False):
            self._first_horse = True
            self.broadcast(f"{p.name}이(가) 처음으로 들말을 길들였다. 말발굽 소리가 들판을 울린다.", "legend")
        return True
