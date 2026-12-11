"""물레 발전기 (삼백서른셋째 장 "발전기").

- 발명(invent): 물레 발전기(구리 3 + 쇠 2 + 장작 4 + 끈 1, 돌도끼; Struct "물레 발전기", place "dynamo"):
  강가(B["dyn.bank"]m 안)에 작은 물레를 담그고, 굴대에 감은 구리 줄 속에서 쇠 자석이 돈다. 패러데이의 발전기.
- 강물이 흐르면(얼지 않으면) 돌면서 B["dyn.secs"]초마다 전지 하나를 채운다 (짐 "전지", 많아야 B["dyn.cap"]).
  곁에서 꺼낸다 (dyn_take{id}). 전지를 다시 만들지 않아도 전등·전기 울타리·휴대폰을 쓴다.
- 구리 줄을 늘여 B["dyn.wire"]m 안 전등은 어두우면 저절로 켜 둔다 (전등 "불"을 B["dyn.lamp"]초 아래로 안 떨어뜨림).
- 기록: dyn_built, dyn_cells(꺼낸 전지).
"""
from ..config import B
from ..terrain import dist, river_x, river_w

DYN, CELL = "물레 발전기", "전지"


class BaljeonSystem:
    COMMANDS = {"dyn_take": ("_cmd_dyn_take", True)}

    def dyn_check_place(self, p):
        if self.river_frozen:
            return "강이 꽁꽁 얼었다. 물레는 얼음이 녹은 뒤에 담그자."
        if abs(p.x - river_x(p.y)) - river_w(p.y) / 2 > B["dyn.bank"]:
            return f"발전기 물레는 강물에 닿는 강가({int(B['dyn.bank'])}m 안)에 세워야 한다."
        return None

    def dyn_built(self, p, name):
        if name != DYN:
            return
        p.dyn_built = getattr(p, "dyn_built", 0) + 1
        if p.dyn_built <= 1 and not p.bot:
            p.say("물살에 물레가 돌자 구리 줄 감은 굴대가 윙윙 운다. 발전소다! 이제 전지를 저절로 채운다.", "good")

    def dyn_running(self, s):
        return (s.kind == DYN and not self.river_frozen) or self.wg_running(s) or self.stm_running(s)   # 증기기관 (jeunggi.py), 바람 발전기 (baram.py)

    def _cmd_dyn_take(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind not in (DYN, "바람 발전기", "증기기관") or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("발전기 곁에서 전지를 꺼낸다.")
        n = int(s.inv.get(CELL, 0))
        if n <= 0:
            return p.say("아직 채워진 전지가 없다. 물레가 돌기를 기다리자.")
        got = p.add(CELL, n)
        if not got:
            return p.say("가방이 꽉 찼다.")
        s.inv[CELL] = n - got
        if s.inv[CELL] <= 0:
            s.inv.pop(CELL, None)
        self.structs_changed = True
        p.dyn_cells = getattr(p, "dyn_cells", 0) + got
        if s.kind == "증기기관":
            p.stm_cells = getattr(p, "stm_cells", 0) + got
        elif s.kind != DYN:
            p.wg_cells = getattr(p, "wg_cells", 0) + got
        p.out.append({"k": "got", "m": f"+{CELL} {got}", "item": CELL})
        p.say(f"발전기에서 찌릿한 전지 {got}개를 꺼냈다.", "good")
        return True

    def _step_baljeon(self, dt):
        self._dyn_acc = getattr(self, "_dyn_acc", 0.0) + dt
        if self._dyn_acc < 1.0:
            return
        step, self._dyn_acc = self._dyn_acc, 0.0
        dark = self.dark > 0.4
        for s in list(self.structs.values()):
            run = self.dyn_running(s)
            if s.kind == "바람 발전기":
                self.wg_mark(s, run)   # 바람 발전기 (baram.py)
            if not run:
                continue
            if s.inv.get(CELL, 0) < B["dyn.cap"]:
                s.inv["돌기"] = s.inv.get("돌기", 0.0) + step * self.wg_rate(s) * self.stm_rate(s)
                if s.inv["돌기"] >= B["dyn.secs"]:
                    s.inv["돌기"] = 0.0
                    s.inv[CELL] = s.inv.get(CELL, 0) + 1
                    self.structs_changed = True
        if dark:   # 발전기·전봇대 전기 길 곁 전등 (jeonbong.py)
            for lp in self.structs.values():
                if lp.kind == "전등" and lp.inv.get("불", 0) < B["dyn.lamp"] and self.grid_near(lp.x, lp.y):
                    if lp.inv.get("불", 0) <= 0:
                        self.structs_changed = True
                    lp.inv["불"] = B["dyn.lamp"]
