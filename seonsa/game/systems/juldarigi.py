"""줄다리기 (백열한째 장 "줄다리기").

- 밧줄 셋을 꼬아 굵은 **동아줄**(밧줄 3)을 만든다.
- 마을 깃발 곁(B["jul.reach"]m)에서 동아줄을 펼치면(juldarigi) 깃발 B["jul.range"]m 안 사람들이 모여
  암줄(동쪽)·수줄(서쪽) 두 편으로 나뉘어 당긴다. B["jul.min"]명 넘게 모여야 한다. 철마다 한 번.
- 편의 힘 = 사람마다 (기력/100 + 체력/200) 의 합 × 흥(B["jul.luck"] 안팎 운). 세 판 두 번 이긴 편이 이긴다.
  다 같이 기력 B["jul.tired"]을 쓰고 기뻐한다. 마을 사람들 사이 정이 쌓인다(주민 helped +1).
- 내 편이 이기면 "올해는 풍년"이라 그 해 남은 동안 내 밭 거두는 양이 B["jul.harvest"]배 (farming harvest → jul_yield).
- 동아줄은 B["jul.break"] 확률로 끊어진다 (끊어진 줄은 밧줄 1로 돌아온다).
- 기록: jul_plays, jul_wins, jul_best(가장 많이 모인 수), jul_year(풍년 든 해), jul_season.
"""
import math

from ..config import B
from ..terrain import dist
from .jwibul import YEAR

ROPE = "동아줄"


class JuldarigiSystem:
    COMMANDS = {
        "juldarigi": ("_cmd_juldarigi", True),
    }

    def jul_bumper(self, p):
        return getattr(p, "jul_year", -1) == (self.day_no - 1) // YEAR

    def jul_yield(self, p, s, n):
        """harvest 가 부른다: 줄다리기에서 이긴 해면 더 거둔다."""
        if not self.jul_bumper(p):
            return n, ""
        return max(n + 1, round(n * B["jul.harvest"])), " 줄다리기에서 이긴 해라 풍년이 들었다!"

    def _cmd_juldarigi(self, p, msg):
        if not p.has(ROPE):
            return p.say("굵은 동아줄이 있어야 한다. 밧줄 셋을 꼬자.")
        v = self.villages.get(getattr(p, "village", None))
        if not v:
            return p.say("줄다리기는 마을 깃발 앞에서 한다. 마을부터.")
        if dist(p.x, p.y, v["x"], v["y"]) > B["jul.reach"]:
            return p.say(f"마을 깃발 곁({int(B['jul.reach'])}m 안)에서 줄을 펼치자.")
        if getattr(p, "jul_season", -1) == self.season_index():
            return p.say("이번 철 줄다리기는 이미 했다. 다음 철에 또.")
        crowd = [o for o in self.people.values() if o.active and not o.downed and o.alive
                 and dist(o.x, o.y, v["x"], v["y"]) < B["jul.range"]]
        if p not in crowd:
            crowd.append(p)
        if len(crowd) < B["jul.min"]:
            return p.say(f"당길 사람이 모자란다 ({len(crowd)}/{int(B['jul.min'])}명). 이웃이 모일 때 하자.")
        crowd.sort(key=lambda o: o.id)
        mine = [o for i, o in enumerate(crowd) if (i % 2) == (crowd.index(p) % 2)]
        other = [o for o in crowd if o not in mine]
        pow_ = lambda team: sum(o.stamina / 100.0 + o.hp / 200.0 for o in team)
        wins = [0, 0]
        rounds = []
        while max(wins) < 2:
            a = pow_(mine) * self.rng.uniform(1 - B["jul.luck"], 1 + B["jul.luck"])
            b = pow_(other) * self.rng.uniform(1 - B["jul.luck"], 1 + B["jul.luck"])
            k = 0 if a >= b else 1
            wins[k] += 1
            rounds.append("이김" if k == 0 else "짐")
        won = wins[0] == 2
        p.jul_season = self.season_index()
        for o in crowd:
            o.stamina = max(0.0, o.stamina - B["jul.tired"])
            o.joy = max(getattr(o, "joy", 0.0), B["yut.joy"])
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.bot.chat_maybe("jul", 40)
        p.jul_plays = getattr(p, "jul_plays", 0) + 1
        p.jul_best = max(getattr(p, "jul_best", 0), len(crowd))
        self.broadcast("", "fx", v["x"], v["y"], 80, fx="jul", x=v["x"], y=v["y"], n=len(crowd), win=1 if won else 0)
        self.broadcast(f"마을 깃발 앞에서 {len(crowd)}명이 줄다리기를 한다! 영차! 영차!", "info", v["x"], v["y"], 80)
        tail = ""
        if self.rng.random() < B["jul.break"]:
            p.take(ROPE)
            p.add("밧줄", 1)
            tail = " 마지막에 동아줄이 뚝 끊어져 다 같이 엉덩방아를 찧었다. 하하!"
        score = "·".join(rounds)
        if won:
            p.jul_wins = getattr(p, "jul_wins", 0) + 1
            p.jul_year = (self.day_no - 1) // YEAR
            for o in mine:
                if o is not p:
                    o.jul_year = p.jul_year
            return p.say(f"영차! 영차! ({score}) 우리 편이 이겼다! 올해는 풍년이 든다고 다들 덩실거린다.{tail}", "good")
        return p.say(f"영차! 영차! ({score}) 아깝게 졌다. 그래도 온 마을이 한바탕 웃었다.{tail}", "info")
