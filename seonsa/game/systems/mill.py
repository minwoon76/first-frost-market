"""물레방아 (스무째 장 "물레방아").

- 강가(B["mill.bank"] 안)에 **물레방아**(Struct "물레방아", place "mill")를 세운다. 강물이 바퀴를 돌려 공이가 오르내린다.
- 곡식(조·쌀)을 확(짐 inv "곡식")에 부으면 B["mill.time"] 초마다 한 되씩 **가루**가 된다 (inv "가루").
  강이 얼면 멈추고, 큰물이 지나가도 튼튼해서 떠내려가지 않지만 그동안은 멈춘다.
- 누구든 남의 물레방아에 곡식을 찧을 수 있다. 주인이 아닌 사람은 한 되에 B["mill.fee"] 조가비를 주인에게 낸다
  (주인이 없거나 가난하면 그냥). 주민도 곡식이 있으면 가까운 물레방아에 찧으러 온다.
- 가루로 **떡**(가루 3, 토기, 불)을 찐다: 배가 오래 든든하고 기분이 좋아진다. 잔칫상에도 오른다.
- (예순셋째 장 "연자방아") **연자방아**(Struct "연자방아", place "yeonja")는 강이 없어도 어디든 세운다. 둥근 돌을
  말이 끌어 돌린다: 말을 가진 사람이 곁(B["yeonja.horse"] m)에 있을 때만 돌고, 물레방아보다 B["yeonja.speed"] 배 빨리 찧는다.
  얼음·큰물과는 상관없다. 기록: yeonja_flour (연자방아로 찧은 되).
"""
from ..config import B
from ..terrain import dist, river_x, river_w

MILL = "물레방아"
YEONJA = "연자방아"
MILLS = (MILL, YEONJA, "풍차")   # 풍차 (pungcha.py)
GRAINS = ("조", "쌀")


