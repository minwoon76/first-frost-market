"""참게잡이 (이백열셋째 장 "참게잡이").

- 가을밤(어둠 B["crab.dark"] 넘게) 강가에서 불빛을 비추면 알 낳으러 바다로 내려가던 참게가 불빛을 보고 기어 나온다.
  횃불을 들었거나 곁(B["crab.fire"]m)에 모닥불이 타야 한다. 낮엔 돌 밑에 숨어 안 나온다.
- 참게 잡기(crab_catch, FINISH "crab"): B["crab.time"]초 동안 비추고 줍는다. B["crab.tries"]번 저마다 B["crab.chance"] 확률로 한 마리.
  B["crab.pinch"] 확률로 집게에 물려 체력 B["crab.hurt"]를 잃는다. 하룻밤 B["crab.night_max"]마리까지.
- 구운 참게(레시피, 참게 2, 불): 껍데기째 바삭하게. 게장(레시피, 참게 3 + 소금 1, 토기): 오래 두고 먹는 밥도둑.
- 기록: crab_caught, crab_nights, crab_pinched, crab_night, crab_tonight, crab_gejang, crab_roasted.
"""
from ..config import B
from ..terrain import WATER, dist

CRAB = "참게"


class ChamgeSystem:
    COMMANDS = {
        "crab_catch": ("_cmd_crab_catch", True),
    }

    def crab_season(self):
        return self.season == "가을"

    def crab_light(self, p):
        if getattr(p, "torch", 0) > 0:
            return True
        return any(f.lit and dist(f.x, f.y, p.x, p.y) <= B["crab.fire"] for f in self.fires.values())

    def crab_in_river(self, p):
        return self.cell(p.x, p.y) == WATER and not self.on_bridge(p.x, p.y)

    def _crab_left(self, p):
        if getattr(p, "crab_night", None) != self.day_no:
            return int(B["crab.night_max"])
        return max(0, int(B["crab.night_max"]) - getattr(p, "crab_tonight", 0))

    def _cmd_crab_catch(self, p, msg):
        if not self.crab_season():
            return p.say("참게는 가을밤에 바다로 내려간다. 가을을 기다리자.")
        if not self.muk_water(p):
            return p.say("강가 물가로 가야 한다.")
        if self.dark < B["crab.dark"]:
            return p.say("낮엔 참게가 돌 밑에 숨어 있다. 밤에 불빛을 비추면 기어 나온다.")
        if self.crab_in_river(p):
            return p.say("물에 들어서면 횃불이 꺼지고 참게가 달아난다. 물가 둑에 서서 비추자.")
        if not self.crab_light(p):
            return p.say("깜깜해서 아무것도 안 보인다. 횃불을 들거나 물가에 모닥불을 피우자.")
        if self._crab_left(p) <= 0:
            return p.say("오늘 밤 참게는 다 지나갔다. 내일 밤에 또 나오자.")
        self._set_action(p, "crab", B["crab.time"], {})

    def _finish_crab(self, p, a):
        if getattr(p, "crab_night", None) != self.day_no:
            p.crab_night = self.day_no
            p.crab_tonight = 0
            p.crab_nights = getattr(p, "crab_nights", 0) + 1
        left = self._crab_left(p)
        n = sum(1 for _ in range(int(B["crab.tries"])) if self.rng.random() < B["crab.chance"])
        n = min(n, left)
        if self.rng.random() < B["crab.pinch"]:
            p.hp = max(1.0, p.hp - B["crab.hurt"])
            p.crab_pinched = getattr(p, "crab_pinched", 0) + 1
            p.say("앗 따가워! 참게가 털 난 집게로 손가락을 꽉 물었다.", "warn")
        if n <= 0:
            return p.say("불빛에 비친 참게가 옆걸음으로 후다닥 물속으로 달아났다. 다시 비춰 보자.")
        got = p.add(CRAB, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        p.crab_tonight = getattr(p, "crab_tonight", 0) + got
        p.crab_caught = getattr(p, "crab_caught", 0) + got
        p.out.append({"k": "got", "m": f"+참게 {got}", "item": CRAB})
        if p.crab_caught <= got:
            p.say(f"불빛을 보고 집게에 털이 보송한 참게가 옆걸음으로 기어 나왔다. {got}마리를 잡았다! 굽거나 소금에 절여 게장을 담그자.", "good")
        else:
            p.say(f"참게 {got}마리를 주워 담았다. (오늘 밤 {p.crab_tonight}마리)", "good")

    def crab_made(self, p, name):
        if name == "게장":
            p.crab_gejang = getattr(p, "crab_gejang", 0) + 1
        elif name == "구운 참게":
            p.crab_roasted = getattr(p, "crab_roasted", 0) + 1
