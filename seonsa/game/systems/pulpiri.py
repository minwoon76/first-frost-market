"""풀피리 (오백예순넷째 장 "풀피리").

- 봄·여름·가을, 풀숲 곁(B["pul.grass"]m)에서 풀잎 하나를 입술에 대고 분다 (pul_blow, B["pul.cool"]초에 한 번).
- 처음엔 "푸쉬익" 바람 소리만 난다. 불수록 솜씨가 붙는다: 성공 = pul.base + 솜씨 × (1 - pul.base), 솜씨 += pul.learn × (1 - 솜씨).
- 제대로 "삐리리—" 울리면 멀리(B["pul.hear"]m) 있는 아는 이웃이 같은 가락으로 답한다 → 어느 쪽 몇 m 에 있는지 안다 (사람 찾기).
  곁(B["pul.near"]m) 이웃은 신나서 정 +1 (이웃마다 하루 한 번).
- 기록: pul_blown, pul_good, pul_skill, pul_answers.
"""
import math

from ..config import B
from ..terrain import dist

DIRS = ("동", "남동", "남", "남서", "서", "북서", "북", "북동")


def dir_name(dx, dy):
    return DIRS[int(round(math.atan2(dy, dx) / (math.pi / 4))) % 8]


class PulpiriSystem:
    COMMANDS = {"pul_blow": ("_cmd_pul_blow", True)}

    def pul_grass(self, p):
        return bool(self.res_near(p.x, p.y, B["pul.grass"], "grass", False))

    def pul_can(self, p):
        return (not p.bot and self.season != "겨울" and self.t - getattr(p, "pul_t", -1e9) >= B["pul.cool"]
                and self.pul_grass(p))

    def pul_odds(self, p):
        s = getattr(p, "pul_skill", 0.0)
        return B["pul.base"] + s * (1 - B["pul.base"])

    def _cmd_pul_blow(self, p, msg):
        if self.season == "겨울":
            return p.say("풀이 다 시들었다. 풀피리는 풀이 푸를 때 불자.") or True
        if not self.pul_grass(p):
            return p.say("풀잎을 뜯을 풀숲이 곁에 없다.") or True
        if self.t - getattr(p, "pul_t", -1e9) < B["pul.cool"]:
            return p.say("입술이 얼얼하다. 조금 쉬었다 불자.") or True
        p.pul_t = self.t
        p.pul_blown = getattr(p, "pul_blown", 0) + 1
        ok = self.rng.random() < self.pul_odds(p)
        s = getattr(p, "pul_skill", 0.0)
        p.pul_skill = s + B["pul.learn"] * (1 - s)
        near = [o for o in self.people.values() if o.bot and o.alive and o.active and not o.downed and o.id != p.id
                and dist(o.x, o.y, p.x, p.y) <= B["pul.near"]]
        if not ok:
            msg_ = "풀잎을 입술에 대고 불었다. \"푸쉬익…\" 바람 새는 소리만 난다."
            if near:
                msg_ += f" {near[0].name}이(가) 킥킥 웃는다."
            p.say(msg_ + f" (솜씨 {round(p.pul_skill * 100)}%)", "info")
            return True
        p.pul_good = getattr(p, "pul_good", 0) + 1
        lines = ["풀잎이 떨리며 \"삐리리—\" 맑은 소리가 들판에 퍼졌다."]
        day = getattr(p, "pul_day", None)
        if not isinstance(day, dict):
            day = {}
        for o in near:
            if o.id in p.known and day.get(o.id) != self.day_no:
                day[o.id] = self.day_no
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                lines.append(f"{o.name}: \"우와, 나도 가르쳐 줘요!\"")
        p.pul_day = day
        far = sorted(((dist(o.x, o.y, p.x, p.y), o) for o in self.people.values()
                      if o.bot and o.alive and o.active and o.id in p.known and B["pul.near"] < dist(o.x, o.y, p.x, p.y) <= B["pul.hear"]),
                     key=lambda e: e[0])[:3]
        if far:
            p.pul_answers = getattr(p, "pul_answers", 0) + len(far)
            lines.append("멀리서 답하는 풀피리: " + ", ".join(f"{o.name}({dir_name(o.x - p.x, o.y - p.y)}쪽 {round(d)}m)" for d, o in far))
            p.pul_echo = [[o.id, o.name, round(o.x, 1), round(o.y, 1)] for d, o in far]
            p.pul_echo_until = self.t + B["pul.show"]
        p.joy = max(getattr(p, "joy", 0.0), B["pul.joy"])
        p.say(" ".join(lines), "good")
        return True

    def pul_view(self, p):
        if p.bot or self.season == "겨울" or not self.pul_grass(p):
            return None
        return [1 if self.pul_can(p) else 0, round(self.pul_odds(p) * 100)]

    def pul_echo_view(self, p):
        if self.t > getattr(p, "pul_echo_until", -1):
            return None
        return getattr(p, "pul_echo", None)
