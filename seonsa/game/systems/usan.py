"""지우산 (사백아흔여섯째 장 "우산").

- 대나무 살에 한지를 바르고 들기름을 먹인 기름종이 우산 (지우산). 지니고 있으면 비·소나기에 젖는 몫이 B["us.dry"]배.
  - 폭풍(storm)엔 바람에 자꾸 뒤집혀 B["us.storm_dry"]배밖에 못 막고, 분마다 B["us.flip"] 확률로 살이 부러져 닳는다.
  - 비를 맞을 때 분마다 B["us.wear"]씩 닳는다 (us_left, 처음 B["us.life"]). 다 닳으면 찢어진다.
- 우산 같이 쓰기: 비 올 때 곁(B["us.share"]m) 사람도 같이 덜 젖는다 (us_wet 은 곁의 우산도 본다).
  - 아는 주민에게 "같이 쓰자" (us_walk{id}) 하면 B["us.time"]초 동안 곁에 붙어 같이 걷는다 (listen_to + gather_until).
  - 둘이 한 우산 아래 B["us.bond_secs"]초를 넘기면 하루 한 번 정이 든다: 주민과 가까워지고 (helped), 기쁨, 외로움이 준다.
- 기록: us_made, us_left, us_secs(우산으로 비를 그은 초), us_shares, us_share_day{봇: 날}.
"""
from ..config import B
from ..terrain import dist, in_wreck

ITEM = "지우산"


class UsanSystem:
    COMMANDS = {"us_walk": ("_cmd_us_walk", True)}

    def us_raining(self):
        return self.weather in ("rain", "storm")

    def us_cover(self, p):
        """p 머리 위에 있는 우산의 주인 (자기 것이 먼저). 없으면 None."""
        if p.has(ITEM):
            return p
        for o in self.people.values():
            if o is not p and o.alive and o.present and o.has(ITEM) and dist(o.x, o.y, p.x, p.y) <= B["us.share"]:
                return o
        return None

    def us_wet(self, p):
        if not self.us_raining() or not self.us_cover(p):
            return 1.0
        return B["us.storm_dry"] if self.weather == "storm" else B["us.dry"]

    def us_made(self, p, name):
        if name == ITEM:
            p.us_made = getattr(p, "us_made", 0) + 1
            p.us_left = float(B["us.life"])
            p.say("대나무 살에 한지를 바르고 들기름을 먹였다. 펴 보니 노란 기름종이에 햇빛이 비친다. 빗소리가 기다려진다.", "good")

    def us_partner(self, p):
        """우산 같이 쓰자고 할 만한 아는 주민 (비 올 때, 우산 있을 때)."""
        if not p.has(ITEM) or not self.us_raining() or getattr(p, "us_with", None):
            return None
        days = getattr(p, "us_share_day", None) or {}
        best, bd = None, 12.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.id not in p.known or o.has(ITEM):
                continue
            if days.get(str(o.id)) == self.day_no:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_us_walk(self, p, msg):
        if not p.has(ITEM):
            return p.say("우산이 없다.")
        if not self.us_raining():
            return p.say("비가 안 온다. 우산은 접어 두자.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > 6.0:
            return p.say("같이 쓸 이웃이 곁에 없다.")
        o.bot.listen_to = p.id
        p.gather_until = self.t + B["us.time"]
        p.gather_at = None
        p.us_with = {"bot": o.id, "secs": 0.0, "until": self.t + B["us.time"]}
        p.say(f"{o.name}에게 우산을 기울였다. \"같이 써요.\" {o.name}이(가) 어깨를 붙이고 들어온다.", "good")
        return True

    def _step_usan(self, dt):
        self._us_acc = getattr(self, "_us_acc", 0.0) + dt
        if self._us_acc < 2.0:
            return
        step, self._us_acc = self._us_acc, 0.0
        rain = self.us_raining()
        mins = step / 60.0
        for p in self.people.values():
            if not p.alive or not p.present or p.bot:
                continue
            uw = getattr(p, "us_with", None)
            if uw:
                o = self.people.get(uw["bot"])
                if not rain or self.t >= uw["until"] or not o or not o.alive or not p.has(ITEM):
                    p.us_with = None
                    if o and o.bot and getattr(o.bot, "listen_to", None) == p.id:
                        o.bot.listen_to = None
                    p.gather_until = 0
                elif dist(o.x, o.y, p.x, p.y) <= B["us.share"]:
                    uw["secs"] += step
                    days = dict(getattr(p, "us_share_day", None) or {})
                    if uw["secs"] >= B["us.bond_secs"] and days.get(str(o.id)) != self.day_no:
                        days[str(o.id)] = self.day_no
                        p.us_share_day = days
                        p.us_shares = getattr(p, "us_shares", 0) + 1
                        if isinstance(getattr(o.bot, "helped", None), dict):
                            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                        p.joy = max(getattr(p, "joy", 0.0), B["us.joy"])
                        if hasattr(self, "lonely_ease"):
                            self.lonely_ease(p, B["us.lonely"])
                        p.say(f"한 우산 아래 {o.name}와(과) 빗소리를 들으며 걸었다. 바깥쪽 어깨는 둘 다 젖었지만 자꾸 웃음이 난다.", "good")
            if not rain or not p.has(ITEM) or self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y):
                continue
            p.us_secs = getattr(p, "us_secs", 0.0) + step
            left = getattr(p, "us_left", None)
            if left is None:
                left = float(B["us.life"])
            left -= B["us.wear"] * mins
            if self.weather == "storm" and self.rng.random() < B["us.flip"] * mins:
                left -= B["us.life"] * 0.25
                p.say("돌풍에 우산이 확 뒤집혔다! 살 하나가 부러졌다.", "warn")
            if left <= 0:
                p.take(ITEM, 1)
                p.us_left = float(B["us.life"]) if p.has(ITEM) else 0.0
                p.say("기름종이가 다 해져 우산이 찢어졌다. 새로 하나 만들어야겠다.", "warn")
            else:
                p.us_left = left
