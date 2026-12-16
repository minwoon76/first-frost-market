"""베틀과 삼베 (열여덟째 장 "베틀과 삼베").

- 물레로 자은 **실**을 **베틀**(Struct "베틀", place "loom")에 B["loom.threads"]타래 걸면 B["loom.time"] 초 동안
  북이 오가며 **삼베** B["loom.yield"]필이 짜인다 (베틀 짐 inv: "짜는" = 남은 초, "삼베" = 꺼낼 필, weaver = 건 사람).
- 삼베로 **삼베 자루**(짐을 B["cloth.sack"]개 더 든다)와 **삼베옷**(비에 젖어도 덜 춥다: cold.wet 의 몫을 cloth.wet 배로)을 짓는다.
- 삼베옷을 이웃(주민)에게 지어 주면 고마워하며 입는다. 마을 없는 주민은 B["cloth.gift_join"] 확률로 내 마을에 들어온다.
"""
from ..config import B

LOOM = "베틀"


class LoomSystem:
    COMMANDS = {
        "loom_put": ("_cmd_loom_put", True),
        "loom_take": ("_cmd_loom_take", True),
    }

    def init_loom(self):
        self._loom_acc = 0.0

    def _cmd_loom_put(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != LOOM:
            return p.say("베틀 곁에서 베를 짤 수 있다.")
        if s.inv.get("짜는", 0) > 0:
            return p.say("베틀에 이미 날실이 걸려 있다.")
        n = int(B["loom.threads"])
        if p.inv.get("실", 0) < n:
            return p.say(f"실 {n}타래가 있어야 베를 짤 수 있다. 물레로 실을 잣자.")
        p.take("실", n)
        s.inv["짜는"] = B["loom.time"]
        s.weaver = p.id
        self.structs_changed = True
        p.weaves = getattr(p, "weaves", 0) + 1
        p.say("날실을 팽팽히 걸었다. 북이 오가며 씨실이 한 올씩 쌓인다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 베틀에 앉아 베를 짠다.", p.x, p.y)
        return True

    def _cmd_loom_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != LOOM or s.inv.get("삼베", 0) < 1:
            return p.say("베틀에 다 짠 삼베가 없다.")
        n = s.inv.pop("삼베")
        got = p.add("삼베", n)
        if got < n:
            s.inv["삼베"] = n - got
        self.structs_changed = True
        if got:
            p.cloths = getattr(p, "cloths", 0) + got
            p.say(f"베틀에서 삼베 {got}필을 끊어 냈다! 까슬까슬하고 질기다.", "good")
        else:
            p.say("가방이 꽉 찼다.", "warn")
        return got > 0

    def _step_loom(self, dt):
        self._loom_acc += dt
        if self._loom_acc < 2.0:
            return
        step, self._loom_acc = self._loom_acc, 0.0
        for s in self.structs.values():
            if s.kind != LOOM or s.inv.get("짜는", 0) <= 0:
                continue
            s.inv["짜는"] = max(0.0, s.inv["짜는"] - step * self.motor_k(s, step))   # 전동기 (jeondong.py)
            if s.inv["짜는"] <= 0:
                s.inv.pop("짜는", None)
                s.inv["삼베"] = s.inv.get("삼베", 0) + int(B["loom.yield"])
                self.structs_changed = True
                who = self.people.get(getattr(s, "weaver", None) or s.owner)
                if who and who.active:
                    who.out.append({"k": "good", "m": "베틀이 멈췄다. 삼베 한 필이 다 짜였다! 끊어 내자.", "x": s.x, "y": s.y})

    # ── 옷 선물: social._give 가 부른다 ──
    def cloth_gift(self, p, o, item):
        if item != "삼베옷":
            return
        p.cloth_gifts = getattr(p, "cloth_gifts", 0) + 1
        if not o.bot:
            return
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 3
        v = self.villages.get(getattr(p, "village", None))
        if v and not getattr(o, "village", None) and o.id not in v["banned"] and self.rng.random() < B["cloth.gift_join"]:
            v["members"].add(o.id)
            o.village = v["id"]
            self.structs_changed = True
            p.out.append({"k": "good", "m": f"{self.label_for(p, o)}이(가) 새 옷을 입고 '{v['name']}'에서 함께 살겠다고 한다!"})
