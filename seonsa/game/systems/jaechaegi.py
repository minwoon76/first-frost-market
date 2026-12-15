"""재채기 (팔백스물여섯째 장 "재채기").

- 봄 낮, 비가 안 오면 꽃가루·송홧가루가 날린다. 지붕 밑이 아닌 밖에 있으면 B["jcg.gap"]초마다 B["jcg.chance"] 확률로
  코끝이 간질간질 "에, 에, 에취!" (사람만. 수건을 지니면 × B["jcg.cloth"]).
- 재채기 소리에 짐승이 놀란다: 재채기 뒤 B["jcg.secs"]초 동안 짐승이 알아채는 거리 × B["jcg.notice"] (animals 가 jcg_notice 를 곱한다).
  살금살금 사냥하다 에취! 하면 노루가 달아난다.
- 곁(B["jcg.hear"]m) 사람이 듣는다: 주민은 "누가 네 얘기 하나 봐" 하고, 하루 세 번째 재채기엔 "감기 조심해!"
- 꿀 한 숟갈(꿀을 먹으면, items._eat → jcg_honey): 그 고장 꿀이 코를 달래 B["jcg.honey"]초 동안 재채기가 안 난다.
- 기록: jcg_n(하루 재채기, jcg_day), jcg_total, jcg_spooked(놀라 달아나게 한 짐승), jcg_honeyed.
"""
import random

from ..config import B
from ..terrain import dist

CLOTH = "수건"


class JaechaegiSystem:
    def jcg_pollen(self):
        return self.season == "봄" and self.dark < 0.3 and self.weather not in ("rain", "storm", "snow")

    def jcg_notice(self, a, p):
        """animals.py: 막 재채기한 사람은 멀리서도 들킨다."""
        if self.t - getattr(p, "jcg_t", -1e9) <= B["jcg.secs"]:
            if not getattr(a, "_jcg_told", 0) == int(getattr(p, "jcg_t", 0)):
                a._jcg_told = int(getattr(p, "jcg_t", 0))
                p.jcg_spooked = getattr(p, "jcg_spooked", 0) + 1
            return B["jcg.notice"]
        return 1.0

    def jcg_honey(self, p):
        """items._eat: 꿀을 먹으면 꽃가루 코가 가라앉는다."""
        if self.season != "봄":
            return
        p.jcg_honey_until = self.t + B["jcg.honey"]
        p.jcg_honeyed = getattr(p, "jcg_honeyed", 0) + 1
        if getattr(p, "jcg_n", 0) > 0 and getattr(p, "jcg_day", None) == self.day_no:
            p.say("달큰한 꿀 한 숟갈에 간질간질하던 코가 스르르 가라앉는다.", "good")

    def _step_jaechaegi(self, dt):
        self._jcg_acc = getattr(self, "_jcg_acc", 0.0) + dt
        if self._jcg_acc < 5.0:
            return
        self._jcg_acc = 0.0
        if not self.jcg_pollen():
            return
        rng = getattr(self, "_jcg_rng", None)
        if rng is None:
            rng = self._jcg_rng = random.Random(11)   # 공용 w.rng 차례를 흔들지 않게
        for p in self.people.values():
            if p.bot or not p.active or not p.alive or p.waiting_train or (p.action and p.action.get("kind") == "sleep"):
                continue
            if self.t - getattr(p, "jcg_roll_t", -1e9) < B["jcg.gap"]:
                continue
            p.jcg_roll_t = self.t
            if self.t < getattr(p, "jcg_honey_until", 0.0) or self.in_shelter(p.x, p.y):
                continue
            ch = B["jcg.chance"] * (B["jcg.cloth"] if p.has(CLOTH) else 1.0)
            if rng.random() >= ch:
                continue
            self.jcg_sneeze(p)

    def jcg_sneeze(self, p):
        if getattr(p, "jcg_day", None) != self.day_no:
            p.jcg_day, p.jcg_n = self.day_no, 0
        p.jcg_n += 1
        p.jcg_total = getattr(p, "jcg_total", 0) + 1
        p.jcg_t = self.t
        n = p.jcg_n
        p.say("에, 에, 에취! 꽃가루에 코가 간질간질하다." + (" 꿀 한 숟갈이면 가라앉는다던데." if n == 2 else ""), "info")
        for o in self.people.values():
            if o is p or not o.alive or o.waiting_train or dist(o.x, o.y, p.x, p.y) > B["jcg.hear"]:
                continue
            if o.bot:
                if self.t - getattr(o, "jcg_say_t", -1e9) > 60:
                    o.jcg_say_t = self.t
                    o.say("감기 조심해요! 세 번이면 감기래요." if n >= 3 else "에취? 누가 당신 얘기 하나 봐요.")
            elif o.active:
                o.out.append({"k": "info", "m": f"{self.label_for(o, p)}이(가) \"에취!\" 하고 크게 재채기를 했다."})
        return True

    def jcg_view(self, p):
        """[꽃가루 날리나, 오늘 재채기, 꿀 남은 초, 막 재채기한 지 초] — 봄 밖이면 None."""
        if p is None or self.season != "봄":
            return None
        n = getattr(p, "jcg_n", 0) if getattr(p, "jcg_day", None) == self.day_no else 0
        return [1 if self.jcg_pollen() else 0, n, max(0, int(getattr(p, "jcg_honey_until", 0.0) - self.t)),
                round(min(99.0, self.t - getattr(p, "jcg_t", -1e9)), 1)]
