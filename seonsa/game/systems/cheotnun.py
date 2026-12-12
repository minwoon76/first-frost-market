"""첫눈 약속 (오백서른아홉째 장 "첫눈 약속").

- 가을에 아는 주민과 "첫눈 오는 날 만나요" 약속을 한다 (cns_promise{id}, 한 해에 한 사람).
  정(helped)이 B["cns.trust"] 넘어야 웃으며 받아 준다 (모자라면 "…생각해 볼게요").
- 그해 겨울 처음 눈이 내리면 (겨울 비·눈보라, bongsua 와 같은 첫눈) 그 주민이 약속을 기억하고 나를 찾아온다
  (bot.listen_to, p.gather_until). 그날 안에 서로 곁(B["cns.r"]m)에 서면 약속을 지킨 것:
  정 +B["cns.bond"] (짝이면 곱절), 둘 다 기쁨 B["cns.joy"]초, 마을 연대기에 남는다.
- 그날을 그냥 보내면 (접속해 있지 않았거나 못 만나면) 주민이 서운해한다 (앙금 1).
- 기록: cns{bot, year, snow(첫눈 날)}, cns_met, cns_missed.
"""
from ..config import B
from ..terrain import dist


class CheotnunSystem:
    COMMANDS = {"cns_promise": ("_cmd_cns_promise", True)}

    def cns_snowing(self):
        return self.season == "겨울" and self.weather in ("rain", "storm")

    def cns_can(self, p):
        """가을, 올해 약속이 없으면 30m 안 가장 가까운 아는 주민."""
        if p.bot or self.season != "가을":
            return None
        c = getattr(p, "cns", None)
        if c and c.get("year") == self.seol_year():
            return None
        best, bd = None, 30.0
        for o in self.people.values():
            if o.bot and o.alive and o.active and not o.downed and o.id in p.known:
                d = dist(o.x, o.y, p.x, p.y)
                if d < bd:
                    best, bd = o, d
        return best

    def _cmd_cns_promise(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["cns.r"]:
            return p.say("곁에 가서 말하자.", "info") or True
        if self.season != "가을":
            return p.say("첫눈 약속은 가을에 하는 것이다.", "info") or True
        c = getattr(p, "cns", None)
        if c and c.get("year") == self.seol_year():
            return p.say("올해 첫눈 약속은 이미 했다.", "info") or True
        if o.bot.helped.get(p.id, 0) < B["cns.trust"]:
            return p.say(f"{o.name}: \"첫눈이요? 음… 생각해 볼게요.\" 아직은 그만큼 가깝지 않은가 보다.", "info") or True
        p.cns = {"bot": o.id, "year": self.seol_year(), "snow": None}
        p.say(f"{o.name}에게 \"첫눈 오는 날 만나요\" 했다. {o.name}: \"좋아요. 첫눈 오면 내가 먼저 찾아갈게요.\" 새끼손가락을 걸었다.", "good")
        return True

    def _step_cheotnun(self, dt):
        self._cns_t = getattr(self, "_cns_t", 0.0) + dt
        if self._cns_t < 3.0:
            return
        self._cns_t = 0.0
        for p in self.people.values():
            c = getattr(p, "cns", None)
            if p.bot or not c or c.get("done"):
                continue
            o = self.people.get(c["bot"])
            if not o or not o.alive:
                p.cns = None
                continue
            if c["snow"] is None:
                if self.cns_snowing() and c["year"] == self.seol_year() and p.present:
                    c["snow"] = self.day_no
                    if o.bot and getattr(o.bot, "listen_to", None) in (None, p.id):
                        o.bot.listen_to = p.id
                        p.gather_until = self.t + B["cns.walk"]
                        p.gather_at = None
                    p.say(f"첫눈이다! 하얀 눈송이가 내린다. {o.name}과(와) 한 약속이 떠오른다. 오늘 꼭 만나자.", "good")
                elif c["year"] < self.seol_year():
                    p.cns = None   # 그해 첫눈을 못 봤다 (접속 안 함): 조용히 지나간다
                continue
            if self.day_no > c["snow"]:
                c["done"] = 1
                p.cns_missed = getattr(p, "cns_missed", 0) + 1
                if o.bot:
                    o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
                p.say(f"첫눈 오던 날 {o.name}을(를) 끝내 못 만났다. {o.name}이(가) 하루 종일 기다렸다더라…", "warn")
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["cns.r"]:
                c["done"] = 1
                spouse = getattr(p, "spouse", None) == o.id
                if o.bot:
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["cns.bond"] * (2 if spouse else 1))
                for q in (p, o):
                    q.joy = max(getattr(q, "joy", 0.0), B["cns.joy"])
                p.cns_met = getattr(p, "cns_met", 0) + 1
                p.say(f"첫눈 속에서 {o.name}과(와) 마주 섰다. \"약속 지켰네요.\" 머리에 하얗게 내려앉은 눈을 서로 털어 주었다.", "good")
                if hasattr(self, "chr_add"):
                    self.chr_add(f"첫눈 오는 날, {p.name}과(와) {o.name}이(가) 가을에 한 약속대로 만났다.")

    def cns_view(self, p):
        if p.bot:
            return None
        c = getattr(p, "cns", None)
        if c and not c.get("done"):
            o = self.people.get(c["bot"])
            return [1, c["bot"], o.name if o else "?", 1 if c.get("snow") == self.day_no else 0]
        o = self.cns_can(p)
        return [0, o.id, o.name, 0] if o else None
