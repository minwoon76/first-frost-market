"""호박 (백여든두째 장 "호박").

- 여름·가을 열매 덤불에서 열매를 따다 보면 B["hobak.find"] 확률로 덤불을 타고 오른 호박 넝쿨에서 **호박씨**(2)를 받는다.
- 밭에 호박씨를 심는다 (farming CROPS "호박씨"): 넝쿨이 밭을 덮고 노란 꽃 진 자리에 호박이 굵어진다.
  거두면 땅심 따라 **호박**(k × B["hobak.yield"]), 씨도 반쯤 돌려받는다.
- 호박은 겨우내 썩지 않는다(장마 곰팡이 빼고 아무 데나 두어도 된다). **호박죽**(호박 1 + 쌀 1, 토기, 불, 세 그릇):
  먹으면 속이 뜨끈하다. 겨울에 먹으면 몸이 B["hobak.warm"] 더 데워지고 기운이 B["hobak.stamina"] 돈다 (hobak_eat).
- **호박씨 볶음**: 호박씨를 불에 볶으면 고소한 주전부리 (긴 밤 심심풀이, 기쁨).
- 기록: hobak_seeds, hobak_harvests, hobakjuk_eaten, hobakjuk_winter.
"""
from ..config import B

SEED = "호박씨"


class HobakSystem:
    def hobak_find(self, p, r):
        if p.bot or r.kind != "bush" or self.season not in ("여름", "가을") or self.rng.random() >= B["hobak.find"]:
            return False
        if p.add(SEED, 2) <= 0:
            return False
        p.hobak_seeds = getattr(p, "hobak_seeds", 0) + 1
        p.out.append({"k": "got", "m": "+호박씨 2", "item": SEED})
        if p.hobak_seeds <= 2:
            p.say("덤불을 타고 오른 넝쿨에 누런 호박이 매달려 있다! 쪼개어 씨를 받았다. 밭에 심으면 겨우내 먹을 호박이 열린다.", "good")
        return True

    def hobak_eat(self, p):
        p.hobakjuk_eaten = getattr(p, "hobakjuk_eaten", 0) + 1
        if self.season == "겨울":
            p.warmth = min(100.0, p.warmth + B["hobak.warm"])
            p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["hobak.stamina"])
            p.hobakjuk_winter = getattr(p, "hobakjuk_winter", 0) + 1
            p.say("눈 오는 날 노란 호박죽 한 그릇. 달큰하고 뜨끈해서 언 몸이 사르르 녹는다.", "good")
        else:
            p.say("달큰한 호박죽을 먹었다. 겨울에 먹으면 더 좋겠다.", "good")
