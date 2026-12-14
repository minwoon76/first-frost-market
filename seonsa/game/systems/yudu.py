"""유두 (칠백열아흐레째 장 "유두").

- 여름 B["ydu.day"]일째는 유두날 (流頭). 낮에 맑은 강물(강둑 B["ydu.bank"]m 안이나 물속)에 머리를 감으면(ydu_wash, 해마다 한 번)
  궂은 것이 씻겨 내려간다: 더위가 싹 가시고, 그해 여름이 끝날 때까지 땡볕 더위가 B["ydu.cool"]배로 덜 쌓인다 (heat → ydu_heat).
- 머리를 감기 시작하면 B["ydu.call"]m 안 이웃(봇)이 강가로 모여든다 (listen_to·gather_until, B["ydu.len"]초).
  곁(B["ydu.with"]m)에 온 이웃은 함께 머리를 감고 기뻐하며 고마워한다 (_step_yudu, 이웃마다 한 번). 함께 감으면 외로움도 가신다.
- 유두면(레시피: 가루): 유둣날 밀국수. 먹을거리.
- 기록: ydu_washes, ydu_with, ydu_year(감은 해).
"""
from ..config import B
from ..terrain import CAMP, CYCLE, dist, river_w, river_x


class YuduSystem:
    COMMANDS = {"ydu_wash": ("_cmd_ydu_wash", True)}

    def _ydu_year(self):
        return (self.day_no - 1) // 24

    def ydu_today(self):
        return self.season == "여름" and self.season_day()[0] == int(B["ydu.day"])

    def _ydu_bank(self, x, y):
        return abs(x - river_x(y)) - river_w(y) / 2

    def _cmd_ydu_wash(self, p, msg):
        if not self.ydu_today():
            return p.say(f"머리 감는 유두날은 여름 {int(B['ydu.day'])}일째다.") or True
        if self.dark >= 0.15:
            return p.say("물이 어둡다. 유두 머리 감기는 해 있을 때 한다.") or True
        if getattr(p, "ydu_year", None) == self._ydu_year():
            return p.say("올해 유두 머리는 벌써 감았다.") or True
        if self._ydu_bank(p.x, p.y) > B["ydu.bank"]:
            return p.say("맑은 강물 곁으로 가자.") or True
        p.ydu_year = self._ydu_year()
        p.ydu_washes = getattr(p, "ydu_washes", 0) + 1
        summer_end = (self._ydu_year() * 24 + 6) * CYCLE
        p.ydu_until = max(self.t, summer_end)
        p.heat = 0.0
        p.joy = max(getattr(p, "joy", 0.0), B["ydu.joy"])
        p.gather_until, p.gather_at = self.t + B["ydu.len"], (p.x, p.y)
        p._ydu_washed = set()
        for o in self.people.values():
            if o is not p and o.bot and o.alive and o.active and dist(o.x, o.y, p.x, p.y) <= B["ydu.call"]:
                o.bot.listen_to = p.id
        p.say("유두날, 맑은 강물에 머리를 풀어 감았다. 궂은 것이 물살에 씻겨 흘러간다. 정수리까지 시원하다! 올여름은 더위를 덜 타겠다.", "good")
        return True

    def _step_yudu(self, dt):
        for p in self.people.values():
            if p.bot or self.t >= getattr(p, "gather_until", 0.0) or getattr(p, "ydu_year", None) != self._ydu_year() or not self.ydu_today():
                continue
            done = getattr(p, "_ydu_washed", None)
            if done is None:
                continue
            for o in self.people.values():
                if not o.bot or not o.alive or o.id in done or dist(o.x, o.y, p.x, p.y) > B["ydu.with"]:
                    continue
                done.add(o.id)
                p.ydu_with = getattr(p, "ydu_with", 0) + 1
                o.joy = max(getattr(o, "joy", 0.0), B["ydu.joy"])
                o.bot.on_helped_fire(p)
                if hasattr(p, "lonely"):
                    p.lonely = max(0.0, getattr(p, "lonely", 0.0) - B["ydu.lonely"])
                p.say(f"{self.label_for(p, o)}도 곁에 쪼그려 앉아 머리를 감는다. 물을 끼얹으며 깔깔 웃었다.", "good")

    def ydu_heat(self, p):
        """heat: 유두 머리 감기."""
        return B["ydu.cool"] if self.t < getattr(p, "ydu_until", 0.0) else 1.0

    def ydu_view(self, p):
        """유두날이면 [감았나, 강둑 점 x, y (내 쪽, 내 높이), 함께 감는 남은 초]."""
        if p.bot or not self.ydu_today():
            return None
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        y = p.y
        x = river_x(y) + side * (river_w(y) / 2 + 1.0)
        washed = getattr(p, "ydu_year", None) == self._ydu_year()
        left = max(0.0, getattr(p, "gather_until", 0.0) - self.t) if washed and getattr(p, "_ydu_washed", None) is not None else 0.0
        return [1 if washed else 0, round(x, 1), round(y, 1), round(left, 1)]