class MillSystem:
    COMMANDS = {
        "mill_put": ("_cmd_mill_put", True),
        "mill_take": ("_cmd_mill_take", True),
    }

    def init_mill(self):
        self._mill_acc = 0.0

    def mill_check_place(self, p):
        if self.river_frozen:
            return "강이 꽁꽁 얼었다. 물레방아는 얼음이 녹은 뒤에 세우자."
        edge = abs(p.x - river_x(p.y)) - river_w(p.y) / 2
        if edge > B["mill.bank"]:
            return f"물레방아는 강물이 바퀴를 돌릴 수 있는 강가({int(B['mill.bank'])}m 안)에 세워야 한다."
        for s in self.structs.values():
            if s.kind == MILL and dist(s.x, s.y, p.x, p.y) < B["mill.gap"]:
                return "가까이에 이미 물레방아가 있다."
        return None

    def mill_running(self, s):
        if self.motor_powered(s):   # 전동기 (jeondong.py, 349장)
            return True
        if s.kind == "풍차":   # 바람이 불어야 돈다 (pungcha.py)
            return self.pc_wind(s)
        if s.kind == YEONJA:   # 말이 곁에서 돌을 끌어야 돈다
            return any(o.alive and o.present and o.inv.get("말") and dist(o.x, o.y, s.x, s.y) <= B["yeonja.horse"] for o in self.people.values())
        return not self.river_frozen and not (self.flood > 0.5 and self.flooded(s.x, s.y))

    def mill_time(self, s):
        return B["mill.time"] * (B["yeonja.speed"] if s.kind == YEONJA else self.pc_time(s) if s.kind == "풍차" else 1.0)

    def _cmd_mill_put(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind not in MILLS:
            return p.say("물레방아 곁에서 곡식을 찧을 수 있다.")
        room = int(B["mill.cap"]) - s.inv.get("곡식", 0)
        if room <= 0:
            return p.say("확이 곡식으로 가득하다. 다 찧을 때까지 기다리자.")
        item = msg.get("item") if msg.get("item") in GRAINS else next((g for g in GRAINS if p.inv.get(g, 0) > 0), None)
        if not item or p.inv.get(item, 0) < 1:
            return p.say("찧을 곡식(조·쌀)이 없다.")
        n = min(room, p.inv[item], max(1, int(msg.get("n") or p.inv[item])))
        owner = self.people.get(s.owner)
        fee = 0
        if s.kind == MILL and s.owner != p.id and (not owner or not owner.alive):
            # 재미 시험: r34 386일째 — 죽은 이웃들 물레방아가 집 곁 강가를 다 막아 새 사람은 세울 자리가 없었다 → 주인 없는 방아는 쓰는 사람이 물려받는다
            s.owner, owner = p.id, None
            p.say("주인 잃은 물레방아다. 이제 내가 돌보자.", "good")
        if owner and owner is not p:
            fee = min(int(B["mill.fee"]) * n, p.inv.get("조가비", 0))
            if fee:
                p.take("조가비", fee)
                owner.add("조가비", fee)
                owner.mill_fees = getattr(owner, "mill_fees", 0) + fee
                if owner.active:
                    owner.out.append({"k": "good", "m": f"{self.label_for(owner, p)}이(가) 내 물레방아에 {item} {n}되를 찧고 조가비 {fee}개를 냈다."})
            owner.mill_guests = getattr(owner, "mill_guests", 0) + 1
        p.take(item, n)
        s.inv["곡식"] = s.inv.get("곡식", 0) + n
        s.inv.setdefault("찧는", self.mill_time(s))
        s.miller = p.id
        self.structs_changed = True
        p.mills = getattr(p, "mills", 0) + 1
        if s.kind == "풍차":
            p.say(f"풍차 밑 확에 {item} {n}되를 부었다. 바람이 불면 날개가 돌며 공이가 찧는다." + (f" (주인에게 조가비 {fee})" if fee else ""), "good")
        elif s.kind == YEONJA:
            p.say(f"돌확에 {item} {n}되를 부었다. 말이 곁에 있으면 둥근 돌을 끌어 빙글빙글 돌린다." + (f" (주인에게 조가비 {fee})" if fee else ""), "good")
        else:
            p.say(f"확에 {item} {n}되를 부었다. 쿵덕, 쿵덕... 공이가 곡식을 찧는다." + (f" (주인에게 조가비 {fee})" if fee else ""), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 물레방아에 곡식을 찧는다.", p.x, p.y)
        return True

    def _cmd_mill_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind not in MILLS or s.inv.get("가루", 0) < 1:
            return p.say("방아에 찧어 둔 가루가 없다.")
        n = s.inv.pop("가루")
        got = p.add("가루", n)
        if got < n:
            s.inv["가루"] = n - got
        self.structs_changed = True
        if got:
            p.flour = getattr(p, "flour", 0) + got
            p.say(f"보드라운 가루 {got}되를 퍼 담았다!", "good")
        else:
            p.say("가방이 꽉 찼다.", "warn")
        return got > 0

    def _step_mill(self, dt):
        self._mill_acc += dt
        if self._mill_acc < 2.0:
            return
        step, self._mill_acc = self._mill_acc, 0.0
        for s in self.structs.values():
            if s.kind not in MILLS or s.inv.get("곡식", 0) < 1 or not self.mill_running(s):
                continue
            s.inv["찧는"] = s.inv.get("찧는", self.mill_time(s)) - step * self.motor_k(s, step)   # 전동기 (jeondong.py)
            if s.inv["찧는"] > 0:
                continue
            s.inv["곡식"] -= 1
            s.inv["가루"] = s.inv.get("가루", 0) + 1
            self.pc_ground(s)   # 풍차 (pungcha.py)
            self.motor_ground(s)   # 전동기 (jeondong.py)
            if s.kind == YEONJA:
                m = self.people.get(getattr(s, "miller", None) or s.owner)
                if m:
                    m.yeonja_flour = getattr(m, "yeonja_flour", 0) + 1
            if s.inv["곡식"] > 0:
                s.inv["찧는"] = self.mill_time(s)
            else:
                s.inv.pop("곡식", None)
                s.inv.pop("찧는", None)
                who = self.people.get(getattr(s, "miller", None) or s.owner)
                if who and who.active and dist(who.x, who.y, s.x, s.y) < 150:
                    who.out.append({"k": "good", "m": f"{s.kind}이(가) 곡식을 다 찧었다. 가루를 퍼 가자.", "x": s.x, "y": s.y})
            self.structs_changed = True
