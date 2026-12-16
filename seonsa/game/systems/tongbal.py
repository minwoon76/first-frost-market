"""통발 (아흔여섯째 장 "통발").

- 나뭇가지를 끈으로 엮은 **통발**(Struct "통발", place "tongbal": 나뭇가지 4, 끈 2, 돌날)을 강가(B["tongbal.bank"]m 안)에 담근다.
  통발끼리는 강을 따라 B["tongbal.gap"]m 넘게 띄운다.
- 미끼(열매·비지·뼈·생고기 하나)를 넣으면(tongbal_bait) 그 냄새에 물고기와 **가재**가 들어온다.
  그물과 달리 **겨울에도** 얼음 밑에서 걸린다(B["tongbal.winter"]배). 밤엔 더 잘 든다. 미끼는 들 때마다 B["tongbal.eat"] 확률로 먹힌다.
- tongbal_take 로 건진다. 가재는 날로는 비리다: 불에 구우면 **가재 구이**.
- 기록: tongbal_baits, tongbal_fish, tongbal_crayfish, tongbal_winter(겨울에 건진 수).
"""
from ..config import B
from ..terrain import river_x, river_w

TONG = "통발"
BAITS = ("열매", "비지", "뼈", "생고기")


class TongbalSystem:
    COMMANDS = {
        "tongbal_bait": ("_cmd_tongbal_bait", True),
        "tongbal_take": ("_cmd_tongbal_take", True),
    }

    def init_tongbal(self):
        self._tong_acc = 0.0

    def tongbal_check_place(self, p):
        edge = abs(p.x - river_x(p.y)) - river_w(p.y) / 2
        if edge > B["tongbal.bank"]:
            return f"통발은 강가({int(B['tongbal.bank'])}m 안)에 담가야 한다."
        for s in self.structs.values():
            if s.kind == TONG and abs(s.y - p.y) < B["tongbal.gap"]:
                return f"곁에 이미 통발이 있다. 강을 따라 {int(B['tongbal.gap'])}m 넘게 떨어져 담그자."
        return None

    def _cmd_tongbal_bait(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != TONG:
            return p.say("통발 곁에서 미끼를 넣는다.")
        if not self.may_use(p, s):
            return p.say("남의 통발이다.")
        if s.inv.get("미끼"):
            return p.say("통발에 이미 미끼가 들어 있다.")
        bait = msg.get("item") if msg.get("item") in BAITS and p.inv.get(msg.get("item")) else next((b for b in BAITS if p.inv.get(b)), None)
        if not bait:
            return p.say("미끼가 없다. 열매·비지·뼈·생고기 하나면 된다.")
        p.take(bait, 1)
        s.inv["미끼"] = 1
        self.structs_changed = True
        p.tongbal_baits = getattr(p, "tongbal_baits", 0) + 1
        frozen = " 얼음 밑으로 밀어 넣었다." if self.river_frozen else ""
        p.say(f"통발 속에 {bait}을(를) 매달았다.{frozen} 냄새를 맡고 들어오면 못 나간다.", "good")
        return True

    def _cmd_tongbal_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != TONG:
            return p.say("통발 곁에서 건진다.")
        if not self.may_use(p, s):
            return p.say("남의 통발이다.")
        fish, cray = int(s.inv.get("물고기", 0)), int(s.inv.get("가재", 0))
        if fish + cray < 1:
            return p.say("통발이 비었다." + ("" if s.inv.get("미끼") else " 미끼부터 넣자."))
        got_f = max(0, p.add("물고기", fish)) if fish else 0
        got_c = max(0, p.add("가재", cray)) if cray else 0
        if got_f + got_c < 1:
            return p.say("가방이 꽉 찼다.", "warn")
        for k, n, g in (("물고기", fish, got_f), ("가재", cray, got_c)):
            if n - g > 0:
                s.inv[k] = n - g
            else:
                s.inv.pop(k, None)
        p.tongbal_fish = getattr(p, "tongbal_fish", 0) + got_f
        p.tongbal_crayfish = getattr(p, "tongbal_crayfish", 0) + got_c
        p.fish_caught = getattr(p, "fish_caught", 0) + got_f
        if self.season == "겨울":
            p.tongbal_winter = getattr(p, "tongbal_winter", 0) + got_f + got_c
        what = " · ".join(x for x in (f"물고기 {got_f}" if got_f else "", f"가재 {got_c}" if got_c else "") if x)
        p.out.append({"k": "got", "m": f"+{what}", "item": "가재" if got_c else "물고기"})
        self.structs_changed = True
        tip = " 가재는 불에 구워 먹자." if got_c else ""
        p.say(f"통발을 건져 올렸다. {what}!{tip}" + ("" if s.inv.get("미끼") else " 미끼가 다 먹혔다."), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 통발을 건졌다.", p.x, p.y)
        return True

    def _step_tongbal(self, dt):
        self._tong_acc += dt
        if self._tong_acc < 2.0:
            return
        step, self._tong_acc = self._tong_acc, 0.0
        for s in list(self.structs.values()):
            if s.kind != TONG or not s.inv.get("미끼"):
                continue
            if self.flood > 0.5 and self.flooded(s.x, s.y):
                del self.structs[s.id]
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active:
                    o.out.append({"k": "warn", "m": "큰물에 통발이 떠내려갔다!"})
                continue
            if s.inv.get("물고기", 0) + s.inv.get("가재", 0) >= B["tongbal.cap"]:
                continue
            rate = B["tongbal.rate"]
            if self.river_frozen:
                rate *= B["tongbal.winter"]
            if self.dark > 0.45:
                rate *= B["tongbal.night"]
            if self.rng.random() < rate * step / 60.0:
                k = "가재" if self.rng.random() < B["tongbal.crayfish"] else "물고기"
                s.inv[k] = s.inv.get(k, 0) + 1
                if self.rng.random() < B["tongbal.eat"]:
                    s.inv.pop("미끼", None)
                self.structs_changed = True
