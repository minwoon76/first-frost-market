"""모래섬 (오백일흔아홉째 장 "모래섬").

- 마을 아래쪽(MRS_Y) 강폭이 넓은 곳 한가운데에 모래톱이 있다. 비가 그치고 B["mrs.dry"]일 넘게 지나 물이 빠지면
  하얀 모래섬이 드러나고, 비가 오거나 강물이 불면(flood ≥ B["mrs.flood"]) 잠긴다. 겨울엔 얼음과 눈에 덮인다.
- 모래섬 건너가기 (mrs_cross, 강둑 가까이 섬에서 강폭 절반 + B["mrs.bank"]m 안, 해 있을 때, 하루 한 번, 섬이 드러났을 때):
  물을 헤치고 건너가 한참 놀다 온다 — 체온 -B["mrs.chill"] (봄·가을엔 두 배), 고단함 +B["mrs.cost"].
  · 여름엔 B["mrs.egg"] 확률로 모래 속 자라 알 무더기 (자라알 B["mrs.eggs_lo"]~B["mrs.eggs_hi"]개, 먹을 것).
  · 아니면 물살이 쓸어 온 조가비 B["mrs.shells"]개쯤.
  · 아무도 없는 섬에 누우면 마음이 놓인다: 향수 -B["mrs.hyang"], 기쁨 B["mrs.joy"]초. 처음 건너가면 마을 이야기에 남는다.
- 기록: mrs_seen, mrs_crosses, mrs_eggs, mrs_day.
"""
from ..config import B
from ..core import CYCLE
from ..terrain import dist, river_w, river_x

MRS_Y = 770.0


class MoraeseomSystem:
    COMMANDS = {"mrs_cross": ("_cmd_mrs_cross", True)}

    def mrs_spot(self):
        w = river_w(MRS_Y)
        return river_x(MRS_Y), MRS_Y, w * 0.32, w * 0.2   # 가운데, 가로 반지름, 세로 반지름

    def mrs_up(self):
        if self.season == "겨울" or self.weather in ("rain", "storm"):
            return False
        if self.flood >= B["mrs.flood"]:
            return False
        return self.t - getattr(self, "last_rain", self.t) >= B["mrs.dry"] * CYCLE

    def _mrs_near(self, p):
        x, y, _, _ = self.mrs_spot()
        return dist(x, y, p.x, p.y) <= river_w(MRS_Y) / 2 + B["mrs.bank"]

    def mrs_can(self, p):
        return (not p.bot and self.mrs_up() and self.dark < 0.5 and self._mrs_near(p)
                and getattr(p, "mrs_day", None) != self.day_no)

    def _cmd_mrs_cross(self, p, msg):
        if not self._mrs_near(p):
            return p.say("모래섬 맞은편 강둑으로 가야 건너간다.") or True
        if self.season == "겨울":
            return p.say("모래섬이 눈에 덮였다. 언 강을 건너는 건 목숨을 거는 일이다.") or True
        if not self.mrs_up():
            return p.say("강물이 불어 모래섬이 잠겼다. 물이 빠지면 다시 드러난다.") or True
        if self.dark >= 0.5:
            return p.say("어두운 물은 깊이를 모른다. 해 있을 때 건너자.") or True
        if getattr(p, "mrs_day", None) == self.day_no:
            return p.say("오늘은 이미 다녀왔다. 옷이 아직 축축하다.") or True
        p.mrs_day = self.day_no
        p.mrs_crosses = getattr(p, "mrs_crosses", 0) + 1
        chill = B["mrs.chill"] * (2.0 if self.season in ("봄", "가을") else 1.0)
        p.warmth = max(0.0, p.warmth - chill)
        if hasattr(self, "_mom_set"):
            self._mom_set(p, getattr(p, "fatigue", 0.0) + B["mrs.cost"])
        lines = ["허리까지 차는 물을 헤치고 모래섬에 닿았다. 발가락 사이로 고운 모래가 사르르 빠진다."]
        if self.season == "여름" and self.rng.random() < B["mrs.egg"]:
            n = int(B["mrs.eggs_lo"]) + self.rng.randrange(int(B["mrs.eggs_hi"] - B["mrs.eggs_lo"]) + 1)
            got = p.add("자라알", n)
            if got > 0:
                p.mrs_eggs = getattr(p, "mrs_eggs", 0) + got
                p.out.append({"k": "got", "m": f"+자라알 {got}", "item": "자라알"})
                lines.append(f"볼록한 모래를 살살 파니 자라알이 {got}개! 하얗고 동글동글하다.")
        else:
            n = max(1, int(B["mrs.shells"]) + self.rng.randrange(-1, 2))
            got = p.add("조가비", n)
            if got > 0:
                p.out.append({"k": "got", "m": f"+조가비 {got}", "item": "조가비"})
                lines.append(f"물살이 쓸어 온 조가비를 {got}개 주웠다.")
        p.joy = max(getattr(p, "joy", 0.0), B["mrs.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["mrs.hyang"])
        lines.append("아무도 없는 섬에 벌렁 누워 물소리만 들었다. 출근 알람도, 단톡방도 없다.")
        if p.mrs_crosses == 1:
            self.chr_add(f"{p.name}이(가) 강 한가운데 모래섬에 건너갔다")
        p.say(" ".join(lines), "good")
        return True

    def _step_moraeseom(self, dt):
        self._mrs_acc = getattr(self, "_mrs_acc", 0.0) + dt
        if self._mrs_acc < 5.0:
            return
        self._mrs_acc = 0.0
        if not self.mrs_up():
            return
        x, y, _, _ = self.mrs_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "mrs_seen", None) or dist(x, y, p.x, p.y) > B["mrs.see"]:
                continue
            p.mrs_seen = self.day_no
            p.say("물이 빠진 강 한가운데 하얀 모래섬이 드러났다. 허리까지만 차면 건너갈 수 있겠다.", "info")

    def mrs_view(self, p):
        """[x, y, 가로 반지름, 세로 반지름, 드러났나, 건널 수 있나, 겨울, 건너 봤나]."""
        x, y, rx, ry = self.mrs_spot()
        if p.bot or dist(x, y, p.x, p.y) > 160:
            return None
        return [round(x, 1), y, round(rx, 1), round(ry, 1), 1 if self.mrs_up() else 0, 1 if self.mrs_can(p) else 0,
                1 if self.season == "겨울" else 0, 1 if getattr(p, "mrs_crosses", 0) else 0]
