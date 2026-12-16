"""식혜 (백일흔째 장 "식혜").

- 쌀밥 1에 엿기름 1을 우려 따뜻한 데 삭히면(레시피 식혜, 불 곁, 토기) 식혜 3. 밥알이 동동 뜬 달큰한 마실 것.
- 마시면(items food "sikhye") 더위가 B["sikhye.cool"] 식고, 술기운(tipsy_until)이 가시며(해장), 기쁨 B["sikhye.joy"]초.
  얼음 굴(icehouse) 곁 B["sikhye.ice_reach"]m에서 꺼내 마시면 살얼음이 끼어 더 시원하다 (cool ×B["sikhye.ice_k"]).
- 기록: sikhye_drunk, sikhye_sober(술 깬 번).
"""
from ..config import B
from ..terrain import dist


class SikhyeSystem:
    COMMANDS = {}

    def sikhye_drink(self, p):
        cold = any(s.kind == "얼음 굴" and dist(s.x, s.y, p.x, p.y) <= B["sikhye.ice_reach"] for s in self.structs.values())
        before = getattr(p, "heat", 0.0)
        p.heat = max(0.0, before - B["sikhye.cool"] * (B["sikhye.ice_k"] if cold else 1.0))
        p.joy = max(getattr(p, "joy", 0.0), B["sikhye.joy"])
        p.sikhye_drunk = getattr(p, "sikhye_drunk", 0) + 1
        msg = "살얼음 낀 식혜를 들이켰다. 이가 시리도록 시원하다!" if cold else "달큰한 식혜를 한 사발 들이켰다. 밥알이 동동."
        if getattr(p, "tipsy_until", 0.0) > self.t:
            p.tipsy_until = self.t
            p.sikhye_sober = getattr(p, "sikhye_sober", 0) + 1
            msg += " 머리가 맑아지며 술이 깬다."
        elif before >= 30:
            msg += " 달아오른 몸이 식는다."
        p.say(msg, "good")
