"""쏘가리 (칠백마흔째 장 "쏘가리").

- 마을 둘레 강에서 물폭이 가장 좁은 곳엔 물살이 바위에 부딪혀 하얗게 부서지는 여울이 있다 (sgr_spot, 늘 같은 자리).
  처음 B["sgr.see"]m 안에 오면 알아본다 (sgr_seen).
- 쏘가리는 여울 바위 밑에 산다: 여름·가을, 여울 B["sgr.r"]m 안에서 낚은 물고기가 B["sgr.chance"] 확률로 쏘가리다 (fishing → sgr_fish).
- 쏘가리 등지느러미 가시엔 독이 있다: 맨손으로 바늘을 빼다 찔리면 체력 −B["sgr.hurt"], 손이 퉁퉁 붓는다.
  매 장갑을 끼고 있으면 안 찔린다.
- 쏘가리(물건)는 값이 높다. 쏘가리탕 (레시피, 토기·불): 민물고기 가운데 으뜸이라는 맛.
- 기록: sgr_seen, sgr_caught, sgr_pricked.
"""
from ..config import B
from ..terrain import CAMP, dist, river_w, river_x

FISH = "쏘가리"


class SogariSystem:
    COMMANDS = {}

    def sgr_spot(self):
        c = getattr(self, "_sgr_cache", None)
        if c is not None:
            return c
        best = None
        for k in range(-30, 31):
            y = CAMP[1] + k * 5.0
            if abs(k) < 6:   # 불터 바로 앞은 빼고
                continue
            if hasattr(self, "eun_spot") and abs(y - self.eun_spot()[1]) < 30:   # 은어 자갈 여울과 겹치지 않게 (euneo.py)
                continue
            w = river_w(y)
            if best is None or w < best[0]:
                best = (w, y)
        y = best[1]
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        x = river_x(y) + side * (river_w(y) / 2 - 1.5)
        self._sgr_cache = (round(x, 1), round(y, 1))
        return self._sgr_cache

    def sgr_fish(self, p):
        """fishing._finish_fish: 여울에서 낚은 물고기가 쏘가리인가."""
        if self.river_frozen or self.season not in ("여름", "가을"):
            return False
        sx, sy = self.sgr_spot()
        if dist(sx, sy, p.x, p.y) > B["sgr.r"] or self.rng.random() >= B["sgr.chance"]:
            return False
        if not p.take("물고기", 1):
            return False
        if p.add(FISH) == 0:
            p.add("물고기")
            return False
        p.sgr_caught = getattr(p, "sgr_caught", 0) + 1
        p.out.append({"k": "got", "m": "+쏘가리", "item": FISH})
        if p.has("매 장갑"):
            p.say("여울 바위 밑에서 묵직하게 끌려 나온다 — 누런 몸에 검은 얼룩, 쏘가리다! 매 장갑 낀 손으로 가시를 눌러 잡고 바늘을 뺐다.", "good")
        else:
            p.hp = max(1.0, p.hp - B["sgr.hurt"])
            p.sgr_pricked = getattr(p, "sgr_pricked", 0) + 1
            p.say("여울 바위 밑에서 묵직하게 끌려 나온다 — 누런 몸에 검은 얼룩, 쏘가리다! 맨손으로 바늘을 빼다 등지느러미 가시에 콱 찔렸다. "
                  "손가락이 욱신욱신 붓는다… 쏘가리는 장갑을 끼고 잡아야 한다.", "warn")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 여울에서 쏘가리를 낚았다!", p.x, p.y)
        if p.sgr_caught == 1:
            self.chr_add(f"{p.name}이(가) 여울 바위 밑에서 쏘가리를 낚았다")
        return True

    def _step_sogari(self, dt):
        self._sgr_acc = getattr(self, "_sgr_acc", 0.0) + dt
        if self._sgr_acc < 2.0:
            return
        self._sgr_acc = 0.0
        if self.river_frozen:
            return
        sx, sy = self.sgr_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "sgr_seen", 0):
                continue
            if dist(sx, sy, p.x, p.y) <= B["sgr.see"]:
                p.sgr_seen = 1
                p.say("강폭이 좁아지며 물살이 바위에 부딪혀 하얗게 부서진다. 여울이다. "
                      "옛사람들 말로 쏘가리는 이런 여울 바위 밑에 숨어 산다던데… 여름·가을에 여기서 낚아 보자.", "info")

    def sgr_view(self, p):
        """여울 [x, y, 얼었나, 낚시할 둑 x, y] (B["sgr.show"]m 안) 또는 None."""
        if p.bot:
            return None
        sx, sy = self.sgr_spot()
        if dist(sx, sy, p.x, p.y) > B["sgr.show"]:
            return None
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        bx = round(river_x(sy) + side * (river_w(sy) / 2 + 1.0), 1)
        return [sx, sy, int(self.river_frozen), bx, sy]
