"""멱감기 (백예순째 장 "멱감기").

- 물가(강물 B["muk.reach"]m 안)에서 멱을 감는다 (mukgam, B["muk.time"]초). 해 있을 때만, 강이 언 겨울엔 못 한다.
- 여름엔 더위(p.heat)가 싹 가시고 몸이 깨끗해진다 (clean_until, B["muk.clean"]초). 기쁨 B["muk.joy"]초.
  곁(B["muk.with"]m)에서 함께 멱 감는 이웃이 있으면 물장구치며 더 기쁘다.
- 봄·가을 물은 차다: 체온이 B["muk.chill"] 내려간다.
- 강물이 불었으면(flood ≥ B["muk.flood"]) 물살에 휩쓸려 체력 B["muk.swept"]을 잃는다.
- B["muk.leech"] 확률로 거머리가 붙는다 (체력 B["muk.leech_hp"]).
- 기록: muk_count, muk_with, muk_swept, muk_leech.
"""
from ..config import B
from ..terrain import WATER, dist


class MukgamSystem:
    COMMANDS = {
        "mukgam": ("_cmd_mukgam", True),
    }

    def muk_water(self, p):
        r = B["muk.reach"]
        for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r), (r * 0.5, 0), (-r * 0.5, 0)):
            if self.cell(p.x + dx, p.y + dy) == WATER:
                return True
        return False

    def _cmd_mukgam(self, p, msg):
        if not self.muk_water(p):
            return p.say("멱 감을 강물 곁으로 가자.")
        if self.season == "겨울":
            return p.say("강이 꽁꽁 얼었다. 멱은 여름에 감자.")
        if self.dark > 0.5:
            return p.say("어두운 물엔 들어가지 말자. 해 뜨면 감자.")
        self._set_action(p, "mukgam", B["muk.time"], {})

    def _finish_mukgam(self, p, a):
        if not self.muk_water(p):
            return
        p.muk_count = getattr(p, "muk_count", 0) + 1
        if self.flood >= B["muk.flood"]:
            p.muk_swept = getattr(p, "muk_swept", 0) + 1
            p.hp -= B["muk.swept"]
            p.cause = "물살"
            p.say("불어난 흙탕물에 발이 쑥 빠지더니 물살에 휩쓸렸다! 허우적대다 겨우 둑을 붙잡았다. 큰물 진 날엔 물에 들지 말자.", "danger")
            if p.hp <= 0:
                self._down(p, "물살")
            return
        msg = []
        if self.season == "여름":
            before = getattr(p, "heat", 0.0)
            p.heat = 0.0
            msg.append("시원한 강물에 풍덩! 땀띠도 더위도 싹 가신다." if before >= 20 else "시원한 강물에 풍덩! 개운하다.")
        else:
            p.warmth = max(0.0, p.warmth - B["muk.chill"])
            msg.append("으으, 물이 차다! 이가 딱딱 부딪힌다. 얼른 나가 몸을 말리자.")
        p.clean_until = max(getattr(p, "clean_until", 0.0), self.t + B["muk.clean"])
        p.joy = max(getattr(p, "joy", 0.0), B["muk.joy"] if self.season == "여름" else B["muk.joy"] * 0.3)
        mates = [o for o in self.people.values() if o is not p and o.alive and o.present and dist(o.x, o.y, p.x, p.y) <= B["muk.with"]
                 and o.action and o.action.get("kind") == "mukgam"]
        if mates and self.season == "여름":
            p.muk_with = getattr(p, "muk_with", 0) + 1
            p.joy = max(p.joy, B["muk.joy"] * 1.5)
            for o in mates:
                o.joy = max(getattr(o, "joy", 0.0), B["muk.joy"] * 1.5)
                if o.active:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 물장구를 쳐 물을 끼얹는다. 깔깔 웃음이 터진다."})
            msg.append("이웃과 물장구를 치며 한참 웃었다.")
        if self.rng.random() < B["muk.leech"]:
            p.muk_leech = getattr(p, "muk_leech", 0) + 1
            p.hp -= B["muk.leech_hp"]
            msg.append("나와 보니 종아리에 거머리가 붙어 있다! 질겁하며 떼어 냈다.")
        nb = self.nbg_muk(p)   # 눈병 (nunbyeong.py)
        if nb:
            msg.append(nb)
        p.say(" ".join(msg), "good" if self.season == "여름" else "warn")

    def muk_view(self, vx, vy):
        return [p.id for p in self.people.values() if p.action and p.action.get("kind") == "mukgam" and p.alive
                and (vx is None or (abs(p.x - vx) < 90 and abs(p.y - vy) < 90))]
