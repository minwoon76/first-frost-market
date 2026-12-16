"""달무리 (이백일흔둘째 장 "달무리").

- 맑은 밤(어둠 B["halo.dark"] 넘어, 그믐이 아닌 달), 하룻밤 한 번 B["halo.chance"] 확률로 달 둘레에 뿌연 무리가 진다 (halo_view: 1, 두 겹이면 2).
  "달무리가 지면 이튿날 비가 온다": 무리가 지면 맑은 날씨가 B["halo.lead_min"]~B["halo.lead_max"]초 안에 흐려져 비(겨울엔 눈)가 꼭 온다.
  두 겹 무리(B["halo.double"])면 큰비(폭우)다 (겨울은 눈).
- 지붕 밖에서 하늘을 올려다보면 (명령 halo_look) 무리를 읽고 비 채비를 일러 준다 (halo_reads, 밤마다 한 번).
- 기록: halo_reads, halo_day, halo_doubles.
"""
from ..config import B


class DalmuriSystem:
    def halo_view(self):
        h = getattr(self, "_halo", None)
        if not h or h[0] != self.day_no or self.weather != "clear" or self.dark < B["halo.dark"]:
            return 0
        return h[1]

    def halo_forced(self):
        return getattr(self, "_halo_force", None)

    def halo_used(self):
        self._halo_force = None

    def _step_dalmuri(self, dt):
        if self.dark < B["halo.dark"] or self.weather != "clear" or getattr(self, "_halo_night", None) == self.day_no:
            return
        self._halo_night = self.day_no
        if abs(self.moon_phase() - 0.5) > B["halo.moon"] or self.rng.random() >= B["halo.chance"]:
            return
        double = self.rng.random() < B["halo.double"]
        self._halo = (self.day_no, 2 if double else 1)
        self._halo_force = "storm" if double and self.season != "겨울" else "rain"
        self.weather_until = min(self.weather_until, self.t + self.rng.uniform(B["halo.lead_min"], B["halo.lead_max"]))
        for p in self.people.values():
            if p.active and not p.bot and not self.in_shelter(p.x, p.y):
                p.out.append({"k": "weather", "m": "달 둘레에 뿌연 무리가 졌다." + (" 두 겹이다!" if double else "") + " 하늘을 올려다보자."})

    def _cmd_halo_look(self, p, msg):
        n = self.halo_view()
        if not n:
            return p.say("달 둘레가 맑다. 무리가 없다.", "info")
        if self.in_shelter(p.x, p.y):
            return p.say("지붕 밑에선 하늘이 안 보인다. 밖으로 나가 올려다보자.", "info")
        if getattr(p, "halo_day", None) == self.day_no:
            return p.say("달무리는 벌써 읽었다. 내일 비 채비를 하자.", "info")
        p.halo_day = self.day_no
        p.halo_reads = getattr(p, "halo_reads", 0) + 1
        snow = self.season == "겨울"
        if n >= 2:
            p.halo_doubles = getattr(p, "halo_doubles", 0) + 1
            p.say("달무리가 두 겹이다. 큰" + ("눈" if snow else "비가 온다. 강가에서 멀리, 불엔 지붕을, 다 익은 밭은 서둘러 거두자.") + (" 장작을 넉넉히 들여놓자." if snow else ""), "warn")
        else:
            p.say("달무리가 졌다. 내일은 " + ("눈이 온다. 장작을 들여놓자." if snow else "비가 온다. 장작을 덮고 물독을 내놓자."), "info")
        return True

    COMMANDS = {"halo_look": ("_cmd_halo_look", True)}
