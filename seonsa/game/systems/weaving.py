"""삼실과 그물 (열다섯째 장 "삼실과 그물").

- 강가 둔치에 키 큰 **삼**(자원 hemp)이 무리 지어 자란다. 베면 **삼 줄기**가 나온다.
- **물레**(Struct "물레", place "spin")에 삼 줄기 B["spin.stalks"]개를 걸면 B["spin.time"] 초 동안 돌아가
  **실** B["spin.yield"]타래가 나온다 (물레 짐 inv: "잣는" = 남은 초, "실" = 꺼낼 실, spinner = 건 사람).
- 실과 끈으로 **그물**(Struct "그물", place "net")을 떠서 강가에 친다. 강이 얼지 않았으면 그물엔
  그 토막의 물고기가 저절로 걸린다 (밤엔 더 잘 걸린다). 가득 차면(B["net.cap"]) 더 안 걸린다. 걸린 물고기는 살아 있어 상하지 않는다.
  물고기를 건질 때마다 그물이 조금씩 닳고(inv "질김"), 큰물(홍수)에 잠기면 크게 닳고 걸린 물고기를 잃는다 (낡았으면 떠내려간다). 겨울엔 언 강에 갇혀 못 쓴다.
"""
from ..config import B
from ..terrain import dist, river_x, river_w

SPIN, NET = "물레", "그물"


