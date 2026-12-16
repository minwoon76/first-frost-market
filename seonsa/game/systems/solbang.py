"""솔방울 (백쉰여섯째 장 "솔방울").

- 소나무(나무 넷 중 하나, 그림과 같은 해시: is_pine)에서 가을·겨울에 나뭇가지를 주우면 B["pine.find"] 확률로 솔방울이 함께 나온다.
- 솔방울은 송진이 배어 잘 탄다:
  - 불쏘시개로 쓴다: 부싯돌·활비비로 불 붙일 때 마른풀이 없어도 솔방울로 붙이고, 솔방울이 있으면 붙을 확률이 B["pine.light"]배 (많아야 0.95).
    불이 붙으면 솔방울 하나를 쓴다 (마른풀을 아낀다).
  - 불에 넣으면 금세 활활 탄다 (items.json fuel).
- 기록: pine_found(주운 솔방울), pine_lit(솔방울로 붙인 불).
"""
from ..config import B

CONE = "솔방울"
M32 = 0xFFFFFFFF


def _imul(a, b):
    return ((a & M32) * (b & M32)) & M32


def js_hash(x, y):
    """static/js/core.js 의 hash(x, y) 와 같은 값 (나무 모양 고르기)."""
    h = (_imul(int(x), 374761393) + _imul(int(y), 668265263)) & M32
    h = _imul(h ^ (h >> 13), 1274126177)
    return ((h ^ (h >> 16)) & M32) / 4294967295


def is_pine(r):
    return r.kind == "tree" and int(js_hash(r.id, 3) * 4) == 3


class SolbangSystem:
    COMMANDS = {}

    def pine_find(self, p, r):
        if p.bot or not is_pine(r) or self.season not in ("가을", "겨울"):
            return False
        if self.rng.random() >= B["pine.find"] or not p.add(CONE):
            return False
        p.pine_found = getattr(p, "pine_found", 0) + 1
        p.out.append({"k": "got", "m": "+솔방울", "item": CONE})
        if p.pine_found == 1:
            p.say("나뭇가지 사이에서 솔방울이 툭 떨어졌다. 송진 냄새가 난다. 이거면 불이 잘 붙겠다.", "good")
        return True

    def pine_tinder(self, p):
        """불쏘시개가 있나 (마른풀 또는 솔방울)."""
        return p.has("마른풀") or p.has(CONE) or p.has("낙엽") or p.has("솔가리") or p.has("자작나무 껍질")   # 낙엽 (danpung.py), 솔가리 (solgari.py)

    def pine_chance(self, p, chance):
        if self.bch_first(p):   # 자작나무 껍질: 젖어도 탄다 (jajak.py)
            return min(0.95, chance * B["bch.light"])
        if p.has(CONE):
            return min(0.95, chance * B["pine.light"])
        return min(0.95, chance * B["sg.light"]) if p.has("솔가리") else chance * (B["bch.wet"] if self.bch_wet(p) else 1.0)   # 빗속 눅은 마른풀 (jajak.py)

    def pine_use(self, p):
        """불이 붙었을 때 쓸 불쏘시개: 솔방울이 있으면 솔방울, 없으면 마른풀."""
        if self.bch_first(p) and self.bch_use(p):   # 자작나무 껍질 (jajak.py)
            return
        if p.take(CONE):
            p.pine_lit = getattr(p, "pine_lit", 0) + 1
            if p.pine_lit == 1:
                p.say("송진 밴 솔방울에 불똥이 닿자 화르륵 타올랐다. 마른풀보다 훨씬 잘 붙는다.", "good")
            return
        if self.sg_use(p):   # 솔가리 (solgari.py)
            return
        if not p.take("마른풀"):
            p.take("낙엽")
