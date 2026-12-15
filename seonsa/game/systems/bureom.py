"""부럼 깨기 (백예순여덟째 장 "부럼").

- 봄 보름날(dal.py full_moon, 봄)은 정월 대보름. 그날 밤·도토리 같은 단단한 열매 B["bureom.need"]개를 어금니로 딱! 깨문다
  (bureom, B["bureom.time"]초, 해마다 한 번 — bureom_year).
- 한 해 부스럼을 막는다: B["bureom.days"]일 동안 병(fall_ill)이 들 때 B["bureom.ward"] 확률로 털고 일어난다 (bureom_wards).
- 깨무는 소리가 곁(B["bureom.reach"]m)에 퍼지면 이웃도 웃으며 기쁘다.
- 기록: bureom_count, bureom_wards, bureom_year, bureom_until.
"""
from ..config import B
from ..terrain import CYCLE, dist

NUTS = ("밤", "도토리", "개암", "호두")


class BureomSystem:
    COMMANDS = {
        "bureom": ("_cmd_bureom", True),
    }

    def bureom_day(self):
        return self.season == "봄" and self.full_moon()

    def _bureom_nuts(self, p):
        return sum(p.inv.get(k, 0) for k in NUTS)

    def _cmd_bureom(self, p, msg):
        if not self.bureom_day():
            return p.say("부럼은 정월 대보름(봄 보름날)에 깨문다.")
        if getattr(p, "bureom_year", None) == self.seol_year():
            return p.say("올해 부럼은 벌써 깨물었다.")
        if self._bureom_nuts(p) < B["bureom.need"]:
            return p.say(f"깨물 밤이나 도토리가 {int(B['bureom.need'])}개 있어야 한다.")
        self._set_action(p, "bureom", B["bureom.time"], {})

    def _finish_bureom(self, p, a):
        need = int(B["bureom.need"])
        if not self.bureom_day() or self._bureom_nuts(p) < need:
            return
        for k in NUTS:
            while need > 0 and p.take(k, 1):
                need -= 1
        p.bureom_year = self.seol_year()
        p.bureom_until = self.t + B["bureom.days"] * CYCLE
        p.bureom_count = getattr(p, "bureom_count", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["bureom.joy"])
        self.broadcast("", "fx", p.x, p.y, 40, fx="bureom", x=p.x, y=p.y)
        heard = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                 and dist(o.x, o.y, p.x, p.y) <= B["bureom.reach"]]
        for o in heard:
            o.joy = max(getattr(o, "joy", 0.0), B["bureom.joy"] * 0.5)
            if o.active:
                o.out.append({"k": "good", "m": f"딱! {self.label_for(o, p)}이(가) 부럼 깨무는 소리에 웃음이 났다. 올해도 부스럼 없이!"})
        p.say("어금니로 딱! 하고 부럼을 깨물었다. \"올 한 해 부스럼 나지 마라!\" 이가 튼튼해지는 것 같다." + (" 곁의 이웃들도 따라 웃는다." if heard else ""), "good")

    def bureom_ward(self, p, kind):
        """sickness.fall_ill 에서: 부럼 기운이 있으면 B["bureom.ward"] 확률로 병을 털어낸다."""
        if p.bot or self.t >= getattr(p, "bureom_until", 0.0) or self.rng.random() >= B["bureom.ward"]:
            return False
        p.bureom_wards = getattr(p, "bureom_wards", 0) + 1
        p.say(f"{kind} 기운이 스쳤지만 대보름에 깨문 부럼 덕인지 금세 털고 일어났다.", "good")
        return True
