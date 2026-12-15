"""다리밟기 (이백예순아홉째 장 "다리밟기", 답교놀이).

- 정월 대보름(bureom_day) 밤(어둠 B["dap.dark"] 넘어)에 다리·징검다리로 강을 건너면 한 번 밟은 것 (bridge._step_bridge → dap_cross).
  "열두 다리를 밟으면 열두 달 다리 병이 없다": 그 밤에 B["dap.need"]번 건너면 그해(봄~가을, daechu_year) 다리가 튼튼하다.
- 튼튼한 다리: 뭍에서 걸음이 B["dap.speed"]배 (dap_speed, survival._speed), 뱀독 부기도 덜하다 (dap_snake).
- 곁(B["dap.near"]m)에서 함께 건너는 이웃이 있으면 서로 이름을 알고 기쁘다 (dap_with).
- 기록: dap_night, dap_count, dap_year, dap_done, dap_with, dap_steps.
"""
from ..config import B
from ..terrain import dist


class DapgyoSystem:
    def dap_open(self):
        return self.bureom_day() and self.dark >= B["dap.dark"]

    def dap_done_now(self, p):
        return getattr(p, "dap_year", None) == self.daechu_year()

    def dap_tonight(self, p):
        return getattr(p, "dap_count", 0) if getattr(p, "dap_night", None) == self.day_no else 0

    def dap_cross(self, p, b):
        """다리를 건넌 사람 p: 대보름 밤이면 한 번 밟은 것으로 센다"""
        if not self.dap_open() or self.dap_done_now(p):
            return
        if getattr(p, "dap_night", None) != self.day_no:
            p.dap_night = self.day_no
            p.dap_count = 0
        p.dap_count += 1
        p.dap_steps = getattr(p, "dap_steps", 0) + 1
        need = int(B["dap.need"])
        with_ = [o for o in self.people.values() if o is not p and o.active and dist(o.x, o.y, p.x, p.y) <= B["dap.near"]]
        for o in with_:
            o.known.add(p.id)
            p.known.add(o.id)
            o.joy = max(getattr(o, "joy", 0.0), B["dap.joy"])
        p.dap_with = getattr(p, "dap_with", 0) + len(with_)
        kind = b.kind if b else "다리"
        if p.dap_count < need:
            if not p.bot:
                p.say(f"대보름 달빛 아래 {kind}을(를) 밟았다 ({p.dap_count}/{need}). 한 번 더 건너자." + (" 이웃과 함께 건너니 발걸음이 가볍다." if with_ else ""), "info")
            return
        p.dap_year = self.daechu_year()
        p.dap_done = getattr(p, "dap_done", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["dap.joy"])
        if not p.bot:
            p.say(f"달빛 아래 {kind}을(를) {need}번 밟았다! 올 한 해 다리 병 없이 튼튼하겠다. 걸음이 가볍다.", "good")

    def dap_strong(self, p):
        return getattr(p, "dap_year", None) == self.daechu_year()

    def dap_speed(self, p):
        return B["dap.speed"] if self.dap_strong(p) else 1.0

    def dap_snake(self, p):
        """뱀독 부기를 덜 느끼는 몫 (1이면 그대로)"""
        return B["dap.snake"] if self.dap_strong(p) else 1.0
