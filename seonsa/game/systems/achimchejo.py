"""아침 체조 (오백마흔한째 장 "아침 체조").

- 동트고 B["chj.morning"]초 안에 하루 한 번 체조를 한다 (chj_do): "국민체조 시~작!"
  고단함(몸살, gwaro.py)이 B["chj.fat"] 가시고 기력이 B["chj.stam"] 찬다. 기쁨 B["chj.joy"]초.
- 곁(B["chj.r"]m)의 깨어 있는 주민들이 따라 한다: 주민마다 그날 처음이면 정 +1, 함께한 사람 수만큼 기쁨이 길다.
- 날마다 이어 하면 연속 일수(chj_streak)가 쌓인다. 하루라도 거르면 처음부터. B["chj.week"]일 이으면 몸이 가벼워져
  (chj_fit) 고단함이 쌓이는 빠르기가 B["chj.fit"]배 (gwaro 의 일하는 고단함) 그리고 마을 연대기에.
- 기록: chj_key(마지막 한 날), chj_n, chj_streak, chj_best, chj_fit, chj_mates.
"""
from ..config import B
from ..core import CYCLE
from ..terrain import dist


class AchimchejoSystem:
    COMMANDS = {"chj_do": ("_cmd_chj_do", True)}

    def _chj_key(self):
        return int(round(self.t / CYCLE))

    def chj_ready(self, p):
        if p.bot or not p.alive or p.downed or self.tod >= B["chj.morning"]:
            return 0
        return 0 if getattr(p, "chj_key", None) == self._chj_key() else 1

    def chj_fat_k(self, p):
        """gwaro: 고단함이 쌓이는 배율"""
        return B["chj.fit"] if getattr(p, "chj_fit", 0) else 1.0

    def _cmd_chj_do(self, p, msg):
        if self.tod >= B["chj.morning"]:
            return p.say("체조는 아침에. 내일 동틀 녘에 하자.", "info") or True
        key = self._chj_key()
        if getattr(p, "chj_key", None) == key:
            return p.say("오늘 아침 체조는 벌써 했다.", "info") or True
        last = getattr(p, "chj_key", None)
        p.chj_streak = getattr(p, "chj_streak", 0) + 1 if last == key - 1 else 1
        p.chj_best = max(getattr(p, "chj_best", 0), p.chj_streak)
        p.chj_key = key
        p.chj_n = getattr(p, "chj_n", 0) + 1
        f = getattr(p, "fatigue", 0.0)
        if hasattr(self, "_mom_set"):
            self._mom_set(p, f - B["chj.fat"])
        else:
            p.fatigue = max(0.0, f - B["chj.fat"])
        p.stamina = min(100.0, p.stamina + B["chj.stam"])
        mates = []
        for o in self.people.values():
            if o is p or not o.alive or o.downed or not o.active or dist(o.x, o.y, p.x, p.y) > B["chj.r"]:
                continue
            mates.append(o.name)
            if o.bot and o.id in p.known:
                seen = o.bot.__dict__.setdefault("_chj_seen", {})
                if seen.get(p.id) != key:
                    seen[p.id] = key
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            o.joy = max(getattr(o, "joy", 0.0), B["chj.joy"])
        p.chj_mates = getattr(p, "chj_mates", 0) + len(mates)
        p.joy = max(getattr(p, "joy", 0.0), B["chj.joy"] * (1 + 0.5 * min(len(mates), 4)))
        line = "\"국민체조 시~작!\" 팔 돌리고, 허리 숙이고, 숨 크게 들이쉬고… 몸이 개운하다."
        if mates:
            line += f" {', '.join(mates[:3])}이(가) 따라 하며 낄낄 웃는다."
        line += f" (연속 {p.chj_streak}일)"
        if p.chj_streak >= B["chj.week"] and not getattr(p, "chj_fit", 0):
            p.chj_fit = 1
            line += " 아침마다 한 보람이 있다. 몸이 한결 가볍다! (쉬 지치지 않는다)"
            if hasattr(self, "chr_add"):
                self.chr_add(f"{p.name}이(가) {int(B['chj.week'])}일 내리 아침 체조를 했다. 마을 아침이 시끌벅적하다.")
        p.say(line, "good")
        return True

    def chj_view(self, p):
        if p.bot:
            return None
        return [self.chj_ready(p), getattr(p, "chj_streak", 0), 1 if getattr(p, "chj_fit", 0) else 0]
