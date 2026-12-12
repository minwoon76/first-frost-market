"""길동무 (사백여든일곱째 장 "길동무").

- 낮에 아는 주민 곁(B["gd.reach"]m)에서 "함께 가자"고 청한다 (gd_ask{id}). 한 주민은 하루 한 번.
  - 내가 도운 적이 있는 주민(helped)은 기꺼이 따라나서고, 처음 보는 사이면 B["gd.chance"] 확률로만.
- 길동무는 B["gd.time"]초 동안 내 곁을 따라 걷는다 (bot listen_to + 내 gather_until, 자리는 나).
  - 곁(B["gd.near"]m)에 길동무가 있으면 둘이라도 무리로 친다: 호랑이가 덮치지 못한다 (core.safe_kind, gd_guard).
  - B["gd.chat"]초마다 길 이야기: 작은 기쁨, 외로움이 가신다.
  - 어두워지거나 때가 다하면 "여기서 헤어지자" — 함께 걸은 거리만큼 고마움(helped)이 쌓인다.
- 기록: gd(지금 길동무), gd_day{봇id: 날}, gd_trips, gd_walk.
"""
from ..config import B
from ..terrain import dist


class GildongmuSystem:
    COMMANDS = {"gd_ask": ("_cmd_gd_ask", True), "gd_bye": ("_cmd_gd_bye", True)}

    def gd_guard(self, p):
        """길동무가 곁에 있으면 무리 하나를 더 친다."""
        g = getattr(p, "gd", None)
        if not g:
            return 0
        o = self.people.get(g["bot"])
        return 1 if o and o.alive and dist(o.x, o.y, p.x, p.y) <= B["gd.near"] else 0

    def gd_view(self, p):
        g = getattr(p, "gd", None)
        if not g:
            return None
        return [g["bot"], g["bname"], max(0, int(g["until"] - self.t))]

    def gd_can(self, p):
        """길동무로 청할 만한 곁의 주민 id (없으면 None)."""
        if getattr(p, "gd", None) or self.dark > 0.3:
            return None
        days = getattr(p, "gd_day", None) or {}
        best, bd = None, 25.0
        keep = self.people.get(getattr(p, "_gd_pick", None))
        if keep and keep.bot and keep.alive and keep.active and not keep.downed and days.get(str(keep.id)) != self.day_no and dist(keep.x, keep.y, p.x, p.y) < 40:
            return keep.id   # 한번 고른 이웃을 쫓는다 (가까운 이가 바뀔 때마다 갈팡질팡하지 않게)
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known or days.get(str(o.id)) == self.day_no:   # 아는 이웃만
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        p._gd_pick = best
        return best

    def _cmd_gd_ask(self, p, msg):
        if getattr(p, "gd", None):
            return p.say("벌써 길동무가 있다.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > B["gd.reach"]:
            return p.say("함께 갈 이웃이 곁에 없다.")
        if self.dark > 0.3:
            return p.say(f"{o.name}: \"이 밤에? 날 밝으면 가자.\"")
        days = dict(getattr(p, "gd_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}: \"오늘은 벌써 한 번 다녀왔잖아. 내일 또 가자.\"")
        days[str(o.id)] = self.day_no
        p.gd_day = days
        helped = (o.bot.helped.get(p.id, 0) if isinstance(getattr(o.bot, "helped", None), dict) else 0)
        if helped <= 0 and self.rng.random() >= B["gd.chance"]:
            p.say(f"{o.name}: \"미안, 오늘은 할 일이 많아.\" (도와준 적이 있으면 기꺼이 나설 텐데)", "info")
            return True
        p.gd = {"bot": o.id, "bname": o.name, "until": self.t + B["gd.time"], "x": p.x, "y": p.y, "walk": 0.0, "chat": self.t}
        o.bot.listen_to = p.id
        p.gather_until = self.t + B["gd.time"]
        p.gather_at = None
        p.say(f"{o.name}: \"좋아, 같이 가자. 둘이면 호랑이도 못 덤벼.\" — 길동무가 생겼다.", "good")
        return True

    def _cmd_gd_bye(self, p, msg):
        if not getattr(p, "gd", None):
            return p.say("함께 걷는 이가 없다.")
        self._gd_end(p, "여기서 헤어지자고 했다.")
        return True

    def _gd_end(self, p, why):
        g = p.gd
        o = self.people.get(g["bot"])
        p.gd = None
        p.gather_until = 0.0
        walk = int(g.get("walk", 0))
        p.gd_trips = getattr(p, "gd_trips", 0) + 1
        p.gd_walk = getattr(p, "gd_walk", 0) + walk
        if o and o.bot:
            if getattr(o.bot, "listen_to", None) == p.id:
                o.bot.listen_to = None
            if isinstance(getattr(o.bot, "helped", None), dict) and walk >= B["gd.thanks_m"]:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        nm = g["bname"]
        p.say(f"{why} {nm}와(과) {walk}m를 함께 걸었다. \"덕분에 심심하지 않았어.\"", "good")

    def _step_gildongmu(self, dt):
        self._gd_acc = getattr(self, "_gd_acc", 0.0) + dt
        if self._gd_acc < 2.0:
            return
        step = self._gd_acc
        self._gd_acc = 0.0
        for p in self.people.values():
            g = getattr(p, "gd", None)
            if not g:
                continue
            o = self.people.get(g["bot"])
            if not p.alive or not o or not o.alive:
                p.gd = None
                p.gather_until = 0.0
                continue
            if not p.present:
                self._gd_end(p, "자리를 비운 사이 길동무가 돌아갔다.")
                continue
            if self.dark > 0.45:
                self._gd_end(p, f"{o.name}: \"날이 저문다. 나는 집에 가 봐야겠어.\"")
                continue
            if self.t >= g["until"]:
                self._gd_end(p, f"{o.name}: \"오늘은 여기까지. 또 같이 가자.\"")
                continue
            g["walk"] = g.get("walk", 0.0) + min(dist(p.x, p.y, g["x"], g["y"]), 12.0 * step)
            g["x"], g["y"] = p.x, p.y
            p.gather_until = max(getattr(p, "gather_until", 0.0), self.t + 10.0)
            p.gather_at = None
            if o.bot and getattr(o.bot, "listen_to", None) != p.id:
                o.bot.listen_to = p.id
            if self.t - g.get("chat", 0) >= B["gd.chat"] and dist(o.x, o.y, p.x, p.y) <= B["gd.near"]:
                g["chat"] = self.t
                p.joy = max(getattr(p, "joy", 0.0), B["gd.joy"])
                if hasattr(self, "lonely_ease"):
                    self.lonely_ease(p, 10)
                p.say(f"{o.name}와(과) 걸으며 이야기를 나눴다. 길이 짧게 느껴진다.", "good")
