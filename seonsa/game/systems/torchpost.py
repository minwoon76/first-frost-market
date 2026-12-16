"""횃대 (일흔여섯째 장 "횃대").

- 돌무더기에 긴 장대를 세우고 끝에 관솔을 묶은 **횃대**(Struct "횃대", place "torchpost").
- 횃대에 불 붙이기(torchpost_light): 장작 B["torchpost.wood"]개와 불씨(라이터·부싯돌·횃불, 아니면 6m 안 모닥불)가 있으면
  B["torchpost.burn"]초 동안 탄다 (짐 inv "불" = 남은 초). 비 오면 B["torchpost.rain"]배 빨리 닳고, 폭우엔 꺼진다.
- 타는 횃대 곁 B["torchpost.radius"] 안은 모닥불 빛처럼 맹수가 들어오지 못한다:
  is_safe("fire"), 호랑이 걸음(tiger._tiger_move), 멧돼지·곰이 덤비지 않는다. 집과 밭, 우물 사이 밤길을 밝힌다.
- 호랑이가 횃대 불빛에 막혀 물러서면 주인에게 하룻밤 횃대마다 한 번 알린다 (torchpost_wards).
- 기록: torchpost_lights, torchpost_wards, torchpost_best(한꺼번에 탄 내 횃대 수 최고).
"""
from ..config import B
from ..terrain import dist, WATER

POST = "횃대"


class TorchpostSystem:
    COMMANDS = {
        "torchpost_light": ("_cmd_torchpost_light", True),
    }

    def init_torchpost(self):
        self._tp_acc = 0.0

    def torchpost_check_place(self, p):
        if self.cell(p.x, p.y) == WATER:
            return "물속엔 횃대를 세울 수 없다."
        for s in self.structs.values():
            if s.kind == POST and dist(s.x, s.y, p.x, p.y) < B["torchpost.gap"]:
                return "곁에 이미 횃대가 있다. 조금 떨어져 세우자."
        return None

    def torchpost_lit(self, s):
        return s.kind in (POST, "전등") and s.inv.get("불", 0) > 0   # 전등 (jeondeung.py)도 같은 불빛

    def torchposts_lit(self):
        return [s for s in self.structs.values() if self.torchpost_lit(s)]

    def torchpost_at(self, x, y, extra=0.0):
        r = B["torchpost.radius"] + extra
        for s in self.structs.values():
            if self.torchpost_lit(s) and dist(s.x, s.y, x, y) < r:
                return s
        return None

    def _cmd_torchpost_light(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != POST:
            return p.say("횃대 곁에서 불을 붙일 수 있다.")
        wood = int(B["torchpost.wood"])
        if p.inv.get("장작", 0) < wood:
            return p.say(f"장작 {wood}개가 있어야 횃대 끝 관솔에 불을 붙인다.")
        if not (p.torch > 0 or p.has("라이터") or p.has("부싯돌") or p.has("횃불")
                or any(f.lit and f.fuel > 0 and dist(f.x, f.y, p.x, p.y) < 6 for f in self.fires.values())):
            return p.say("불씨가 없다. 부싯돌이나 횃불을 챙기거나 모닥불 곁에서 불을 옮기자.")
        if self.weather == "storm":
            return p.say("폭우에 불이 붙지 않는다.")
        p.take("장작", wood)
        was = s.inv.get("불", 0)
        s.inv["불"] = min(B["torchpost.burn"] * 2, was + B["torchpost.burn"])
        self.structs_changed = True
        p.torchpost_lights = getattr(p, "torchpost_lights", 0) + 1
        mine = sum(1 for o in self.torchposts_lit() if o.owner == p.id)
        if mine > getattr(p, "torchpost_best", 0):
            p.torchpost_best = mine
        left = round(s.inv["불"] / 60)
        if was > 0:
            p.say(f"횃대에 장작을 더 묶었다. {left}분은 더 탈 것 같다.", "good")
        else:
            p.say(f"횃대 끝에 불이 붙었다. 둘레 {int(B['torchpost.radius'])}m가 환하다. {left}분쯤 탈 것 같다."
                  + (f" 내 횃대 {mine}개가 밤길을 밝힌다." if mine >= 2 else ""), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 횃대에 불을 붙였다.", s.x, s.y)
        return True

    def _step_torchpost(self, dt):
        self._tp_acc += dt
        if self._tp_acc < 1.0:
            return
        step, self._tp_acc = self._tp_acc, 0.0
        w = getattr(self, "weather", None)
        for s in self.torchposts_lit():
            if s.kind == "전등":   # 전등은 비에도 꺼지지 않는다
                s.inv["불"] = max(0.0, s.inv["불"] - step)
                if s.inv["불"] <= 0:
                    s.inv.pop("불", None)
                    self.structs_changed = True
                    o = self.people.get(s.owner)
                    if o and o.active and dist(o.x, o.y, s.x, s.y) < 40:
                        o.out.append({"k": "", "m": "전등이 깜빡이다 꺼졌다. 전지가 다 됐다.", "x": s.x, "y": s.y})
                continue
            if w == "storm":
                s.inv.pop("불", None)
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and dist(o.x, o.y, s.x, s.y) < 40:
                    o.out.append({"k": "warn", "m": "폭우에 횃대 불이 꺼졌다.", "x": s.x, "y": s.y})
                continue
            burn = step * (B["torchpost.rain"] if w == "rain" else 1.0)
            s.inv["불"] = max(0.0, s.inv["불"] - burn)
            if s.inv["불"] <= 0:
                s.inv.pop("불", None)
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and dist(o.x, o.y, s.x, s.y) < 40:
                    o.out.append({"k": "", "m": "횃대 불이 사그라들었다.", "x": s.x, "y": s.y})

    def torchpost_push(self, tg, nx, ny):
        """호랑이 걸음: 타는 횃대 불빛 안으로는 들어가지 않는다. 밀어낸 자리를 돌려준다."""
        r = B["torchpost.radius"] + 0.5
        for s in self.torchposts_lit():
            fd = dist(nx, ny, s.x, s.y)
            if fd < r:
                nx = s.x + (nx - s.x) / max(fd, 0.01) * r
                ny = s.y + (ny - s.y) / max(fd, 0.01) * r
                self._torchpost_ward(s)
        return nx, ny

    def _torchpost_ward(self, s):
        if s.inv.get("막은 날") == self.day_no:
            return
        s.inv["막은 날"] = self.day_no
        o = self.people.get(s.owner)
        if not o:
            return
        o.torchpost_wards = getattr(o, "torchpost_wards", 0) + 1
        if o.active:
            o.out.append({"k": "good", "m": "횃대 불빛에 막혀 호랑이가 어둠 속으로 물러섰다.", "x": s.x, "y": s.y})
