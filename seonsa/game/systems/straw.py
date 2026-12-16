"""도롱이와 삿갓 (일흔여덟째 장 "도롱이와 삿갓").

- **도롱이**(wear "rain"): 마른풀을 엮어 어깨에 두르는 비옷. 비·폭우에 젖어 식는 몫(cold.wet)을 B["straw.cape"]배로 줄인다.
- **삿갓**(wear "head"): 마른풀과 나뭇가지로 엮은 넓은 갓. 젖는 몫을 B["straw.hat"]배 더 줄이고,
  여름 한낮 땡볕에 기운이 덜 빠진다 (달릴 때 기력 소모 x B["straw.sun"]).
- 기록: rain_dry(도롱이를 두르고 비 속에서 보낸 초), rain_work(그동안 한 채집·만들기 횟수).
"""
from ..config import B
from ..terrain import in_wreck


class StrawSystem:
    COMMANDS = {}

    def init_straw(self):
        self._straw_acc = 0.0

    def straw_wet(self, p):
        """젖는 몫에 곱하는 배율 (1이면 그대로)"""
        k = 1.0
        if p.has("도롱이"):
            k *= B["straw.cape"]
        if p.has("삿갓"):
            k *= B["straw.hat"]
        return k

    def straw_sun(self, p):
        if p.has("삿갓") and self.season == "여름" and self.dark < 0.2 and getattr(self, "weather", None) == "clear":
            return B["straw.sun"]
        return 1.0

    def straw_raining_on(self, p):
        return (getattr(self, "weather", None) in ("rain", "storm") and p.active
                and not self.in_shelter(p.x, p.y) and not in_wreck(p.x, p.y))

    def straw_work(self, p):
        """채집·만들기를 마쳤을 때: 도롱이 두르고 비 속에서 일했으면 센다"""
        if p.has("도롱이") and self.straw_raining_on(p):
            p.rain_work = getattr(p, "rain_work", 0) + 1

    def _step_straw(self, dt):
        self._straw_acc += dt
        if self._straw_acc < 1.0:
            return
        step, self._straw_acc = self._straw_acc, 0.0
        if getattr(self, "weather", None) not in ("rain", "storm"):
            return
        for p in self.people.values():
            if p.has("도롱이") and self.straw_raining_on(p):
                before = getattr(p, "rain_dry", 0.0)
                p.rain_dry = before + step
                if before < 30 <= p.rain_dry and not p.bot:
                    p.say("빗방울이 도롱이 풀잎을 타고 주르륵 흘러내린다. 속은 보송하다.", "good")
