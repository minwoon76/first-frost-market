"""호미씻이 (이백마흔둘째 장 "호미씻이").

- 여름 끝물(여름 B["hm.from"]째 날부터 끝날까지, 낮)은 김매기를 마치고 호미를 씻어 거는 날이다 (hm_open).
- 강가(B["hm.reach"]m)에서 돌괭이를 씻는다 (명령 hm_wash, 해마다 한 번 — seol_year 는 여름에 바뀐다):
  기운이 가득 차고 기쁘다. 곁(B["hm.r"]m)에 사람이 B["hm.crowd"]명 넘게 있으면 **호미씻이 잔치**:
  모두 기쁘고(B["hm.joy"]), 씻은 사람은 기운 덤 (stamina_bonus +1). 막걸리가 있으면 한 사발씩 돌린다.
- 씻어 건 해에는 내 밭·논에 김이 B["hm.kim"]배로만 돋는다 (kimmae kim_roll, hm_kim): 부지런히 맨 밭이라 덜 난다.
- 기록: hm_year, hm_washes, hm_feasts.
"""
from ..config import B
from ..terrain import dist


class HomissiSystem:
    COMMANDS = {"hm_wash": ("_cmd_hm_wash", True)}

    def hm_open(self):
        return self.season == "여름" and self.season_day()[0] >= int(B["hm.from"]) and self.dark < 0.5

    def hm_done(self, p):
        return getattr(p, "hm_year", None) == self.seol_year()

    def hm_kim(self, o):
        return B["hm.kim"] if o is not None and self.hm_done(o) else 1.0

    def _cmd_hm_wash(self, p, msg):
        if not self.hm_open():
            return p.say("호미씻이는 김매기가 끝난 여름 끝물 낮에 한다.")
        if self.hm_done(p):
            return p.say("올해 호미는 벌써 씻어 걸었다.")
        if not p.has("돌괭이"):
            return p.say("씻을 호미(돌괭이)가 없다.")
        if not self.near_river(p.x, p.y, B["hm.reach"]):
            return p.say("강가에서 흙 묻은 호미를 씻는다.")
        p.hm_year = self.seol_year()
        p.hm_washes = getattr(p, "hm_washes", 0) + 1
        p.stamina = 100.0
        crowd = [o for o in self.people.values() if o is not p and o.alive and o.present and dist(o.x, o.y, p.x, p.y) <= B["hm.r"]]
        if len(crowd) >= int(B["hm.crowd"]):
            p.hm_feasts = getattr(p, "hm_feasts", 0) + 1
            p.stamina_bonus = getattr(p, "stamina_bonus", 0) + 1
            sul = p.has("막걸리")
            if sul:
                p.take("막걸리")
            for o in crowd + [p]:
                o.joy = max(getattr(o, "joy", 0.0), B["hm.joy"])
                if o is not p and not o.bot:
                    o.say(f"{self.label_for(o, p)}이(가) 호미를 씻어 걸었다. 호미씻이 잔치다! 한바탕 어울려 논다." + (" 막걸리도 한 사발 돈다." if sul else ""), "good")
            return p.say("흙 묻은 호미를 강물에 말갛게 씻어 걸었다. 둘러선 이웃들과 호미씻이 잔치가 벌어졌다! 올해 김매기는 끝, 한 해 농사 고생 끝이다. 기운이 더 붙었다." + (" 막걸리를 한 사발씩 돌렸다." if sul else ""), "good")
        p.joy = max(getattr(p, "joy", 0.0), B["hm.joy"] * 0.5)
        p.say("흙 묻은 호미를 강물에 말갛게 씻어 걸었다. 올해 김매기는 끝! 부지런히 맨 밭이라 김이 덜 돋겠다. 이웃이 모이면 잔치가 된다.", "good")
