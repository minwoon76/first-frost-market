"""대나무 물총 (삼백열셋째 장 "물총").

- 물총(대나무 1 + 끈 1): 마디 하나를 남긴 대롱에 작은 구멍을 뚫고, 헝겊 감은 막대를 밀어 넣는다.
- 여름날 이웃에게 물을 쏜다 (명령 mc_shoot{id}, 곁 B["mc.r"]m 안 사람):
  강가(B["mc.water"]m 안)면 물은 공짜로 빨아들이고, 아니면 물 토기 하나를 쓴다 (빈 토기가 남는다).
  맞은 사람은 더위(heat)가 B["mc.cool"] 식고, 둘 다 깔깔 웃는다 (기쁨 B["mc.joy"]초). 서로 알게 된다.
  주민은 B["mc.back"] 확률로 도로 쏜다: 쏜 사람도 더위가 식는다.
- 여름이 아니면 쏘지 않는다 ("추워서 장난칠 때가 아니다"). 쏘고 나면 B["mc.gap"]초 쉬며 물을 다시 채운다.
- 기록: mc_shots (쏜 번), mc_hit_by (맞은 번), mc_backs (되받은 번).
"""
from ..config import B
from ..terrain import dist

GUN = "물총"


class MulchongSystem:
    COMMANDS = {"mc_shoot": ("_cmd_mc_shoot", True)}

    def _mc_roll(self):
        return self.rng.random()

    def _cmd_mc_shoot(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.active or dist(o.x, o.y, p.x, p.y) > B["mc.r"]:
            return p.say("물줄기가 닿을 만큼 다가가자.")
        if not p.has(GUN):
            return p.say("물총이 없다. 대나무 1, 끈 1로 만들자.")
        if self.season != "여름":
            return p.say("추워서 물장난할 때가 아니다. 여름에 하자.")
        if self.t < getattr(p, "mc_rest", 0.0):
            return p.say("물총에 물을 다시 채우는 중이다.")
        if not self.near_river(p.x, p.y, B["mc.water"]):
            if not p.has("물 토기"):
                return p.say("물총에 채울 물이 없다. 강가로 가거나 물 토기를 들고 오자.")
            p.take("물 토기")
            p.add("토기", 1)
        p.mc_rest = self.t + B["mc.gap"]
        p.mc_shots = getattr(p, "mc_shots", 0) + 1
        o.mc_hit_by = getattr(o, "mc_hit_by", 0) + 1
        o.heat = max(0.0, getattr(o, "heat", 0.0) - B["mc.cool"])
        for q in (p, o):
            q.joy = max(getattr(q, "joy", 0.0), B["mc.joy"])
        p.known.add(o.id)
        o.known.add(p.id)
        lp, lo = self.label_for(p, o), self.label_for(o, p)
        o.say(f"찍! {lo}이(가) 쏜 물줄기에 얼굴이 흠뻑. 시원하다! 깔깔.", "good")
        if o.bot and self._mc_roll() < B["mc.back"]:
            p.heat = max(0.0, getattr(p, "heat", 0.0) - B["mc.cool"])
            p.mc_backs = getattr(p, "mc_backs", 0) + 1
            p.say(f"찍! {lp}에게 물을 쏘았더니 손바닥으로 물을 퍼 도로 끼얹는다. 둘 다 물에 빠진 생쥐 꼴이다. 시원하다!", "good")
        else:
            p.say(f"찍! {lp}에게 물줄기가 정통으로 맞았다. 깔깔 웃음이 터진다.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}에게 물총을 쏘며 깔깔댄다.", p.x, p.y)
        return True
