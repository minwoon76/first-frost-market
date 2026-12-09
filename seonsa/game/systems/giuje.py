"""기우제 (여든째 장 "기우제").

- 여름 가뭄(맑거나 흐린 날)에 제물(B 목록 OFFERINGS 중 하나)을 바치고 하늘에 비를 비는 **기우제**(giuje):
  불가(5m) 또는 돌탑·솟대·고인돌·장승·마을 깃발 곁(8m)에서. B["giuje.time"]초 동안 빌고,
  그동안 B["giuje.call"] 안 주민들이 모여든다 (bots.listen_maybe 가 giuje_until 을 본다).
- 끝날 때 곁(B["giuje.crowd"])에 모인 사람 수로 비 올 확률:
  B["giuje.base"] + B["giuje.per"] x 사람 수 (+ 북을 쳐 흥이 났으면 B["giuje.drum"]) — 최대 0.95.
  되면 하늘이 흐려지고 곧 비가 온다 (weather cloudy, B["giuje.delay"]초 뒤 비). 밭이 젖는다.
- 한 사람은 B["giuje.rest"]초에 한 번.
- 기록: giuje_count, giuje_rain, giuje_best(가장 많이 모인 사람).
"""
from ..config import B
from ..terrain import dist

OFFERINGS = ("떡", "막걸리", "구운 고기", "꿀떡", "쌀밥", "삶은 알", "구운 물고기")
ALTARS = ("돌탑", "솟대", "고인돌", "장승", "마을 깃발")


class GiujeSystem:
    COMMANDS = {
        "giuje": ("_cmd_giuje", True),
    }

    def giuje_place_ok(self, p):
        if any(f.lit and f.fuel > 0 and dist(f.x, f.y, p.x, p.y) < 5 for f in self.fires.values()):
            return True
        return any(s.kind in ALTARS and dist(s.x, s.y, p.x, p.y) < 8 for s in self.structs.values())

    def giuje_offering(self, p):
        return next((k for k in OFFERINGS if p.inv.get(k, 0) > 0), None)

    def _cmd_giuje(self, p, msg):
        if self.season != "여름":
            return p.say("기우제는 가문 여름에 지낸다.")
        if getattr(self, "weather", None) in ("rain", "storm"):
            return p.say("벌써 비가 오고 있다.")
        if self.dark > 0.45:
            return p.say("기우제는 해 있을 때 지낸다.")
        if self.t < getattr(p, "giuje_until", 0):
            return p.say("지금 비는 중이다.")
        if self.t < getattr(p, "giuje_next", 0):
            return p.say("방금 빌었다. 하늘이 들을 때까지 조금 기다리자.")
        if not self.giuje_place_ok(p):
            return p.say("불가나 돌탑·솟대·장승·마을 깃발 곁에서 지내자.")
        off = self.giuje_offering(p)
        if not off:
            return p.say("올릴 제물이 없다. 떡이나 구운 고기, 막걸리를 마련하자.")
        p.take(off)
        p.giuje_until = self.t + B["giuje.time"]
        p.giuje_next = self.t + B["giuje.rest"]
        p.giuje_x, p.giuje_y = p.x, p.y
        p.giuje_count = getattr(p, "giuje_count", 0) + 1
        p.mx = p.my = 0
        came = 0
        for o in self.people.values():
            if o.bot and o.active and o is not p and o.bot.role != "thief" and dist(o.x, o.y, p.x, p.y) < B["giuje.call"]:
                o.bot.listen_to = p.id
                came += 1
        p.say(f"{off}을(를) 올리고 하늘을 우러러 빈다. \"비를 내려 주소서!\"" + (f" 주민 {came}명이 모여든다." if came else ""), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 기우제를 지낸다.", p.x, p.y)
        self.broadcast("", "sound", p.x, p.y, B["giuje.call"], snd="drum")
        return True

    def giujeing(self, p):
        return self.t < getattr(p, "giuje_until", 0)

    def _step_giuje(self, dt):
        for p in self.people.values():
            u = getattr(p, "giuje_until", 0)
            if not u or self.t < u:
                continue
            p.giuje_until = 0
            if not p.active:
                continue
            crowd = sum(1 for o in self.people.values() if o is not p and o.active and dist(o.x, o.y, p.giuje_x, p.giuje_y) < B["giuje.crowd"])
            p.giuje_best = max(getattr(p, "giuje_best", 0), crowd)
            chance = B["giuje.base"] + B["giuje.per"] * crowd
            if self.t < getattr(p, "heung_until", 0):
                chance += B["giuje.drum"]
            chance = min(0.95, chance)
            if getattr(self, "weather", None) in ("rain", "storm"):
                continue
            if self.rng.random() < chance:
                p.giuje_rain = getattr(p, "giuje_rain", 0) + 1
                self.weather, self.weather_until = "cloudy", self.t + B["giuje.delay"]
                self.broadcast("마른 하늘에 먹구름이 몰려든다. 기우제가 하늘에 닿았나 보다!", "weather")
                p.say(f"하늘이 답했다! 함께 빈 사람 {crowd}명.", "good")
            else:
                p.say(f"하늘이 아직 말이 없다. 함께 빈 사람 {crowd}명. 더 많이 모여 다시 빌어 보자.", "")
