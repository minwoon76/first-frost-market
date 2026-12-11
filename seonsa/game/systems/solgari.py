"""솔가리 (이백아흔여섯째 장 "솔가리").

- 소나무(is_pine) 밑에 수북이 떨어진 마른 솔잎을 손으로 긁어모은다 (명령 sg_rake{id}, 행동 B["sg.time"]초).
  솔가리 B["sg.n"]줌. 한 나무에서 하루 한 번. 비 오는 동안엔 젖어서 못 긁는다.
- 솔가리는 불쏘시개다 (마른풀·솔방울처럼, solbang.pine_tinder). 부싯돌·활비비 불이 붙을 확률이 B["sg.light"]배 (많아야 0.95).
  불이 붙으면 솔가리 한 줌을 쓴다 (솔방울 다음, 마른풀보다 먼저).
- 겨울 들판의 풀은 눈에 묻혀 마른풀을 뜯기 어렵지만 소나무 밑 솔가리는 늘 있다 (run34 210일째: 부싯돌을 들고 불쏘시개가 없어 얼어 죽음).
- 기록: sg_raked(긁은 줌 수), sg_lit(솔가리로 붙인 불).
"""
from ..config import B
from ..terrain import dist
from .solbang import is_pine

NEEDLES = "솔가리"


class SolgariSystem:
    COMMANDS = {"sg_rake": ("_cmd_sg_rake", True)}

    def sg_ok_tree(self, r):
        day = (getattr(self, "_sg_day", None) or {}).get(r.id)
        return is_pine(r) and day != self.day_no

    def _cmd_sg_rake(self, p, msg):
        r = self.res.get(msg.get("id"))
        if not r or not is_pine(r) or dist(p.x, p.y, r.x, r.y) > 2.8:
            return p.say("소나무 밑에서 긁는다.")
        if self.weather in ("rain", "storm"):
            return p.say("솔가리가 비에 젖었다. 그치고 마르면 긁자.")
        if not self.sg_ok_tree(r):
            return p.say("이 나무 밑은 오늘 다 긁었다. 다른 소나무로 가자.")
        self._set_action(p, "solgari", B["sg.time"], {"id": r.id})
        return True

    def _finish_solgari(self, p, a):
        r = self.res.get(a.get("id"))
        if not r or not self.sg_ok_tree(r):
            return False
        n = p.add(NEEDLES, int(B["sg.n"]))
        if n <= 0:
            return p.say("가방이 꽉 찼다.")
        if not hasattr(self, "_sg_day") or self._sg_day is None:
            self._sg_day = {}
        self._sg_day[r.id] = self.day_no
        first = not getattr(p, "sg_raked", 0)
        p.sg_raked = getattr(p, "sg_raked", 0) + n
        p.out.append({"k": "got", "m": f"+솔가리 {n}", "item": NEEDLES})
        if first:
            p.say("소나무 밑 갈색 솔가리를 두 손으로 긁어모았다. 바싹 말라 불똥만 닿아도 화르르 붙겠다.", "good")
        return True

    def sg_use(self, p):
        """불이 붙을 때 솔가리를 쓴다 (solbang.pine_use가 부른다). 썼으면 참."""
        if p.take(NEEDLES):
            p.sg_lit = getattr(p, "sg_lit", 0) + 1
            if p.sg_lit == 1:
                p.say("솔가리에 불똥이 닿자 타닥타닥 솔향을 내며 단숨에 타올랐다.", "good")
            return True
        return False
