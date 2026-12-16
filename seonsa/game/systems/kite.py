"""연날리기 (마흔한째 장 "연을 날리다").

- **연**(삼베 1, 나뭇가지 2, 끈 2)을 들고 kite_fly 하면 B["kite.time"] 초 동안 연을 띄운다 (p.kite_until).
  바람 부는 흐린 날(cloudy)엔 B["kite.rise_wind"] m/초, 맑은 날엔 B["kite.rise"] m/초로 높이 오른다
  (B["kite.max"] 까지, p.kite_h). 비 오면 젖어 내려앉고, 폭풍(storm)엔 줄이 끊겨 연을 잃는다.
  걷기만 하면 계속 날고, 뛰면 연이 흔들려 조금 내려온다.
- 연이 높이 뜨면 B["kite.watch"] m 안 이웃이 올려다보며 즐거워한다 (kite_watchers, 사람마다 한 번 셈).
  가까운 주민 하나는 구경하러 온다 (bots.kite_watch_maybe).
- 화면: gear 에 "kite:<높이>" (다른 사람에게도 보인다). 기록 kite_flights, kite_best, kite_watchers.
"""
from ..config import B
from ..terrain import dist

KITE = "연"


class KiteSystem:
    COMMANDS = {
        "kite_fly": ("_cmd_kite_fly", True),
    }

    def init_kite(self):
        self._kite_acc = 0.0

    def kite_flying(self, p):
        return self.t < getattr(p, "kite_until", 0) and p.has(KITE)

    def _cmd_kite_fly(self, p, msg):
        if not p.has(KITE):
            return p.say("연이 없다. 삼베와 나뭇가지, 끈으로 만들자.")
        if self.kite_flying(p):
            p.kite_until = 0
            p.kite_h = 0.0
            return p.say("연줄을 감아 연을 내렸다.")
        if self.weather in ("rain", "storm"):
            return p.say("비가 와서 연이 젖는다. 갠 날 띄우자.")
        if self.dark > 0.5:
            return p.say("어두워서 연이 보이지 않는다.")
        p.kite_until = self.t + B["kite.time"]
        p.kite_h = 2.0
        p.kite_seen = set()
        p.kite_flights = getattr(p, "kite_flights", 0) + 1
        p.say("연줄을 풀며 뒷걸음질 쳤다. 바람을 탄 연이 두둥실 떠오른다!" + (" 오늘은 바람이 좋다." if self.weather == "cloudy" else " 바람이 약하다. 천천히 오른다."), "good")
        near = [o for o in self.people.values() if o.bot and o.present and not o.downed and o.bot.role != "thief" and dist(o.x, o.y, p.x, p.y) < 80]
        if near and not any(getattr(b, "watch_kite", None) == p.id for b in getattr(self, "bots", ())):
            min(near, key=lambda o: dist(o.x, o.y, p.x, p.y)).bot.watch_kite = p.id
        return True

    def _step_kite(self, dt):
        self._kite_acc += dt
        if self._kite_acc < 1.0:
            return
        step, self._kite_acc = self._kite_acc, 0.0
        for p in self.people.values():
            if not getattr(p, "kite_h", 0):
                continue
            if not self.kite_flying(p) or not p.alive or p.downed:
                p.kite_h = 0.0
                continue
            if self.weather == "storm":
                p.take(KITE)
                p.kite_h, p.kite_until = 0.0, 0
                p.say("돌풍에 연줄이 툭 끊겼다! 연이 빙글빙글 날아가 버렸다.", "warn")
                continue
            if self.weather == "rain":
                p.kite_h = max(0.0, p.kite_h - 4 * step)
                if p.kite_h <= 0:
                    p.kite_until = 0
                    p.say("비에 젖은 연이 내려앉았다.", "warn")
                continue
            rise = B["kite.rise_wind"] if self.weather == "cloudy" else B["kite.rise"]
            if p.run and abs(p.mx) + abs(p.my) > 0:
                rise = -1.5
            p.kite_h = round(max(1.0, min(B["kite.max"], p.kite_h + rise * step)), 1)
            if p.kite_h > getattr(p, "kite_best", 0):
                p.kite_best = p.kite_h
            if p.kite_h < 8:
                continue
            for o in self.people.values():
                if o is p or not o.active or o.id in p.kite_seen or dist(o.x, o.y, p.x, p.y) > B["kite.watch"]:
                    continue
                p.kite_seen.add(o.id)
                o.joy = max(getattr(o, "joy", 0.0), B["kite.joy"])
                p.kite_watchers = getattr(p, "kite_watchers", 0) + 1
                if o.bot:
                    o.bot.line("kite")
                else:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}의 연이 하늘 높이 떠 있다. 올려다보니 마음이 탁 트인다."})
