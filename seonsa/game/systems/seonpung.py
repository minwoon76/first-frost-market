"""선풍기 (삼백서른다섯째 장 "선풍기").

- 발명(invent): 선풍기(구리 2 + 쇠 1 + 대나무 1 + 장작 2, 돌도끼; Struct "선풍기", place "fan"):
  쇠 굴대에 구리 줄을 감은 작은 전동기, 대나무를 얇게 깎은 날개 넷. 출근길 사무실 책상 위 그 선풍기.
- 잇기(fan_on{id}): 전지 하나를 끼우면 날개가 B["fan.charge"]초 동안 돈다 (짐 inv "전기" = 남은 초, 많아야 두 배).
  구리 줄 닿는 곳(B["dyn.wire"]m)에 도는 물레 발전기가 있으면 전지 없이도 돈다.
- 날개는 여름에, 불볕더위 한낮이나 밤에만 돈다 (그때만 전기가 닳는다). 돌면 짐 inv "돈다" = 1.
- 도는 선풍기 B["fan.range"]m 안에서는
  - 땡볕 더위가 B["fan.k"]배로만 쌓인다 (heat.heat_k → fan_heat). 바람 쐰 초는 fan_cool.
  - 여름밤 모기가 바람에 못 붙는다 (mosquito.mosq_guarded → "선풍기"). 막은 밤은 fan_mosq.
- 기록: fan_built, fan_ons, fan_cool, fan_mosq.
"""
from ..config import B
from ..terrain import dist

FAN, CELL = "선풍기", "전지"


class SeonpungSystem:
    COMMANDS = {"fan_on": ("_cmd_fan_on", True)}

    def fan_built(self, p, name):
        if name != FAN:
            return
        p.fan_built = getattr(p, "fan_built", 0) + 1
        if p.fan_built <= 1 and not p.bot:
            p.say("대나무 날개 넷을 굴대에 끼웠다. 전지를 이으면 윙- 돌 것이다. 사무실 책상 위 선풍기가 그립던 참이다.", "good")

    def _cmd_fan_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != FAN or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("선풍기 곁에서 전지를 끼운다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 날개가 돈다.")
        p.take(CELL)
        was = s.inv.get("전기", 0)
        s.inv["전기"] = min(B["fan.charge"] * 2, was + B["fan.charge"])
        self.structs_changed = True
        p.fan_ons = getattr(p, "fan_ons", 0) + 1
        mins = round(s.inv["전기"] / 60)
        if was > 0:
            p.say(f"전지를 하나 더 끼웠다. {mins}분은 더 돌겠다.", "good")
        elif self.fan_season():
            p.say(f"구리 줄을 잇자 대나무 날개가 윙- 돈다. 시원한 바람! {mins}분쯤 간다.", "good")
        else:
            p.say(f"전지를 끼웠다. 여름 한낮 불볕더위나 여름밤이면 {mins}분쯤 돌 것이다.", "good")
        return True

    def fan_season(self):
        """선풍기가 도는 때: 여름, 불볕더위 한낮이거나 밤"""
        if self.season != "여름":
            return False
        return self.hot() or self.dark > 0.5

    def fan_wired(self, s):
        return any(self.dyn_running(d) and dist(d.x, d.y, s.x, s.y) <= B["dyn.wire"] for d in self.structs.values() if d.kind == "물레 발전기")

    def fan_powered(self, s):
        return s.kind == FAN and (s.inv.get("전기", 0) > 0 or self.fan_wired(s))

    def fan_spin_near(self, x, y):
        for s in self.structs.values():
            if s.kind == FAN and s.inv.get("돈다") and dist(s.x, s.y, x, y) <= B["fan.range"]:
                return s
        return None

    def fan_heat(self, p):
        """heat.heat_k: 도는 선풍기 곁이면 더위가 덜 쌓인다"""
        if self.fan_spin_near(p.x, p.y):
            p.fan_cool = getattr(p, "fan_cool", 0.0) + 1.0
            return B["fan.k"]
        return 1.0

    def fan_mosq(self, p):
        """mosquito.mosq_guarded: 여름밤 도는 선풍기 곁이면 모기가 못 붙는다"""
        if not self.fan_spin_near(p.x, p.y):
            return False
        night = self.day_no
        if getattr(p, "fan_mosq_day", None) != night:
            p.fan_mosq_day = night
            p.fan_mosq = getattr(p, "fan_mosq", 0) + 1
        return True

    def _step_seonpung(self, dt):
        self._fan_acc = getattr(self, "_fan_acc", 0.0) + dt
        if self._fan_acc < 1.0:
            return
        step, self._fan_acc = self._fan_acc, 0.0
        season = self.fan_season()
        for s in self.structs.values():
            if s.kind != FAN:
                continue
            wired = self.fan_wired(s)
            spin = season and (s.inv.get("전기", 0) > 0 or wired)
            if spin and not wired:
                s.inv["전기"] = max(0.0, s.inv["전기"] - step)
                if s.inv["전기"] <= 0:
                    s.inv.pop("전기", None)
                    spin = False
                    o = self.people.get(s.owner)
                    if o and o.active and not o.bot and dist(o.x, o.y, s.x, s.y) < 60:
                        o.out.append({"k": "", "m": "윙- 돌던 선풍기 날개가 스르르 멎었다. 전지가 다 됐다.", "x": s.x, "y": s.y})
            if bool(s.inv.get("돈다")) != spin:
                if spin:
                    s.inv["돈다"] = 1
                else:
                    s.inv.pop("돈다", None)
                self.structs_changed = True
