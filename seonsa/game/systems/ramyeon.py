"""라면 (삼백일흔둘째 장 "라면").

- 생라면(레시피 after 기름: 가루 2 + 소금 1 + 기름 1, 불 → 3): 반죽을 가늘게 뽑아 꼬불꼬불 말아 기름에 튀겨 말린다.
  가볍고 오래 간다. 그냥 부숴 먹어도 고소하다 (조금 든든).
- 라면(생라면 1 + 물 토기 1, 불 → 1, 토기는 돌려받는다): 끓는 물에 3분. 배 든든, 몸이 녹는다.
  - 밤에 먹으면 "야식": 기운이 가득 찬다 (stamina 100), 기쁨 B["ra.night_joy"].
  - 가방에 김치가 있으면 하나 곁들여 배가 B["ra.kimchi"] 더 찬다. 라면엔 김치.
  야근 끝 편의점 컵라면 그 맛. 이 땅에서 다시 먹을 줄이야.
- 기록: ra_eaten, ra_night, ra_kimchi.
"""
from ..config import B


class RamyeonSystem:
    COMMANDS = {}

    def ramyeon_eat(self, p):
        """items._eat: 끓인 라면을 먹은 뒤."""
        p.ra_eaten = getattr(p, "ra_eaten", 0) + 1
        msg = "후루룩... 꼬불꼬불 면발에 짭짤한 국물. 야근 끝 편의점 컵라면 그 맛이다."
        if self.dark > 0.6:
            p.ra_night = getattr(p, "ra_night", 0) + 1
            p.stamina = 100.0
            p.joy = max(getattr(p, "joy", 0.0), B["ra.night_joy"])
            msg += " 밤에 먹는 야식이라 더 맛있다. 기운이 솟는다."
        if p.take("김치"):
            p.ra_kimchi = getattr(p, "ra_kimchi", 0) + 1
            p.hunger = min(100.0, p.hunger + B["ra.kimchi"])
            msg += " 김치 한 조각 얹으니 완벽하다."
        if p.ra_eaten <= 1 and not p.bot:
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 김이 펄펄 나는 토기에 코를 박고 면을 후루룩 들이켠다. 냄새가 기막히다.", p.x, p.y)
        p.say(msg, "good")
