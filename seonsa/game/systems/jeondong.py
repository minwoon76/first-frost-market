"""전동기 (삼백마흔여덟째 장 "전동기").

- 발명(invent): 전동기(구리 3 + 쇠 2 + 끈 1, 돌도끼): 쇠 굴대에 구리 줄을 수백 번 감은 작은 모터. 손발 대신 돌린다.
- 베틀 곁에서 쓰면(use "전동기") 그 베틀에 단다 (짐 inv "전동기" = 1). 하나에 하나.
- 전동기 단 베틀은 전기가 들면 북이 B["motor.k"]배 빨리 오간다 (loom._step_loom → motor_k).
  전기: 발전기·전기 든 전봇대 곁(grid_near)이면 그냥, 아니면 motor_on{id} 으로 전지를 이어 B["motor.charge"]초 (짐 inv "전기").
  짜는 동안만 닳는다.
- 349장 "전기 방앗간": 물레방아·연자방아·풍차에도 단다. 전기가 들면 강이 얼어도, 말이 없어도, 바람이 없어도 B["motor.k"]배로 찧는다
  (mill.mill_running → motor_powered, mill._step_mill → motor_k). 전동기로 찧은 가루는 motor_flour.
- 기록: motor_made, motor_fits, motor_ons, motor_secs(빨라져 아낀 초), motor_flour.
"""
from ..config import B
from ..terrain import dist

MOTOR, CELL, LOOM = "전동기", "전지", "베틀"
FITS = (LOOM, "물레방아", "연자방아", "풍차")


class JeondongSystem:
    COMMANDS = {"motor_on": ("_cmd_motor_on", True)}

    def motor_made(self, p, name):
        if name != MOTOR:
            return
        p.motor_made = getattr(p, "motor_made", 0) + 1
        if p.motor_made <= 1 and not p.bot:
            p.say("쇠 굴대에 구리 줄을 수백 번 감았다. 전동기다. 베틀 곁에서 쓰면 베틀에 달 수 있다.", "good")

    def motor_fit(self, p):
        """items._use "전동기": 곁 베틀에 단다"""
        s = min((s for s in self.structs.values() if s.kind in FITS and not s.inv.get(MOTOR) and dist(s.x, s.y, p.x, p.y) <= 3.5),
                key=lambda s: dist(s.x, s.y, p.x, p.y), default=None)
        if not s:
            return p.say("전동기는 베틀이나 방아(물레방아·연자방아·풍차) 곁에서 단다 (전동기를 안 단 것).")
        p.take(MOTOR)
        s.inv[MOTOR] = 1
        self.structs_changed = True
        p.motor_fits = getattr(p, "motor_fits", 0) + 1
        live = self.grid_near(s.x, s.y)
        if s.kind == LOOM:
            p.say("베틀 바디에 전동기를 걸었다." + (" 전봇대 전기가 들어 북이 저절로 휙휙 오간다!" if live else " 전지를 이으면 북이 저절로 오간다."), "good")
        else:
            p.say(f"{s.kind} 굴대에 전동기를 물렸다." + (" 전봇대 전기로 강이 얼어도, 바람이 없어도 쿵덕쿵덕 찧는다!" if live else " 전지를 이으면 강이 얼어도, 바람이 없어도 찧는다."), "good")
        return True

    def _cmd_motor_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind not in FITS or not s.inv.get(MOTOR) or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("전동기 단 베틀이나 방아 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 전동기가 돈다.")
        p.take(CELL)
        s.inv["전기"] = min(B["motor.charge"] * 2, s.inv.get("전기", 0) + B["motor.charge"])
        self.structs_changed = True
        p.motor_ons = getattr(p, "motor_ons", 0) + 1
        p.say(f"전지를 이었다. 위잉- 전동기가 돈다. {round(s.inv['전기'] / 60)}분쯤 간다.", "good")
        return True

    def motor_powered(self, s):
        return bool(s.inv.get(MOTOR)) and (s.inv.get("전기", 0) > 0 or self.grid_near(s.x, s.y))

    def motor_ground(self, s):
        """mill._step_mill: 전동기로 찧은 가루"""
        if self.motor_powered(s):
            o = self.people.get(getattr(s, "miller", None) or s.owner)
            if o is not None:
                o.motor_flour = getattr(o, "motor_flour", 0) + 1

    def motor_k(self, s, step):
        """loom._step_loom: 전동기 단 베틀이 전기가 들면 빨리 짠다"""
        if not s.inv.get(MOTOR):
            return 1.0
        if not self.grid_near(s.x, s.y):
            if s.inv.get("전기", 0) <= 0:
                return 1.0
            s.inv["전기"] = max(0.0, s.inv["전기"] - step)
            if s.inv["전기"] <= 0:
                s.inv.pop("전기", None)
            self.structs_changed = True
        o = self.people.get(getattr(s, "weaver", None) or s.owner)
        if o is not None:
            o.motor_secs = round(getattr(o, "motor_secs", 0.0) + step * (B["motor.k"] - 1), 1)
        return B["motor.k"]
