"""안개 (백마흔셋째 장 "안개").

- 봄·가을, 맑은 밤이 지난 새벽(날이 바뀔 때) 하루 한 번 B["fog.chance"]로 짙은 안개가 낀다
  (fog_until, 저장, B["fog.secs"]초). 비바람(storm)이 불면 흩어진다. 첨성대(omen_roll "fog")로 전날 밤 미리 읽는다.
- 안개 속은 앞이 안 보인다: whiteout()이 참이라 지남철 없이 밖을 걸으면 헤맨다 (compass_speed).
  집·불·마을 종에서 B["fog.lost"]m 넘게 떨어진 사람은 길을 잃는다 (안내 메시지).
- **마을 종**을 안개 속에서 치면(kiln._cmd_bell_ring → fog_bell) 소리가 닿는 B["bell.hear_range"]m 안 사람은
  종소리를 따라 걷는다: 안개가 걷힐 때까지 헤매지 않는다 (fog_guided). 친 사람 fog_bells, 이끈 사람 수 fog_led.
- 안개 낀 물가는 고기가 잘 문다: 낚시 입질 × B["fog.fish"] (fog_fish).
- 기록: fog_seen, fog_bells, fog_led, fog_fish.
"""
from ..config import B
from ..terrain import dist


class AngaeSystem:
    COMMANDS = {}

    def init_angae(self):
        self.fog_until = getattr(self, "fog_until", 0.0)
        self._fog_day = None
        self._fog_guided = set()   # 종소리를 들은 사람 id (이번 안개 동안)

    def foggy(self):
        return self.t < getattr(self, "fog_until", 0.0)

    def fog_start(self, secs=None):
        self.fog_until = self.t + (secs if secs is not None else B["fog.secs"])
        self._fog_guided = set()
        for p in self.people.values():
            if p.alive and p.present and not p.bot:
                p.fog_seen = getattr(p, "fog_seen", 0) + 1
                p.say("새벽 강에서 뽀얀 안개가 피어올라 온 들을 덮었다. 몇 걸음 앞도 안 보인다. 멀리 가지 말자. 마을 종소리를 따라가면 길을 찾는다.", "warn")

    def fog_guided(self, p):
        return p.id in self._fog_guided

    def fog_lost(self, p):
        """안개 속에서 길을 잃을 만한 곳인가 (집·불·마을 종에서 먼 바깥)"""
        if not self.foggy() or self.in_shelter(p.x, p.y) or self.fog_guided(p) or self.lhs_guide(p) or self.mru_guide(p):   # 등대 (deungdae.py), 미루나무 (mirunamu.py)
            return False
        r = B["fog.lost"]
        if any(dist(f.x, f.y, p.x, p.y) < r for f in self.fires.values()):
            return False
        return not any(s.kind == "마을 종" and dist(s.x, s.y, p.x, p.y) < r for s in self.structs.values()) and \
            not any((s.owner == p.id and dist(s.x, s.y, p.x, p.y) < r) for s in self.structs.values())

    def fog_bell(self, p, s):
        if not self.foggy():
            return
        p.fog_bells = getattr(p, "fog_bells", 0) + 1
        led = 0
        for o in self.people.values():
            if o.alive and o.present and o.id not in self._fog_guided and dist(o.x, o.y, s.x, s.y) < B["bell.hear_range"]:
                self._fog_guided.add(o.id)
                if o is not p:
                    led += 1
                    if not o.bot:
                        o.out.append({"k": "good", "m": "안개 너머에서 댕- 댕- 종소리가 들린다. 저쪽이 마을이다. 소리를 따라 걸으면 헤매지 않겠다."})
        p.fog_led = getattr(p, "fog_led", 0) + led
        p.say("안개 속에 종을 울렸다. 길 잃은 이웃이 소리를 따라 돌아올 것이다." + (f" ({led}명이 들었다)" if led else ""), "good")

    def fog_bite(self, p):
        return B["fog.fish"] if self.foggy() else 1.0

    def fog_fish_note(self, p):
        if self.foggy():
            p.fog_fish = getattr(p, "fog_fish", 0) + 1

    def _step_angae(self, dt):
        if self.foggy() and self.weather == "storm":
            self.fog_until = self.t
            for p in self.people.values():
                if p.alive and p.present and not p.bot:
                    p.say("세찬 바람에 안개가 흩어졌다.", "good")
        if self._fog_day is None and self.t > 3600:   # 재미 시험: 서버를 다시 켜면(배포마다) 그날 한낮에도 안개가 새로 끼었다 → 켠 날은 굴리지 않는다
            self._fog_day = self.day_no
        if self._fog_day != self.day_no:   # 날이 바뀌는 새벽 한 번 (황사와 같은 때)
            self._fog_day = self.day_no
            if self.season in ("봄", "가을") and not self.foggy() and self.weather not in ("rain", "storm") \
                    and self.omen_roll("fog", B["fog.chance"]):
                self.fog_start()
        if not self.foggy() and self._fog_guided:
            self._fog_guided = set()
