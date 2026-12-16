"""화분 (사백쉰한째 장 "화분").

- 토기 1, 진흙 1, 씨앗 1 → 화분. 내 집 곁(B["hwa.reach"]m)에서 쓰면(items._use) 문가에 놓는다 (집 inv "화분"·"화분물"=물 준 날·"화분자람").
- 물 주기(hwa_water{id}): 화분 놓인 집 곁에서 물 토기 1 (토기는 돌려받는다). 하루 한 번이면 넉넉하다.
- 동틀 녘마다: 물 준 지 B["hwa.dry"]일이 넘으면 말라 죽는다 (hwa_withered). 아니면 한 뼘씩 자라
  B["hwa.grow"]일째 꽃이 핀다 (집 inv "화분꽃"). 겨울엔 자라지 않지만 잎은 푸르다.
- 꽃이 핀 화분 집 B["hwa.r"]m 안에서 아침을 맞으면 기쁘다 (B["hwa.joy"], hwa_morn).
  사무실 창가에 두고 물 주던 그 화분. 돌볼 것이 있으면 하루가 버텨진다.
- 기록: hwa_made, hwa_set, hwa_waters, hwa_blooms, hwa_withered, hwa_morn.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

POT, WATER = "화분", "물 토기"


class HwabunSystem:
    COMMANDS = {"hwa_water": ("_cmd_hwa_water", True)}

    def hwa_made(self, p, name):
        if name == POT:
            p.hwa_made = getattr(p, "hwa_made", 0) + 1

    def _hwa_homes(self):
        return [s for s in self.structs.values() if s.inv.get(POT) and struct_role(s.kind) == "shelter"]

    def hwa_own(self, p):
        for s in self._hwa_homes():
            if s.owner == p.id:
                return s
        return None

    def hwa_dry(self, s):
        return self.day_no - int(s.inv.get("화분물", self.day_no))

    def hwa_use(self, p):
        """items._use: 화분을 내 집 문가에 놓는다."""
        if not p.has(POT):
            return
        home, bd = None, B["hwa.reach"]
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                d = dist(s.x, s.y, p.x, p.y)
                if d <= bd:
                    home, bd = s, d
        if home is None:
            return p.say("내 집 곁에서 문가에 놓는다.")
        if home.inv.get(POT):
            return p.say("이 집 문가엔 벌써 화분이 있다.")
        p.take(POT)
        home.inv[POT] = 1
        home.inv["화분물"] = self.day_no - 1   # 갓 놓은 흙은 말라 있다: 첫 물부터
        home.inv["화분자람"] = 0
        home.inv.pop("화분꽃", None)
        self.structs_changed = True
        p.hwa_set = getattr(p, "hwa_set", 0) + 1
        p.say("문가 볕 드는 자리에 화분을 놓았다. 사무실 창가 그 화분처럼, 흙이 말라 있다. 물 토기로 첫 물을 주자. 날마다 주고, 사흘 넘게 굶기면 말라 죽는다.", "good")
        return True

    def _cmd_hwa_water(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["hwa.reach"]) if msg.get("id") is not None else None
        if s is None:
            for h in self._hwa_homes():
                if dist(h.x, h.y, p.x, p.y) <= B["hwa.reach"]:
                    s = h
                    break
        if s is None or not s.inv.get(POT):
            return p.say("화분 곁에서 물을 준다.")
        if self.hwa_dry(s) <= 0:
            return p.say("오늘은 벌써 물을 줬다. 흙이 촉촉하다.")
        if not p.inv.get(WATER):
            return p.say("물 토기가 있어야 물을 준다. 강가에서 토기에 물을 길어 오자.", "warn")
        p.take(WATER, 1)
        p.add("토기", 1)
        s.inv["화분물"] = self.day_no
        self.structs_changed = True
        p.hwa_waters = getattr(p, "hwa_waters", 0) + 1
        if s.owner != p.id:
            o = self.people.get(s.owner)
            if o is not None and o.active and not o.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 우리 집 화분에 물을 줬다."})
        p.say("화분에 물을 듬뿍 줬다. 흙이 까맣게 젖고 잎이 고개를 든다.", "good")
        return True

    def _step_hwabun(self, dt):
        if self.was_night or self.dark > 0.5 or getattr(self, "_hwa_day", None) == self.day_no:
            return
        self._hwa_day = self.day_no
        changed = False
        for s in self._hwa_homes():
            o = self.people.get(s.owner)
            if self.hwa_dry(s) > B["hwa.dry"]:
                for k in (POT, "화분물", "화분자람", "화분꽃"):
                    s.inv.pop(k, None)
                changed = True
                if o is not None:
                    o.hwa_withered = getattr(o, "hwa_withered", 0) + 1
                    if o.active and not o.bot:
                        o.out.append({"k": "warn", "m": "문가 화분이 바싹 말라 죽었다. 물을 너무 오래 못 줬다..."})
                continue
            if self.season != "겨울" and not s.inv.get("화분꽃"):
                s.inv["화분자람"] = int(s.inv.get("화분자람", 0)) + 1
                changed = True
                if s.inv["화분자람"] >= B["hwa.grow"]:
                    s.inv["화분꽃"] = 1
                    if o is not None:
                        o.hwa_blooms = getattr(o, "hwa_blooms", 0) + 1
                        if o.active and not o.bot:
                            o.out.append({"k": "legend", "m": "아침에 보니 문가 화분에 꽃이 피었다! 씨앗 한 알이 여기까지 왔다."})
            if s.inv.get("화분꽃") and o is not None and o.alive and o.present and not o.bot and dist(o.x, o.y, s.x, s.y) <= B["hwa.r"]:
                o.joy = max(getattr(o, "joy", 0.0), B["hwa.joy"])
                o.hwa_morn = getattr(o, "hwa_morn", 0) + 1
                o.say("아침 볕에 문가 화분 꽃잎이 반짝인다. 오늘 하루도 해 보자.", "good")
        if changed:
            self.structs_changed = True
