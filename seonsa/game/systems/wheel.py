"""돌림판 (쉰아홉째 장 "돌림판").

- 넓적한 돌을 굴대에 얹은 **돌림판**(Struct "돌림판", place "wheel")을 불 곁에 놓는다.
- 돌림판 곁(B["wheel.reach"] m)에서 토기를 빚으면 손이 빨라지고(B["wheel.speed"] 배 시간)
  한 번에 B["wheel.extra"] 개를 더 빚는다 (crafting 이 wheel_speed·wheel_bonus 를 부른다, 기록 wheel_pots).
- 남는 토기를 이웃에게 건네면 고마워한다 (social._give → pot_gift, 기록 pot_gifts).
"""
from ..config import B
from ..terrain import dist

WHEEL = "돌림판"
POTS = ("토기",)


class WheelSystem:
    def wheel_near(self, p):
        for s in self.structs.values():
            if s.kind == WHEEL and dist(s.x, s.y, p.x, p.y) <= B["wheel.reach"] and self.may_use(p, s):
                return s
        return None

    def wheel_speed(self, p, name):
        return B["wheel.speed"] if name in POTS and self.wheel_near(p) else 1.0

    def wheel_bonus(self, p, name):
        """돌림판에서 더 빚은 수 (가방에 들어간 만큼)."""
        if name not in POTS or not self.wheel_near(p):
            return 0
        got = max(0, p.add(name, int(B["wheel.extra"])))
        p.wheel_pots = getattr(p, "wheel_pots", 0) + 1 + got
        if got and not p.bot:
            p.say(f"돌림판을 발로 돌리며 빚으니 그릇이 반듯하다. 한 번에 {1 + got}개를 빚었다.", "good")
        return got

    def pot_gift(self, p, o, item):
        if item not in POTS:
            return
        p.pot_gifts = getattr(p, "pot_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            o.bot.line("pot")
