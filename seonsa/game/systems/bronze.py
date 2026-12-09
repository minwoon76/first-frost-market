"""청동 (스물두째 장 "청동을 부어").

- 강 **건너편** 바위 둔덕에 희끗한 **주석돌**(자원 tin)이 있다. 이쪽 기슭엔 없다: 다리로(또는 강을 헤엄쳐) 건너야 한다.
- 진흙으로 빚어 구운 **거푸집**을 가지고 가마에 구리 B["bronze.copper"], 주석돌 B["bronze.tin"], 장작 B["kiln.wood"]를 넣으면
  (명령 kiln_cast) B["bronze.time"] 초 뒤 **청동** 한 덩이가 나온다. 가마 짐 inv: "굽는" = 남은 초, "붓는" = 1 (청동을 붓는 중),
  "청동" = 꺼낼 청동. 꺼내기는 kiln_take 가 구리와 함께 맡는다.
- 청동으로 **청동 검**(호랑이에게 가장 세다)과 **청동 거울**(명령 mirror_flash)을 만든다.
  해가 비치는 낮(비·눈 아님)에 거울을 비추면 B["mirror.range"] 안 사람들이 기뻐하고(joy), 다가오던 호랑이는 눈이 부셔 달아난다.
  한 번 비추면 B["mirror.cooldown"] 초 쉰다. 다른 사람이 본 번은 mirror_seen 으로 센다.
"""
from ..config import B
from ..terrain import dist

KILN = "가마"


class BronzeSystem:
    COMMANDS = {
        "kiln_cast": ("_cmd_kiln_cast", True),
        "mirror_flash": ("_cmd_mirror_flash", True),
    }

    def _cmd_kiln_cast(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != KILN:
            return p.say("가마 곁에서 청동을 부을 수 있다.")
        if s.inv.get("굽는", 0) > 0:
            return p.say("가마가 이미 뜨겁게 타고 있다.")
        if not p.has("거푸집"):
            return p.say("쇳물을 부을 거푸집이 있어야 한다.")
        cu, tin, wood = B["bronze.copper"], B["bronze.tin"], B["kiln.wood"]
        fuel = self.kiln_fuel(p, wood)   # 장작이 모자라면 숯으로 (charcoal.py)
        if p.inv.get("구리", 0) < cu or p.inv.get("주석돌", 0) < tin or not fuel:
            return p.say(f"구리 {cu}, 주석돌 {tin}, 장작 {wood}(숯이면 그 절반)이 있어야 청동을 부을 수 있다.")
        (fu, fn), mult = fuel
        p.take("구리", cu)
        p.take("주석돌", tin)
        p.take(fu, fn)
        s.inv["굽는"] = B["bronze.time"] * mult
        s.inv["붓는"] = 1
        s.smelter = p.id
        self.structs_changed = True
        p.bronze_casts = getattr(p, "bronze_casts", 0) + 1
        p.say("구리와 주석돌을 함께 넣고 거푸집을 곁에 댔다. 불길이 푸르스름하게 바뀐다.", "good")
        self.broadcast("", "sound", s.x, s.y, 30, snd="fire")
        return True

    def bronze_done(self, s, who):
        """가마가 식을 때 kiln._step_kiln 이 부른다: 청동을 붓는 중이었으면 True (구리 대신 청동)"""
        if not s.inv.pop("붓는", None):
            return False
        s.inv["청동"] = s.inv.get("청동", 0) + 1
        if who and who.active:
            who.out.append({"k": "good", "m": "거푸집에서 누런 청동이 굳었다! 가마에서 꺼내자.", "x": s.x, "y": s.y})
        if not getattr(self, "_first_bronze", False):
            self._first_bronze = True
            self.broadcast(f"{who.name if who else '누군가'}이(가) 처음으로 청동을 부어 냈다. 구리보다 단단하고 누렇게 빛난다.", "legend")
        return True

    def _cmd_mirror_flash(self, p, msg):
        if not p.has("청동 거울"):
            return p.say("청동 거울이 있어야 한다.")
        if self.dark > 0.3:
            return p.say("해가 있어야 거울이 빛난다.")
        if getattr(self, "weather", None) in ("rain", "storm", "snow"):
            return p.say("구름이 짙어 거울에 햇빛이 비치지 않는다.")
        if self.t < getattr(p, "mirror_at", -1e9):
            return p.say("거울이 아직 뜨겁다. 조금 있다가 다시 비추자.")
        p.mirror_at = self.t + B["mirror.cooldown"]
        p.mirror_flashes = getattr(p, "mirror_flashes", 0) + 1
        seen = 0
        for o in self.people.values():
            if o is p or not o.active or dist(o.x, o.y, p.x, p.y) > B["mirror.range"]:
                continue
            seen += 1
            o.joy = max(getattr(o, "joy", 0.0), B["mirror.joy"])
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}의 청동 거울에 햇빛이 번쩍! 눈이 부시고 마음이 환해진다.", "who": p.id})
        scared = 0
        for tg in self.tigers.values():
            if tg.state in ("home", "waking", "trapped"):
                continue
            if dist(tg.x, tg.y, p.x, p.y) < B["mirror.range"]:
                self._tiger_flee(tg, p, B["mirror.flee"])
                tg.target = None
                scared += 1
        if seen:
            p.mirror_seen = getattr(p, "mirror_seen", 0) + seen
            p.joy = max(getattr(p, "joy", 0.0), B["mirror.joy"])
        p.say("거울을 해에 비추자 둥근 빛이 번쩍 날아간다." + (f" 이웃 {seen}명이 눈부신 빛을 보았다." if seen else " 보는 이가 없다.")
              + (" 숲 속에서 호랑이가 눈이 부셔 달아난다!" if scared else ""), "good" if seen or scared else "")
        self.broadcast("", "sound", p.x, p.y, 25, snd="chime")
        return True
