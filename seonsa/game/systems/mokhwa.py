"""목화 (백예순한째 장 "목화").

- 여름·가을 열매 덤불을 뒤지다 보면 B["cotton.find"] 확률로 들목화 씨(목화씨 2)를 얻는다 (cotton_find).
- 밭에 목화씨를 뿌리면(farming CROPS) 목화가 자란다. 거두면 목화 = 포기 × B["cotton.yield"] (땅심을 조금 쓴다), 씨는 반쯤 돌려받는다.
- 씨아질(레시피 솜: 목화 2 → 솜 1 + 목화씨 1)로 씨를 빼고 솜을 튼다.
- **솜옷**(솜 3, 삼베 2): 가방에 있으면 바깥 추위가 B["cotton.cold"]배. 가볍고 따뜻하다.
- 기록: cotton_seeds(씨 찾은 번), cotton_harvests.
"""
from ..config import B

SEED = "목화씨"


class MokhwaSystem:
    COMMANDS = {}

    def cotton_find(self, p, r):
        if p.bot or r.kind != "bush" or self.season not in ("여름", "가을") or self.rng.random() >= B["cotton.find"]:
            return False
        if p.add(SEED, 2) <= 0:
            return False
        p.cotton_seeds = getattr(p, "cotton_seeds", 0) + 1
        p.out.append({"k": "got", "m": "+목화씨", "item": SEED})
        if p.cotton_seeds <= 2:
            p.say("덤불 틈에 하얀 솜뭉치가 매달린 풀이 있다. 들목화다! 씨를 받았다. 밭에 심으면 솜이 열린다.", "good")
        return True

    def cotton_cold(self, p):
        return B["cotton.cold"] if p.has("솜옷") else 1.0
