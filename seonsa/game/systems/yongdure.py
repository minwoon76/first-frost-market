"""용두레 (삼백열넷째 장 "용두레").

- 용두레(장작 2 + 끈 2, 돌도끼): 통나무를 배 모양으로 파낸 큰 두레박을 세 발 장대에 매달아 그네처럼 흔들어 물을 퍼 올린다.
- 강가(강에서 B["yd.bank"]m 안) 밭 곁에서 물을 퍼 댄다 (명령 yd_scoop{id}, 행동 B["yd.time"]초, 가방에 용두레):
  토기 없이 그 밭 물기가 B["yd.water"] 오르고, 곁(B["yd.spread"]m) 다른 밭들도 절반씩 젖는다. 마름은 가신다.
- 남의 밭에 퍼 줘도 된다. 가뭄(기우제)에 강가 밭을 한꺼번에 살린다.
- 기록: yd_scoops (퍼 댄 번), yd_fields (적신 밭 수).
"""
from ..config import B
from ..terrain import dist
from .farming import water

YD = "용두레"


class YongdureSystem:
    COMMANDS = {"yd_scoop": ("_cmd_yd_scoop", True)}

    def _cmd_yd_scoop(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != "밭":
            return p.say("밭 곁에서 물을 퍼 댄다.")
        if not p.has(YD):
            return p.say("용두레가 없다. 장작 2, 끈 2로 만들자 (돌도끼).")
        if not self.near_river(s.x, s.y, B["yd.bank"]):
            return p.say(f"용두레는 강가(강에서 {int(B['yd.bank'])}m 안) 밭이라야 물이 닿는다.")
        if water(s) >= 95:
            return p.say("밭이 벌써 흠뻑 젖었다.")
        self._set_action(p, "yongdure", B["yd.time"], {"sid": s.id})
        return True

    def _finish_yongdure(self, p, a):
        s = self.structs.get(a.get("sid"))
        if not s or s.kind != "밭" or not p.has(YD):
            return False
        n = 0
        for f in list(self.structs.values()):
            if f.kind != "밭":
                continue
            if f is s:
                add = B["yd.water"]
            elif dist(f.x, f.y, s.x, s.y) <= B["yd.spread"]:
                add = B["yd.water"] * 0.5
            else:
                continue
            f.inv["물"] = round(min(100.0, water(f) + add), 1)
            f.inv["마름"] = 0
            n += 1
        self.structs_changed = True
        p.yd_scoops = getattr(p, "yd_scoops", 0) + 1
        p.yd_fields = getattr(p, "yd_fields", 0) + n
        o = self.people.get(s.owner)
        if o is not None and o is not p and o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        tail = f" 곁 밭 {n - 1}곳도 젖었다." if n > 1 else ""
        p.say(f"용두레를 그네처럼 흔들어 강물을 철썩철썩 퍼 올렸다. 밭고랑에 물이 찰랑인다 (물기 {int(s.inv['물'])}).{tail}", "good")
        return True
