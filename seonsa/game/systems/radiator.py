"""라디에이터 (삼백아흔한째 장 "라디에이터").

- 발명(invent): 라디에이터(쇠 3 + 구리 2 + 토기 1, 돌도끼; Struct "라디에이터", place "radiator"):
  쇠 관을 주름처럼 구부려 세운 방열기. 증기기관 솥에서 김을 구리 관으로 끌어온다. 사무실 창가 그 뜨끈한 쇳덩이.
- B["rad.pipe"]m 안에 도는 증기기관(jeunggi.stm_running)이 있으면 달아오른다 (짐 inv "따뜻" = 1).
  달아오른 라디에이터 곁(B["rad.range"]m)은 불 곁처럼 데워진다 (survival, 빠르기 B["rad.warm"]배).
  대신 이어진 증기기관은 땔감을 B["rad.fuel"]배만큼 더 빨리 먹는다 (라디에이터 하나마다 1초에 B["rad.fuel"]초 더).
- 기록: rad_built, rad_secs(라디에이터 곁에서 데워진 시간), rad_nights(그 곁에서 보낸 밤).
"""
from ..config import B
from ..terrain import dist

RAD = "라디에이터"


class RadiatorSystem:
    COMMANDS = {}

    def rad_built(self, p, name):
        if name != RAD:
            return
        p.rad_built = getattr(p, "rad_built", 0) + 1
        if p.rad_built <= 1 and not p.bot:
            p.say("쇠 관을 주름처럼 구부려 세웠다. 증기기관 김을 끌어오면 사무실 창가 그 뜨끈한 쇳덩이가 된다.", "good")

    def rad_near(self, x, y):
        for s in self.structs.values():
            if s.kind == RAD and s.inv.get("따뜻") and dist(s.x, s.y, x, y) <= B["rad.range"]:
                return s
        return None

    def rad_warm(self, p, dt=1.0 / 30):
        """survival: 달아오른 라디에이터 곁이면 데워진다."""
        return self.rad_near(p.x, p.y) is not None

    def _rad_note(self, p, step):
        """_step_radiator: 곁에서 보낸 시간·밤 (불 곁이어도 센다)."""
        p.rad_secs = getattr(p, "rad_secs", 0.0) + step
        if self.dark > 0.5 and getattr(p, "rad_night", None) != self.day_no:
            p.rad_night = self.day_no
            p.rad_nights = getattr(p, "rad_nights", 0) + 1
            if p.rad_nights == 1 and not p.bot:
                p.say("불 한 점 없는 방인데 쇠 관이 뜨끈하다. 출근 전날 밤 같은 따뜻함.", "good")

    def _step_radiator(self, dt):
        self._rad_acc = getattr(self, "_rad_acc", 0.0) + dt
        if self._rad_acc < 1.0:
            return
        step, self._rad_acc = self._rad_acc, 0.0
        for s in self.structs.values():
            if s.kind != RAD:
                continue
            eng = None
            for e in self.structs.values():
                if self.stm_running(e) and dist(e.x, e.y, s.x, s.y) <= B["rad.pipe"]:
                    eng = e
                    break
            on = eng is not None
            if on:
                eng.inv["땔감"] = max(0.0, eng.inv["땔감"] - step * B["rad.fuel"])
            if bool(s.inv.get("따뜻")) != on:
                if on:
                    s.inv["따뜻"] = 1
                else:
                    s.inv.pop("따뜻", None)
                self.structs_changed = True
            if on:
                for q in self.people.values():
                    if q.alive and q.present and dist(q.x, q.y, s.x, s.y) <= B["rad.range"]:
                        self._rad_note(q, step)
