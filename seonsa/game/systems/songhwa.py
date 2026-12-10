"""송화 다식 (이백마흔셋째 장 "송화 다식").

- 늦봄(봄 B["dasik.from"]째 날부터) 소나무에서 나무를 하다 보면 B["dasik.find"] 확률로 노란 **송화가루** B["dasik.n"]줌을 턴다.
- 다식(레시피, 송화가루 2 + 꿀 1, 돌): 꿀에 갠 송화가루를 다식판(돌)에 꼭꼭 박아 낸 노란 과자. 한 번에 4개, 상하지 않는다.
  먹으면(food "dasik") 기쁘고 기운이 돈다 (B["dasik.stamina"]).
- 성묘(seongmyo.py) 때 올리는 먹을거리로 가장 먼저 쓰고, 정성이 커 지혜가 곁에 있는 날 수가 B["dasik.offer"]배 더 간다.
- 기록: dasik_found, dasik_made, dasik_eaten, dasik_offered.
"""
from ..config import B
from .solbang import is_pine

POLLEN = "송화가루"
DASIK = "다식"


class SonghwaSystem:
    COMMANDS = {}

    def songhwa_find(self, p, r):
        """gathering 이 나무를 한 뒤 부른다."""
        if (p.bot or not is_pine(r) or self.season != "봄" or self.season_day()[0] < int(B["dasik.from"])
                or self.rng.random() >= B["dasik.find"]):
            return False
        n = p.add(POLLEN, int(B["dasik.n"]))
        if n <= 0:
            return False
        p.dasik_found = getattr(p, "dasik_found", 0) + 1
        p.out.append({"k": "got", "m": f"+송화가루 {n}", "item": POLLEN})
        if p.dasik_found <= 2:
            p.say("소나무 가지를 흔드니 노란 송홧가루가 연기처럼 피어오른다. 꿀에 개어 다식을 박자.", "good")
        return True

    def dasik_made(self, p, name):
        if name != DASIK:
            return
        p.dasik_made = getattr(p, "dasik_made", 0) + 1
        if p.dasik_made <= 1:
            p.say("꿀에 갠 송화가루를 돌 틀에 꼭꼭 박아 냈다. 노랗고 고운 다식이다. 성묘 때 올리면 정성이 크다.", "good")

    def dasik_eat(self, p):
        p.dasik_eaten = getattr(p, "dasik_eaten", 0) + 1
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["dasik.stamina"])

    def dasik_offer(self, p, food):
        """seongmyo 가 올린 먹을거리를 고른 뒤: 다식이면 날 수 배율."""
        if food != DASIK:
            return 1.0
        p.dasik_offered = getattr(p, "dasik_offered", 0) + 1
        return B["dasik.offer"]
