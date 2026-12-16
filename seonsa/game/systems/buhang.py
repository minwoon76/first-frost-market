"""부항 (팔백마흔한째 장 "부항").

- 부항단지(레시피, 진흙 2 + 장작 1, 불에 굽기 → 3): 아가리가 둥근 작은 단지.
- 고단함(gwaro.py p.fatigue)이 B["bhg.from"] 넘게 쌓였을 때, 타는 불 곁(B["bhg.fire_r"]m)에서 부항 뜨기(bhg_cup, 단지 2개 넘게):
  단지 안을 불로 달궈 살갗에 붙이면 쑥 빨려 든다. 하루 한 번.
  · 곁(B["bhg.help_r"]m)에 이웃이 있으면 등에 줄줄이 떠 준다 → 고단함 -B["bhg.ease"].
  · 혼자면 손 닿는 종아리에만 → 그 반.
  · 몸살(mom_on)이었으면 고단함이 B["mom.ok"] 아래로 내려가면 낫는다 (gwaro step 이 본다).
  · 단지마다 B["bhg.break"] 확률로 금이 가 깨진다.
- 뜬 자리엔 하루(B["bhg.mark"]초) 동안 둥근 자국이 남는다 (p.bhg_mark). 이웃이 처음 보면 "등에 웬 동그라미가 줄줄이?" 하고 묻는다.
- 기록: bhg_n, bhg_helped, bhg_broke, bhg_seen.
"""
import random

from ..config import B
from ..terrain import dist

CUP = "부항단지"


class BuhangSystem:
    COMMANDS = {"bhg_cup": ("_cmd_bhg_cup", True)}

    def _bhg_rng(self):
        r = getattr(self, "_bhg_r", None)
        if r is None:
            r = self._bhg_r = random.Random(841)
        return r

    def _bhg_fire(self, p):
        r = B["bhg.fire_r"]
        return any(f.lit and dist(f.x, f.y, p.x, p.y) <= r for f in self.fires.values())

    def _bhg_helper(self, p):
        r = B["bhg.help_r"]
        best = None
        for o in self.people.values():
            if o is p or not o.alive or o.downed or getattr(o, "waiting_train", False):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _cmd_bhg_cup(self, p, msg):
        if p.inv.get(CUP, 0) < 2:
            return p.say("부항단지가 둘은 있어야 한다. 진흙을 빚어 굽자.") or True
        if getattr(p, "bhg_day", -1) == self.day_no:
            return p.say("오늘은 벌써 부항을 떴다. 자국이 가라앉고 내일 또.") or True
        fat = getattr(p, "fatigue", 0.0)
        if fat < B["bhg.from"]:
            return p.say("몸이 아직 개운하다. 괜히 뜨면 멍만 든다.") or True
        if not self._bhg_fire(p):
            return p.say("단지 안을 불로 달궈야 붙는다. 타는 불 곁에서 뜨자.") or True
        mate = self._bhg_helper(p)
        ease = B["bhg.ease"] * (1.0 if mate else 0.5)
        p.fatigue = max(0.0, fat - ease)
        p.bhg_day = self.day_no
        p.bhg_n = getattr(p, "bhg_n", 0) + 1
        p.bhg_mark = self.t + B["bhg.mark"]
        p.bhg_back = 1 if mate else 0
        broke = 0
        for _ in range(p.inv.get(CUP, 0)):
            if self._bhg_rng().random() < B["bhg.break"]:
                broke += 1
        if broke:
            p.take(CUP, broke)
            p.bhg_broke = getattr(p, "bhg_broke", 0) + broke
        tail = f" 단지 {broke}개는 쩍 금이 갔다." if broke else ""
        if mate:
            p.bhg_helped = getattr(p, "bhg_helped", 0) + 1
            who = self.label_for(p, mate)
            p.say(f"{who}이(가) 단지 안을 불로 훅 달궈 등에 줄줄이 붙여 준다. 쭈욱— 살이 빨려 올라간다. 아이고 시원하다! 뭉친 어깨가 풀린다.{tail}", "good")
            if not mate.bot:
                mate.say(f"{self.label_for(mate, p)}의 등에 부항을 떠 주었다. 둥근 자국이 줄줄이.", "info")
        else:
            p.say(f"등엔 손이 안 닿아 종아리에만 단지 둘을 붙였다. 쭈욱— 그래도 좀 낫다. 다음엔 이웃에게 등을 떠 달라고 하자.{tail}", "info")
        return True

    def _step_buhang(self, dt):
        self._bhg_acc = getattr(self, "_bhg_acc", 0.0) + dt
        if self._bhg_acc < 3.0:
            return
        self._bhg_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or getattr(p, "bhg_mark", 0.0) <= self.t or not getattr(p, "bhg_back", 0) or getattr(p, "bhg_seen_t", 0.0) == p.bhg_mark:
                continue
            for o in self.people.values():
                if o.bot and o.alive and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["bhg.see_r"] \
                        and getattr(o, "_bhg_saw", None) != p.bhg_mark and self._bhg_helper(p) is not o:
                    o._bhg_saw = p.bhg_mark
                    p.bhg_seen_t = p.bhg_mark
                    p.bhg_seen = getattr(p, "bhg_seen", 0) + 1
                    p.say(f"{self.label_for(p, o)}: \"어머, 등에 웬 동그라미가 줄줄이? 부항 떴구먼! 많이 고단했나 보네.\"", "info")
                    break

    def bhg_view(self, p):
        """[고단함, 단지 수, 곁에 불, 곁에 이웃, 오늘 떴나, 자국 남은 초]"""
        if p is None or p.bot:
            return None
        fat = getattr(p, "fatigue", 0.0)
        mark = max(0, int(getattr(p, "bhg_mark", 0.0) - self.t))
        if fat < B["bhg.from"] and not mark:
            return None
        return [int(fat), p.inv.get(CUP, 0), 1 if self._bhg_fire(p) else 0, 1 if self._bhg_helper(p) else 0,
                1 if getattr(p, "bhg_day", -1) == self.day_no else 0, mark]
