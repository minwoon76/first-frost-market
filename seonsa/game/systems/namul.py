"""봄나물 (백마흔일곱째 장 "봄나물").

- 봄 풀숲에서 풀을 뜯다 보면 B["namul.chance"] 확률로 냉이·달래·쑥 **나물**을 캔다 (gathering → namul_find).
  돌괭이가 있으면 B["namul.hoe"]배 잘 캔다.
- 봄볕엔 몸이 나른하다 (춘곤): 봄에 나물 기운이 없으면 채집·장작 패기·만들기가 B["namul.dull"]배 시간이 걸린다.
  나물을 먹으면 B["namul.days"]일 동안 기운이 돌아 오히려 B["namul.fresh"]배로 빠르다 (namul_speed).
- 나물 2·소금 1로 **나물무침** 2를 무친다 (레시피). 나물무침은 기운이 B["namul.dish_days"]일 간다.
- 기록: namul_found, namul_eaten, namul_until, namul_dull(춘곤으로 늦어진 초).
"""
from ..config import B
from ..terrain import CYCLE


class NamulSystem:
    COMMANDS = {}

    def namul_fresh(self, p):
        return self.t < getattr(p, "namul_until", 0.0)

    def namul_speed(self, p, dur=None):
        if self.season != "봄" or p.bot:
            return 1.0
        if self.namul_fresh(p):
            return B["namul.fresh"]
        k = B["namul.dull"]
        if dur:
            p.namul_dull = getattr(p, "namul_dull", 0.0) + dur * (k - 1)
            if getattr(p, "_namul_tip_day", -1) != self.day_no:
                p._namul_tip_day = self.day_no
                p.out.append({"k": "info", "m": "봄볕에 몸이 나른하다 (춘곤). 풀숲에서 봄나물을 캐 먹으면 기운이 난다."})
        return k

    def namul_find(self, p, r):
        if r.kind != "grass" or self.season != "봄":
            return
        ch = B["namul.chance"] * (B["namul.hoe"] if p.has("돌괭이") else 1.0)
        if self.rng.random() >= ch or not p.add("나물"):
            return
        p.namul_found = getattr(p, "namul_found", 0) + 1
        p.out.append({"k": "got", "m": "+나물", "item": "나물"})
        if p.namul_found == 1 and not p.bot:
            p.say("풀숲 밑에 냉이·달래가 파릇하다! 봄나물을 캤다. 먹으면 나른한 봄기운이 가신다.", "good")

    def namul_eat(self, p, days):
        p.namul_until = max(self.t, getattr(p, "namul_until", 0.0)) + days * CYCLE
        p.namul_eaten = getattr(p, "namul_eaten", 0) + 1
        p.out.append({"k": "good", "m": "쌉싸름한 봄 내음이 입안 가득하다. 나른하던 몸에 기운이 돈다."})
