"""동지 팥죽 (백일흔여섯째 장 "동지").

- 가을·겨울 덤불에서 B["patjuk.find"] 확률로 붉은 팥(2)을 딴다.
- 팥죽(레시피): 팥 2, 쌀 1, 토기, 불 → 3그릇. 먹으면 속이 뜨끈해 체온 B["patjuk.warm"].
- 겨울 B["patjuk.day"]째 날은 **동지**(밤이 가장 긴 날, is_dongji, wx.dongji). 동지에 팥죽을 먹으면 붉은 팥 기운이
  B["patjuk.days"]일 동안 잡귀를 쫓는다 (patjuk_until):
  - 도깨비불이 홀리지 못한다 (dokkaebi.dk_spawn 의 trick 을 막음).
  - 병(fall_ill)이 들 때 B["patjuk.ward"] 확률로 털어 낸다 (부럼 다음에 본다).
  - 집 곁(B["patjuk.reach"]m)에서 먹으면 대문에 팥죽을 뿌려 이웃도 기뻐한다.
- 기록: pat_found, patjuk_eaten, patjuk_dongji, patjuk_wards, patjuk_year.
"""
from ..config import B
from ..terrain import CYCLE, dist
from .village import struct_role

BEAN = "팥"


class PatjukSystem:
    COMMANDS = {}

    def is_dongji(self):
        return self.season == "겨울" and self.season_day()[0] == int(B["patjuk.day"])

    def pat_find(self, p, r):
        if p.bot or r.kind != "bush" or self.season not in ("가을", "겨울") or self.rng.random() >= B["patjuk.find"]:
            return False
        if p.add(BEAN, 2) <= 0:
            return False
        p.pat_found = getattr(p, "pat_found", 0) + 1
        p.out.append({"k": "got", "m": "+팥 2", "item": BEAN})
        if p.pat_found <= 2:
            p.say("덤불 사이 넝쿨에서 붉은 팥 꼬투리를 땄다. 쌀과 쑤면 팥죽이다.", "good")
        return True

    def patjuk_eat(self, p):
        p.warmth = min(100.0, p.warmth + B["patjuk.warm"])
        p.patjuk_eaten = getattr(p, "patjuk_eaten", 0) + 1
        if not self.is_dongji():
            return
        p.patjuk_until = self.t + B["patjuk.days"] * CYCLE
        p.patjuk_dongji = getattr(p, "patjuk_dongji", 0) + 1
        p.patjuk_year = self.seol_year()
        home = next((s for s in self.structs.values() if s.owner == p.id and struct_role(s.kind) == "shelter"), None)
        msg = "동지 팥죽을 먹었다. 새알심이 쫀득하다. 붉은 팥 기운이 한동안 잡귀를 쫓는다."
        if home and dist(home.x, home.y, p.x, p.y) <= B["patjuk.reach"]:
            msg += " 대문에도 팥죽을 휘휘 뿌렸다."
            for o in self.people.values():
                if o is not p and o.alive and o.present and dist(o.x, o.y, p.x, p.y) <= B["patjuk.reach"]:
                    o.joy = max(getattr(o, "joy", 0.0), 60.0)
        p.say(msg, "good")

    def patjuk_on(self, p):
        return self.t < getattr(p, "patjuk_until", 0.0)

    def patjuk_ward(self, p, kind):
        """sickness.fall_ill 에서."""
        if p.bot or not self.patjuk_on(p) or self.rng.random() >= B["patjuk.ward"]:
            return False
        p.patjuk_wards = getattr(p, "patjuk_wards", 0) + 1
        p.say(f"{kind} 기운이 스쳤지만 동지 팥죽 기운에 금세 털어 냈다.", "good")
        return True
