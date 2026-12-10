"""비누 (백서른일곱째 장 "비누").

- 타는 모닥불엔 재가 쌓인다 (B["soap.ash_secs"]초마다 1, 많아야 B["soap.ash_cap"], 저장 안 함).
  불 곁(B["soap.reach"]m)에서 재 긁기(ash_take{id}) → **재**.
- 재 2와 물 토기로 **잿물**, 생고기를 끓여 **기름**, 잿물과 기름을 불에 끓여 **비누** 2 (레시피).
- 물가(B["soap.water"]m 안 강물)나 물 토기 곁, 우물 곁에서 비누로 씻기(soap_wash): 비누 1을 써서
  B["soap.secs"]초 동안 깨끗하다 (p.clean_until).
  깨끗하면 날것·상한 것을 먹어도 배탈이 B["soap.sick"]배로만 나고(items._eat), 돌림병이 B["soap.plague"]배로만 옮는다(plague).
- 기록: ash_taken, soap_made, soap_washes, soap_saves(배탈을 비누 덕에 넘긴 수).
"""
from ..config import B
from ..terrain import WATER, dist

ASH = "재"


class SoapSystem:
    COMMANDS = {
        "ash_take": ("_cmd_ash_take", True),
        "soap_wash": ("_cmd_soap_wash", True),
    }

    def init_soap(self):
        self._soap_acc = 0.0

    def _step_soap(self, dt):
        self._soap_acc += dt
        if self._soap_acc < 5.0:
            return
        step, self._soap_acc = self._soap_acc, 0.0
        for f in self.fires.values():
            if f.lit:
                f.ash = min(B["soap.ash_cap"], getattr(f, "ash", 0.0) + step / B["soap.ash_secs"])

    def ash_near(self, p):
        best, bd = None, B["soap.reach"]
        for f in self.fires.values():
            d = dist(f.x, f.y, p.x, p.y)
            if d <= bd and getattr(f, "ash", 0.0) >= 1:
                best, bd = f, d
        return best

    def _cmd_ash_take(self, p, msg):
        f = self.fires.get(msg.get("id")) or self.ash_near(p)
        if f is None or dist(f.x, f.y, p.x, p.y) > B["soap.reach"]:
            return p.say("불 곁에서 재를 긁는다.")
        n = int(getattr(f, "ash", 0.0))
        if n < 1:
            return p.say("아직 재가 덜 쌓였다. 불을 더 때자.")
        got = p.add(ASH, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        f.ash = getattr(f, "ash", 0.0) - got
        p.ash_taken = getattr(p, "ash_taken", 0) + got
        p.out.append({"k": "got", "m": f"+{ASH} {got}", "item": ASH})

    def soap_made_note(self, p, name):
        if name == "비누":
            p.soap_made = getattr(p, "soap_made", 0) + 1

    def wash_water(self, p):
        r = B["soap.water"]
        for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
            if self.cell(p.x + dx, p.y + dy) == WATER:
                return "강물"
        if p.has("물 토기"):
            return "물 토기"
        for s in self.structs.values():
            if s.kind == "우물" and dist(s.x, s.y, p.x, p.y) < 4:
                return "우물"
        return None

    def clean(self, p):
        return self.t < getattr(p, "clean_until", 0.0)

    def soap_sick(self, p):
        return B["soap.sick"] if self.clean(p) else 1.0

    def soap_plague(self, p):
        return B["soap.plague"] if self.clean(p) else 1.0

    def soap_saved(self, p):
        """배탈 굴림을 비누 덕에 넘겼을 때 (items._eat)"""
        p.soap_saves = getattr(p, "soap_saves", 0) + 1

    def _cmd_soap_wash(self, p, msg):
        if not p.has("비누"):
            return p.say("비누가 없다.")
        w = self.wash_water(p)
        if not w:
            return p.say("물가나 우물 곁, 아니면 물 토기가 있어야 씻는다.")
        p.take("비누")
        p.clean_until = self.t + B["soap.secs"]
        p.soap_washes = getattr(p, "soap_washes", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["mood.joy_secs"])
        p.say(f"{w}에 비누를 문질러 손과 얼굴을 박박 씻었다. 거품이 난다! 개운하다. 이제 덜 탈 난다.", "good")