class WeavingSystem:
    COMMANDS = {
        "spin_put": ("_cmd_spin_put", True),
        "spin_take": ("_cmd_spin_take", True),
        "net_take": ("_cmd_net_take", True),
    }

    def init_weaving(self):
        self._weave_acc = 0.0

    # ── 그물 칠 자리: 강가 ──
    def net_check_place(self, p):
        if self.river_frozen:
            return "강이 꽁꽁 얼었다. 그물은 얼음이 녹은 뒤에 치자."
        edge = abs(p.x - river_x(p.y)) - river_w(p.y) / 2
        if edge > B["net.bank"]:
            return f"그물은 강가({int(B['net.bank'])}m 안)에 쳐야 한다."
        for s in self.structs.values():
            if s.kind == NET and abs(s.y - p.y) < B["net.gap"]:
                return f"곁에 이미 그물이 있다. 강을 따라 {int(B['net.gap'])}m 넘게 떨어져 치자."
        return None

    # ── 물레 ──
    def _cmd_spin_put(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != SPIN:
            return p.say("물레 곁에서 실을 자을 수 있다.")
        if s.inv.get("잣는", 0) > 0:
            return p.say("물레가 이미 돌고 있다.")
        n = int(B["spin.stalks"])
        if p.inv.get("삼 줄기", 0) < n:
            return p.say(f"삼 줄기 {n}개가 있어야 물레에 걸 수 있다. 강가 둔치의 키 큰 삼을 베자.")
        p.take("삼 줄기", n)
        s.inv["잣는"] = B["spin.time"]
        s.spinner = p.id
        self.structs_changed = True
        p.spins = getattr(p, "spins", 0) + 1
        p.say("삼 껍질을 가늘게 찢어 물레에 걸었다. 바퀴가 윙윙 돌며 실이 꼬인다.", "good")
        return True

    def _cmd_spin_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != SPIN or s.inv.get("실", 0) < 1:
            return p.say("물레에 감긴 실이 없다.")
        n = s.inv.pop("실")
        got = p.add("실", n)
        if got < n:
            s.inv["실"] = n - got
        self.structs_changed = True
        if got:
            p.threads = getattr(p, "threads", 0) + got
            p.say(f"물레에서 질긴 삼실 {got}타래를 감아 냈다!", "good")
        else:
            p.say("가방이 꽉 찼다. 짐을 덜고 실을 감아 내자.")   # 재미 시험: 꽉 찬 가방이면 말없이 실패해 물레 앞에서 세 시간
        return got > 0

    # ── 그물 ──
    def _cmd_net_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != NET:
            return p.say("그물 곁에서 건질 수 있다.")
        if not self.may_use(p, s):
            return p.say("남의 그물이다.")
        n = int(s.inv.get("물고기", 0))
        if n < 1:
            return p.say("그물이 비었다. 물살에 맡겨 두자 (밤에 더 잘 걸린다).")
        got = p.add("물고기", n)
        if got < 1:
            return p.say("가방이 꽉 찼다.", "warn")
        s.inv["물고기"] = n - got
        if not s.inv["물고기"]:
            del s.inv["물고기"]
        s.inv["질김"] = round(s.inv.get("질김", 100.0) - B["net.wear"] * got, 1)
        p.net_fish = getattr(p, "net_fish", 0) + got
        p.fish_caught = getattr(p, "fish_caught", 0) + got
        p.out.append({"k": "got", "m": f"+물고기 {got}", "item": "물고기"})
        msg_ = f"그물을 끌어 올렸다. 물고기 {got}마리가 펄떡인다!"
        if s.inv["질김"] <= 0:
            del self.structs[s.id]
            msg_ += " 낡은 그물이 끝내 찢어졌다. 새로 떠야 한다."
        elif s.inv["질김"] < 30:
            msg_ += " 그물코가 군데군데 해졌다."
        self.structs_changed = True
        p.say(msg_, "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 그물에서 물고기를 건졌다.", p.x, p.y)
        return True

    def _step_weaving(self, dt):
        self._weave_acc += dt
        if self._weave_acc < 2.0:
            return
        step, self._weave_acc = self._weave_acc, 0.0
        for s in list(self.structs.values()):
            if s.kind == SPIN and s.inv.get("잣는", 0) > 0:
                s.inv["잣는"] = max(0.0, s.inv["잣는"] - step)
                if s.inv["잣는"] <= 0:
                    s.inv.pop("잣는", None)
                    s.inv["실"] = s.inv.get("실", 0) + int(B["spin.yield"])
                    self.structs_changed = True
                    who = self.people.get(getattr(s, "spinner", None) or s.owner)
                    if who and who.active:
                        who.out.append({"k": "good", "m": "물레가 멈췄다. 실이 가득 감겼다! 물레에서 실을 감아 내자.", "x": s.x, "y": s.y})
            elif s.kind == NET:
                self._step_net(s, step)

    def _step_net(self, s, step):
        if self.flood > 0.5 and self.flooded(s.x, s.y):
            # 재미 시험: r34 386일째 — 강가에만 치는 그물이 큰물마다 통째로 떠내려가 실 4·끈 2를 처음부터 다시 (물레·삼 베기 반나절)
            # → 큰물 한 번에 질김 net.flood_wear 만 닳고 걸린 물고기는 빠져나간다. 낡은 그물만 떠내려간다
            if s.__dict__.get("_flood_hit"):
                return
            s.__dict__["_flood_hit"] = True
            s.inv.pop("물고기", None)
            s.inv["질김"] = round(s.inv.get("질김", 100.0) - B["net.flood_wear"], 1)
            self.structs_changed = True
            o = self.people.get(s.owner)
            if s.inv["질김"] <= 0:
                del self.structs[s.id]
                if o and o.active:
                    o.out.append({"k": "warn", "m": "큰물에 낡은 그물이 떠내려갔다! 비가 그치면 새로 치자."})
            elif o and o.active:
                o.out.append({"k": "warn", "m": "큰물이 그물을 휘감았다. 걸린 물고기는 빠져나갔지만 그물은 말뚝에 남았다."})
            return
        s.__dict__.pop("_flood_hit", None)
        if self.river_frozen:
            return
        have = s.inv.get("물고기", 0)
        if have >= B["net.cap"]:
            return
        left = self.fish_left(s.y)
        if left < 1:
            return
        rate = B["net.rate"] * (left / max(1, B["fish.stock"]))
        if self.dark > 0.45:
            rate *= B["net.night"]
        if self.rng.random() < rate * step / 60.0:
            s.inv["물고기"] = have + 1
            self.fish_stock[self._fish_seg(s.y)] = left - 1
            self.structs_changed = True
            if have + 1 >= B["net.cap"]:
                o = self.people.get(s.owner)
                if o and o.active and dist(o.x, o.y, s.x, s.y) < 120:
                    o.out.append({"k": "info", "m": "그물이 물고기로 묵직하다. 건지러 가자.", "x": s.x, "y": s.y})
