"""약손 (오백일곱째 장 "약손").

- "엄마 손은 약손, ○○ 배는 똥배." 배탈 난 사람(이웃이든 접속자든) 곁(B["yks.r"]m)에서 배를 살살 문질러 준다 (yks_give{id}):
  남은 앓을 때가 B["yks.cut"]만큼 줄고, 둘 다 마음이 놓인다 (기쁨 B["yks.joy"]). 주민이면 정 B["yks.bond"].
  한 사람에게 B["yks.gap"]초에 한 번.
- 내가 배탈이 나면 곁의 아는 주민에게 문질러 달라고 할 수 있다 (yks_ask{id}). 같은 사이를 두고 한 번.
- 기록: yks_gives(문질러 준 번), yks_got(받은 번), yks_at(마지막으로 문질린 때, 저장 안 함).
"""
from ..config import B
from ..terrain import dist


class YaksonSystem:
    COMMANDS = {"yks_give": ("_cmd_yks_give", True), "yks_ask": ("_cmd_yks_ask", True)}

    def _yks_ok(self, o):
        return o.alive and not o.downed and getattr(o, "ill", "") == "배탈" and self.t - getattr(o, "yks_at", -1e9) >= B["yks.gap"]

    def yks_to(self, p):
        """문질러 줄 수 있는 가장 가까운 배탈 난 사람 id."""
        if p.bot or not p.alive or p.downed:
            return None
        best, bd = None, B["yks.r"] * 3
        for o in self.people.values():
            if o is p or not o.active or not self._yks_ok(o):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def yks_ask_to(self, p):
        if p.bot or not self._yks_ok(p):
            return None
        best, bd = None, B["yks.r"] * 3
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known or getattr(o, "ill", ""):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _yks_rub(self, giver, o):
        o.ill_t = getattr(o, "ill_t", 0.0) * (1 - B["yks.cut"])
        o.yks_at = self.t
        for q in (giver, o):
            q.joy = max(getattr(q, "joy", 0.0), B["yks.joy"])

    def _cmd_yks_give(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or o is p or not self._yks_ok(o):
            return p.say("문질러 줄 배탈 난 사람이 없다.")
        if dist(o.x, o.y, p.x, p.y) > B["yks.r"]:
            return p.say("조금 더 가까이 가야 배를 문질러 줄 수 있다.")
        self._yks_rub(p, o)
        p.yks_gives = getattr(p, "yks_gives", 0) + 1
        if o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["yks.bond"])
        p.say(f"\"엄마 손은 약손, {o.name} 배는 똥배~\" 따뜻한 손으로 {o.name}의 배를 살살 문질러 줬다. 찡그렸던 얼굴이 풀린다.", "good")
        if not o.bot:
            o.say(f"{p.name}이(가) \"엄마 손은 약손~\" 하며 배를 문질러 준다. 꾸룩대던 배가 한결 편하다.", "good")
        else:
            p.say(f"{o.name}: \"어릴 적 엄마 생각이 나네… 고마워.\"", "info")
        return True

    def _cmd_yks_ask(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not self._yks_ok(p):
            return p.say("배가 아프지 않다.")
        if not o or not o.bot or o.id not in p.known or getattr(o, "ill", "") or dist(o.x, o.y, p.x, p.y) > B["yks.r"]:
            return p.say("배를 문질러 줄 이웃이 곁에 없다.")
        self._yks_rub(o, p)
        p.yks_got = getattr(p, "yks_got", 0) + 1
        p.say(f"{o.name}: \"어디 보자, 엄마 손은 약손~ {p.name} 배는 똥배~\" 투박한 손이 배를 살살 돈다. 꾸룩대던 배가 한결 편하다.", "good")
        return True
