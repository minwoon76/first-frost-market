"""팔씨름 (사백아흔한째 장 "팔씨름").

- 아는 주민 곁(B["arm.reach"]m)에서 팔씨름을 청한다 (arm_open{id}). 한 주민과 하루 B["arm.daily"]판.
- 손을 맞잡으면 가운데(0)에서 시작해 ±B["arm.win"]에 닿으면 끝난다. B["arm.time"]초가 지나면 비긴다.
  - "힘 주기"(arm_push)를 누를 때마다 B["arm.push"]만큼 넘긴다 (한 번 누를 때 기력 B["arm.stam"]). 기력이 바닥나면 힘이 안 들어간다.
    너무 빨리 누르면(B["arm.gap"]초 안) 헛힘이다.
  - 주민은 초마다 B["arm.bot"]만큼(그날 기운에 따라 들쭉날쭉) 넘겨 온다. 체육교사는 힘이 B["arm.pe"]배.
- 이기면 조가비 B["arm.prize"]와 기쁨, 주민은 "한 판 더!" 지면 팔이 얼얼하다. 이기든 지든 주민과 가까워진다 (helped).
- 기록: arm(지금 판), arm_day{봇: [날, 판 수]}, arm_plays, arm_wins, arm_best_streak, arm_streak.
"""
from ..config import B
from ..terrain import dist


class PalssireumSystem:
    COMMANDS = {"arm_open": ("_cmd_arm_open", True), "arm_push": ("_cmd_arm_push", True)}

    def arm_view(self, p):
        a = getattr(p, "arm", None)
        if not a:
            return None
        return [a["bot"], a["bname"], round(a["pos"], 1), max(0, int(a["until"] - self.t))]

    def arm_can(self, p):
        """팔씨름 청할 만한 곁의 아는 주민 id."""
        if getattr(p, "arm", None):
            return None
        days = getattr(p, "arm_day", None) or {}
        best, bd = None, 30.0   # 찾는 거리 (청하는 건 arm.reach 안에서)
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d0 = days.get(str(o.id))
            if d0 and d0[0] == self.day_no and d0[1] >= B["arm.daily"]:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_arm_open(self, p, msg):
        if getattr(p, "arm", None):
            return p.say("벌써 손을 맞잡고 있다.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > B["arm.reach"]:
            return p.say("팔씨름할 이웃이 곁에 없다.")
        days = dict(getattr(p, "arm_day", None) or {})
        d0 = days.get(str(o.id))
        n = d0[1] if d0 and d0[0] == self.day_no else 0
        if n >= B["arm.daily"]:
            return p.say(f"{o.name}: \"팔 빠지겠다. 내일 또 하자.\"")
        days[str(o.id)] = [self.day_no, n + 1]
        p.arm_day = days
        p.arm = {"bot": o.id, "bname": o.name, "pos": 0.0, "until": self.t + B["arm.time"], "last": 0.0,
                 "mood": 0.7 + self.rng.random() * 0.6}
        p.arm_plays = getattr(p, "arm_plays", 0) + 1
        p.action = None
        p.say(f"{o.name}와(과) 손을 맞잡았다. \"하나, 둘, 셋!\" — 힘 주기를 마구 누르자!", "info")
        self.broadcast(f"{p.name}과(와) {o.name}이(가) 팔씨름을 한다!", "info", p.x, p.y, 20)
        return True

    def _cmd_arm_push(self, p, msg):
        a = getattr(p, "arm", None)
        if not a:
            return False
        if self.t - a.get("last", 0.0) < B["arm.gap"]:
            return False
        a["last"] = self.t
        power = B["arm.push"] * (B["arm.pe"] if p.job == "체육교사" else 1.0) * self.cbg_arm(p)   # 철봉 힘 (cheolbong.py)
        if p.stamina < B["arm.stam"]:
            power *= 0.25
        else:
            p.stamina = max(0.0, p.stamina - B["arm.stam"])
        a["pos"] += power
        self._arm_check(p)
        return True

    def _arm_check(self, p):
        a = p.arm
        o = self.people.get(a["bot"])
        if a["pos"] >= B["arm.win"]:
            p.arm = None
            p.arm_wins = getattr(p, "arm_wins", 0) + 1
            p.arm_streak = getattr(p, "arm_streak", 0) + 1
            p.arm_best_streak = max(getattr(p, "arm_best_streak", 0), p.arm_streak)
            n = int(B["arm.prize"])
            if n > 0:
                p.inv["조가비"] = p.inv.get("조가비", 0) + n
            p.joy = max(getattr(p, "joy", 0.0), B["arm.joy"])
            self._arm_thanks(p, o)
            p.say(f"쾅! {a['bname']}의 손등이 바닥에 닿았다. 이겼다! (조가비 {n}) {a['bname']}: \"한 판 더!\"", "good")
            self.broadcast(f"{p.name}이(가) 팔씨름에서 {a['bname']}을(를) 이겼다!", "info", p.x, p.y, 20)
        elif a["pos"] <= -B["arm.win"]:
            p.arm = None
            p.arm_streak = 0
            self._arm_thanks(p, o)
            p.say(f"끄응... 내 손등이 바닥에 닿았다. 졌다. 팔이 얼얼하다. {a['bname']}: \"다음엔 밥 많이 먹고 와!\"", "info")

    def _arm_thanks(self, p, o):
        if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1

    def _step_palssireum(self, dt):
        for p in self.people.values():
            a = getattr(p, "arm", None)
            if not a:
                continue
            o = self.people.get(a["bot"])
            if not p.alive or not o or not o.alive or dist(o.x, o.y, p.x, p.y) > B["arm.reach"] + 3:
                p.arm = None
                p.say("팔씨름이 흐지부지 끝났다.", "info")
                continue
            if self.t >= a["until"]:
                p.arm = None
                p.say(f"{a['bname']}와(과) 팽팽하게 맞서다 둘 다 손을 놓았다. 비겼다! 서로 웃었다.", "good")
                self._arm_thanks(p, o)
                continue
            a["pos"] -= B["arm.bot"] * a["mood"] * dt * (0.6 + self.rng.random() * 0.8)
            self._arm_check(p)
