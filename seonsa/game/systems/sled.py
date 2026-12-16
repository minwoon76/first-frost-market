"""개썰매 (마흔셋째 장 "개썰매").

- **썰매**(나뭇가지 6, 끈 3, 가죽 1)를 가방에 두고, 내 개(길든 개, 기다려 아님)가 B["sled.dog_range"] m 안에 따라오면
  개가 썰매를 끈다 (p.sled_on, _step_sled 가 1초마다 정한다).
  - 짐: 들 수 있는 물건이 B["sled.cap"] 개 는다 (entities.inv_cap).
  - 겨울엔 눈·언 강 위로 미끄러져 B["sled.speed"] 배 빨리 간다 (survival._speed). 다른 철엔 풀밭을 끌어 짐만 는다.
- 썰매를 끌고 간 거리(sled_walk)를 센다. 개가 지치지는 않지만 배고프면(dogs) 따라오지 않는다.
"""
from ..config import B
from ..terrain import dist

SLED = "썰매"


class SledSystem:
    def init_sled(self):
        self._sled_acc = 0.0

    def sled_dog(self, p):
        if not p.inv.get(SLED):
            return None
        for d in getattr(self, "dogs", {}).values():
            if d.owner == p.id and d.stay is None and dist(d.x, d.y, p.x, p.y) < B["sled.dog_range"]:
                return d
        return None

    def _step_sled(self, dt):
        self._sled_acc += dt
        if self._sled_acc < 1.0:
            return
        self._sled_acc = 0.0
        for p in self.people.values():
            was = getattr(p, "sled_on", False)
            on = bool(p.present and self.sled_dog(p))
            p.sled_on = on
            if on and not was and not p.bot:
                d = self.sled_dog(p)
                nm = d.name or "개"
                p.say(f"{nm}에게 썰매 끈을 맸다. 신이 나서 꼬리를 흔든다!" + (" 눈밭을 쌩쌩 달린다." if self.season == "겨울" else " 짐을 실어 끌어 준다."), "good")
            elif was and not on and not p.bot and p.inv.get(SLED):
                p.say("개가 썰매에서 떨어졌다. 곁에 데리고 다니자.", "warn")
