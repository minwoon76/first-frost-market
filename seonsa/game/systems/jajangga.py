"""자장가 (사백여든여덟째 장 "자장가").

- 밤(어둠 B["lull.dark"] 넘게)에 잠든 이웃(주민은 깨어 있어도 꾸벅꾸벅 졸며 단잠 동안 밤길에 나서지 않는다) 곁(B["lull.r"]m)에서 자장가를 불러 준다 (lull_sing). 한 번 부르면 B["lull.rest"]초 쉰다.
  - 곁에 잠든 이마다 B["lull.dur"]초(부른 솜씨만큼 더 길게) 단잠: 잠이 B["lull.sleep"]배 깊다 (sleep.lull_rest).
    → 고단함이 더 풀리고, 기력·체력이 더 돈다.
  - 사람은 깨어나면 누가 불러 준 자장가인지 안다. 주민은 고마워한다 (helped).
- 부른 사람은 작은 기쁨 B["lull.joy"]초, 솜씨(lull_skill)가 조금씩 는다 (0~1, 단잠이 최대 두 배 길어진다).
- 엄마가 불러 주던 노래를, 이제 내가 부른다.
- 기록: lull_sung(들려준 수), lull_heard, lull_skill, lull_until, lull_by.
"""
from ..config import B
from ..terrain import dist


class JajanggaSystem:
    COMMANDS = {"lull_sing": ("_cmd_lull_sing", True)}

    def _lull_sleepers(self, p):
        return [o for o in self.people.values() if o is not p and o.alive and dist(o.x, o.y, p.x, p.y) <= B["lull.r"]
                and ((o.action and o.action.get("kind") == "sleep") or (o.bot and o.active and not o.downed and self.t >= getattr(o, "lull_until", 0.0)))]   # 주민은 깨어 있어도 꾸벅꾸벅 (밤길에 나서지 않는다)

    def lull_ready(self, p):
        """잠든 이웃 수 (부를 수 없으면 0)."""
        if self.dark < B["lull.dark"] or self.t < getattr(p, "lull_rest_until", 0.0) or (p.action and p.action.get("kind") == "sleep"):
            return 0
        return len(self._lull_sleepers(p))

    def lull_rest(self, p):
        """sleep: 자장가를 들으며 자면 더 깊이 잔다."""
        return B["lull.sleep"] if self.t < getattr(p, "lull_until", 0.0) else 1.0

    def _cmd_lull_sing(self, p, msg):
        if self.dark < B["lull.dark"]:
            return p.say("자장가는 밤에 부르는 노래다.")
        if self.t < getattr(p, "lull_rest_until", 0.0):
            return p.say("목이 잠겼다. 조금 쉬었다 다시 부르자.")
        near = self._lull_sleepers(p)
        if not near:
            return p.say("곁에 잠든 이가 없다.")
        skill = min(1.0, getattr(p, "lull_skill", 0.0))
        dur = B["lull.dur"] * (1.0 + skill)
        for o in near:
            o.lull_until = max(getattr(o, "lull_until", 0.0), self.t + dur)
            o.lull_by = p.name
            o.lull_heard = getattr(o, "lull_heard", 0) + 1
            if o.bot and isinstance(getattr(o.bot, "helped", None), dict):
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.lull_sung = getattr(p, "lull_sung", 0) + len(near)
        p.lull_skill = min(1.0, skill + B["lull.learn"])
        p.lull_rest_until = self.t + B["lull.rest"]
        p.joy = max(getattr(p, "joy", 0.0), B["lull.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, 5)
        names = ", ".join(o.name for o in near[:3]) + (" 들" if len(near) > 3 else "")
        p.say(f"자장자장 우리 이웃... 나직이 자장가를 불렀다. {names}의 숨소리가 고르게 깊어진다.", "good")
        self.broadcast(f"{p.name}의 나직한 자장가가 밤바람에 실려 온다.", "info", p.x, p.y, 25)
        return True

    def _step_jajangga(self, dt):
        self._lull_acc = getattr(self, "_lull_acc", 0.0) + dt
        if self._lull_acc < 3.0:
            return
        self._lull_acc = 0.0
        for p in self.people.values():
            by = getattr(p, "lull_by", None)
            if not by or p.bot:
                continue
            if p.action and p.action.get("kind") == "sleep":
                continue
            p.lull_by = None
            if p.alive:
                p.say(f"간밤에 {by}이(가) 불러 준 자장가에 곤히 잤다. 몸이 가뿐하다.", "good")
