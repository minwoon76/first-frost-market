"""휘파람 (오백열셋째 장 "휘파람").

- 입술을 오므려 휘파람을 불어 본다 (hwp_blow, B["hwp.gap"]초에 한 번). 처음엔 바람 소리만 난다:
  성공 확률은 솜씨(hwp_skill, 처음 B["hwp.start"])이고, 불 때마다 B["hwp.learn"]만큼 는다.
- 휘파람이 나면 멀리(B["hwp.r"]m)까지 들린다:
  - 내 개가 "기다려" 하던 자리를 박차고 달려온다 (dogs: stay 풀림).
  - 멀리 있던 아는 이웃이 소리를 듣고 B["hwp.time"]초 동안 내 곁으로 와 따라다닌다 (bot.listen_to, p.gather_until).
- "밤에 휘파람 불면 뱀 나온다": 어두울 때(겨울 빼고) 불면 B["hwp.snake"] 확률로 발밑에 독사가 나온다 (snake.py 뱀).
- 기록: hwp_skill, hwp_blows, hwp_ok(난 번), hwp_calls(이웃을 부른 번), hwp_snakes, hwp_t(저장 안 함).
"""
import math

from ..config import B
from ..terrain import dist


class HwiparamSystem:
    COMMANDS = {"hwp_blow": ("_cmd_hwp_blow", True)}

    def hwp_skill(self, p):
        return getattr(p, "hwp_skill", None) if getattr(p, "hwp_skill", None) is not None else B["hwp.start"]

    def hwp_ready(self, p):
        return not p.bot and p.alive and self.t - getattr(p, "hwp_t", -1e9) >= B["hwp.gap"]

    def _cmd_hwp_blow(self, p, msg):
        if not self.hwp_ready(p):
            return p.say("입술이 얼얼하다. 조금 있다 다시 불자.")
        p.hwp_t = self.t
        p.hwp_blows = getattr(p, "hwp_blows", 0) + 1
        sk = self.hwp_skill(p)
        ok = self.rng.random() < sk
        p.hwp_skill = min(0.98, sk + B["hwp.learn"] * (1 - sk))
        if not ok:
            return p.say("후— 후우— 바람 빠지는 소리만 난다. 입술 모양을 바꿔 보자.", "info") or True
        first = not getattr(p, "hwp_ok", 0)
        p.hwp_ok = getattr(p, "hwp_ok", 0) + 1
        bits = ["휘이익— 맑은 휘파람 소리가 멀리 퍼진다!" if not first else "휘— 휘이익! 처음으로 휘파람이 제대로 났다!"]
        if first:
            p.joy = max(getattr(p, "joy", 0.0), B["hwp.joy"])
        g = self.dog_of(p) if hasattr(self, "dog_of") else None
        if g and dist(g.x, g.y, p.x, p.y) <= B["hwp.r"] * 2 and g.stay:
            g.stay = None
            bits.append(f"{self.dog_label(g)}이(가) 귀를 쫑긋 세우더니 꼬리를 흔들며 달려온다.")
        came = []
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if 6 < d <= B["hwp.r"] and getattr(o.bot, "listen_to", None) in (None, p.id):
                o.bot.listen_to = p.id
                came.append(o.name)
        if came:
            p.gather_until = self.t + B["hwp.time"]
            p.gather_at = None
            p.hwp_calls = getattr(p, "hwp_calls", 0) + 1
            bits.append(f"{', '.join(came[:3])}이(가) 고개를 돌리더니 이쪽으로 온다.")
        if self.dark > 0.6 and self.season != "겨울" and hasattr(self, "snakes") and self.rng.random() < B["hwp.snake"] \
                and not any(s[3] == p.id for s in self.snakes.values()):
            a = self.rng.random() * math.tau
            self.snakes[next(self._snake_ids)] = [p.x + math.cos(a) * 1.5, p.y + math.sin(a) * 1.5, self.t + B["snake.life"], p.id]
            p.hwp_snakes = getattr(p, "hwp_snakes", 0) + 1
            p.snake_seen = getattr(p, "snake_seen", 0) + 1
            bits.append("…스르륵. 발밑 풀숲에서 독사가 고개를 쳐든다! 밤에 휘파람 불면 뱀 나온다더니! 뒤로 물러서자.")
        p.say(" ".join(bits), "warn" if "독사" in bits[-1] else "good")
        return True
