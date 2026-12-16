"""벌통 치기 (일흔둘째 장 "벌통 치기").

- 통나무 속을 파내고 밀랍을 발라 마른풀로 덮은 **벌통**(Struct "벌통", place "beebox")을 놓는다.
  겨울이 아니면 B["beebox.settle"] 초 뒤 떠돌던 벌 떼가 밀랍 냄새를 맡고 깃든다 (짐 "벌": 1).
- 벌이 든 벌통엔 겨울 아니면 B["beebox.honey_time"] 초마다 꿀이 한 덩이씩 고인다 (짐 "꿀", 최대 B["beebox.cap"]).
- 꿀 뜨기(beebox_take): 연기(횃불·밀초·타는 불 5m 안, honey.hive_smoked)가 있으면 고인 꿀을 다 뜨고 B["hive.wax_chance"] 로 밀랍도.
  연기 없이 뜨면 쏘이고(B["hive.sting"]) 꿀 한 덩이만 건진다.
- 기록: beebox_takes, beebox_honey.
"""
from ..config import B
from ..terrain import dist

BOX = "벌통"


class BeeboxSystem:
    COMMANDS = {
        "beebox_take": ("_cmd_beebox_take", True),
    }

    def init_beebox(self):
        self._bee_acc = 0.0

    def _step_beebox(self, dt):
        self._bee_acc += dt
        if self._bee_acc < 1.0:
            return
        step, self._bee_acc = self._bee_acc, 0.0
        if self.season == "겨울":
            return
        for s in self.structs.values():
            if s.kind != BOX:
                continue
            if not s.inv.get("벌"):
                s.inv["벌집듦"] = s.inv.get("벌집듦", 0) + step
                if s.inv["벌집듦"] >= B["beebox.settle"]:
                    s.inv.pop("벌집듦", None)
                    s.inv["벌"] = 1
                    s.inv["고임"] = 0
                    self.structs_changed = True
                    o = self.people.get(s.owner)
                    if o and o.active and not o.bot:
                        o.say("윙윙… 벌 떼가 벌통에 깃들었다! 꽃 피는 철이면 꿀이 고일 것이다.", "good")
                continue
            if s.inv.get("꿀", 0) >= B["beebox.cap"]:
                continue
            s.inv["고임"] = s.inv.get("고임", 0) + step * self.memil_bee(s) * self.fbed_bee(s) * self.ckk_bee(s)   # 메밀꽃 (memil.py), 꽃밭 (kkotbat.py)
            if s.inv["고임"] >= B["beebox.honey_time"]:
                s.inv["고임"] = 0
                s.inv["꿀"] = s.inv.get("꿀", 0) + 1
                self.structs_changed = True

    def _cmd_beebox_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != BOX:
            return p.say("벌통 곁에서 꿀을 뜰 수 있다.")
        if not self.may_use(p, s):
            return p.say("남의 벌통이다.")
        if not s.inv.get("벌"):
            return p.say("아직 벌이 들지 않았다. 기다리자.")
        n = int(s.inv.get("꿀", 0))
        if n <= 0:
            return p.say("아직 꿀이 고이지 않았다.")
        if not self.hive_smoked(p):
            p.hp = max(1.0, p.hp - B["hive.sting"])
            p.hive_stings = getattr(p, "hive_stings", 0) + 1
            n = 1
            p.say("앗, 따가워! 연기 없이 벌통을 열었다가 마구 쏘였다. 꿀 한 덩이만 건졌다. 불 곁이나 횃불을 들고 뜨자.", "danger")
            p.out.append({"k": "fx", "fx": "hurt", "x": p.x, "y": p.y})
        got = max(0, p.add("꿀", n))
        s.inv["꿀"] = s.inv.get("꿀", 0) - got
        self.structs_changed = True
        if got:
            p.out.append({"k": "got", "m": f"+꿀 {got}", "item": "꿀"})
            p.beebox_takes = getattr(p, "beebox_takes", 0) + 1
            p.beebox_honey = getattr(p, "beebox_honey", 0) + got
            if self.hive_smoked(p):
                if self.rng.random() < B["hive.wax_chance"] and p.add("밀랍"):
                    p.out.append({"k": "got", "m": "+밀랍", "item": "밀랍"})
                p.say(f"연기를 쐬어 벌을 달래고 벌통에서 꿀 {got}덩이를 떴다. 숲까지 안 가도 된다!", "good")
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 벌통에서 꿀을 떴다.", p.x, p.y)
        return True
