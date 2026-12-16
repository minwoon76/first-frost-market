"""개미 떼 (삼백한째 장 "개미 떼").

- 비가 오기 앞서 하늘이 흐려지기도 전에(B["ant.lead"]초 앞) 개미가 먼저 안다. 맑은 날 비가 오기로 정해지면
  곧장 흐려지지 않고 B["ant.lead"]초 동안 맑은 채로 "개미 징조" 때가 된다 (겨울엔 개미가 땅속에 숨어 없다).
- 징조 때와 흐린 때, 밖에 있는 사람 곁(B["ant.near"]m) 풀밭·자갈밭에 개미 떼가 줄지어 나온다 (p.ant).
- 개미 떼 들여다보기(명령 ant_watch, 곁 B["ant.reach"]m): 오는 비가 폭우면 개미들이 흰 알을 물고 높은 데로 줄지어
  오르고 ("큰비가 온다. 강가 물건을 치우자"), 보통 비면 구멍 어귀를 흙으로 바삐 막는다 ("곧 비가 온다. 멍석을 걷자").
  폭우는 흐릴 때가 아니라 개미 징조 때에 미리 정해 둔다 (_ant_storm).
- 기록: ant_watches, ant_storms(폭우를 미리 안 번).
"""
import math

from ..config import B
from ..terrain import FOREST, WATER, CLIFF, dist, in_wreck


class GaemiSystem:
    COMMANDS = {"ant_watch": ("_cmd_ant_watch", True)}

    def ant_omen_start(self, storm):
        """weather: 맑은 날 비가 오기로 정해졌을 때. True면 개미 징조 때를 연다."""
        if B["ant.lead"] <= 0 or self.season == "겨울":
            return False
        self._ant_pending = True
        self._ant_storm = bool(storm)
        self.weather_until = self.t + B["ant.lead"]
        return True

    def ant_time(self):
        return self.season != "겨울" and (getattr(self, "_ant_pending", False) or self.weather == "cloudy")

    def _ant_spot(self, p):
        for k in range(10):
            a = self.rng.uniform(0, math.tau)
            r = self.rng.uniform(2.5, B["ant.near"])
            x, y = p.x + math.cos(a) * r, p.y + math.sin(a) * r
            if self.cell(x, y) not in (WATER, CLIFF, FOREST) and not in_wreck(x, y):
                return round(x, 1), round(y, 1)
        return None

    def _step_gaemi(self, dt):
        acc = getattr(self, "_ant_acc", 0.0) + dt
        if acc < 3.0:
            self._ant_acc = acc
            return
        self._ant_acc = 0.0
        on = self.ant_time()
        for p in self.people.values():
            a = getattr(p, "ant", None)
            if not on:
                if a:
                    p.ant = None
                continue
            if p.bot or not p.alive or not p.present or self.is_safe(p) in ("shelter", "wreck") or self.dark > 0.6:
                continue
            if a and a.get("s") == getattr(self, "_ant_storm", False) and dist(a["x"], a["y"], p.x, p.y) < B["ant.near"] * 3:
                continue
            sp = self._ant_spot(p)
            if sp:
                p.ant = {"x": sp[0], "y": sp[1], "s": bool(getattr(self, "_ant_storm", False)), "seen": bool(a and a.get("seen"))}

    def _cmd_ant_watch(self, p, msg):
        a = getattr(p, "ant", None)
        if not a or not self.ant_time():
            return p.say("개미가 보이지 않는다.")
        if dist(a["x"], a["y"], p.x, p.y) > B["ant.reach"]:
            return p.say("더 가까이 가서 들여다보자.")
        p.ant_watches = getattr(p, "ant_watches", 0) + 1
        first = not a.get("seen")
        a["seen"] = True
        soon = "흐려지기도 전에" if getattr(self, "_ant_pending", False) else "곧"
        if a["s"]:
            if first:
                p.ant_storms = getattr(p, "ant_storms", 0) + 1
            p.say(f"개미들이 하얀 알을 입에 물고 줄지어 높은 데로 기어오른다. 큰비(폭우)가 {soon} 온다! 강가에 둔 것을 치우고 높은 데로 피하자.", "danger")
        else:
            p.say(f"개미들이 구멍 어귀에 흙을 바삐 물어다 막는다. {soon} 비가 온다. 널어 둔 것을 걷고 불은 지붕 아래로.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 쪼그려 앉아 개미 떼를 들여다본다.", p.x, p.y)
        return True
