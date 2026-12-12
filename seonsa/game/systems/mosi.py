"""모시옷과 죽부인 (이백쉰셋째 장 "모시").

- 여름 풀숲에서 풀을 뜯다 보면 B["mosi.find"] 확률로 모시풀 B["mosi.n"]줄기를 벤다 (gathering, mosi_find).
- 모시(레시피, 모시풀 3, 돌 → 3): 껍질을 벗겨 이로 가늘게 째고 이어 짠 성긴 베. 모시옷(모시 3 + 끈 1).
- 모시옷을 지니면 바람이 숭숭 통해 땡볕 더위가 B["mosi.heat"]배로만 쌓인다 (heat, mosi_heat).
- 죽부인(레시피, 대나무 3 + 끈 1): 대오리로 엮은 길쭉한 바구니. 여름밤 끌어안고 자면 시원해 기운이
  B["mosi.jukbuin"]배로 찬다 (sleep, mosi_rest).
- 기록: mosi_found, mosi_cool(모시옷 덕에 덜 더운 초), jukbuin_nights(죽부인 끼고 잔 밤 몫).
"""
from ..config import B

GRASS = "모시풀"
CLOTHES = "모시옷"
JUKBUIN = "죽부인"


class MosiSystem:
    def mosi_find(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season != "여름" or self.rng.random() >= B["mosi.find"]:
            return False
        n = p.add(GRASS, int(B["mosi.n"]))
        if n <= 0:
            return False
        p.mosi_found = getattr(p, "mosi_found", 0) + 1
        p.out.append({"k": "got", "m": f"+{GRASS} {n}", "item": GRASS})
        if p.mosi_found <= 2:
            p.say("잎 뒤가 하얀 키 큰 풀, 모시풀이다. 껍질을 벗겨 째면 시원한 모시 베를 짤 수 있다.", "good")
        return True

    def mosi_heat(self, p):
        """heat 가 부른다."""
        if not p.has(CLOTHES):
            return 1.0
        p.mosi_cool = getattr(p, "mosi_cool", 0.0) + 1.0
        return B["mosi.heat"]

    def mosi_rest(self, p):
        """sleep 이 부른다: 여름밤 죽부인."""
        if self.season != "여름" or not p.has(JUKBUIN):
            return 1.0
        p.jukbuin_nights = getattr(p, "jukbuin_nights", 0.0) + 0.001
        return B["mosi.jukbuin"]
