"""단오 창포물 (백일흔여덟째 장 "단오").

- 여름 강물 B["changpo.near"]m 안 물가 풀숲에서 풀을 뜯으면 B["changpo.find"] 확률로 창포(2)를 벤다.
- 창포물에 머리 감기(changpo_wash, 강가에서, 창포 1, B["changpo.time"]초): 머릿결이 윤나고 향긋해져 B["changpo.days"]일 동안
  - 땡볕 더위가 B["changpo.heat"]배로 덜 쌓이고 (heat.heat_k),
  - 모기가 B["changpo.mosq"]배로 덜 문다 (mosquito, 창포 향).
  - 몸도 깨끗해진다 (clean_until, 비누와 같은 효과).
- 여름 B["changpo.day"]째 날은 **단오**(is_dano, wx.dano): 그날 감으면 날 수가 두 배, 곁의 이웃도 기쁘다.
- 기록: changpo_found, changpo_washes, changpo_dano.
"""
from ..config import B
from ..terrain import CYCLE, dist, WATER

HERB = "창포"


class ChangpoSystem:
    COMMANDS = {
        "changpo_wash": ("_cmd_changpo_wash", True),
    }

    def is_dano(self):
        return self.season == "여름" and self.season_day()[0] == int(B["changpo.day"])

    def changpo_bank(self, x, y):
        """강물에서 B["changpo.near"]m 안의 물가인가."""
        r = B["changpo.near"]
        for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r), (r * 0.5, 0), (-r * 0.5, 0), (0, 0)):
            if self.cell(x + dx, y + dy) == WATER:
                return True
        return False

    def changpo_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season != "여름" or not self.changpo_bank(r.x, r.y) or self.rng.random() >= B["changpo.find"]:
            return False
        if p.add(HERB, 2) <= 0:
            return False
        p.changpo_found = getattr(p, "changpo_found", 0) + 1
        p.out.append({"k": "got", "m": "+창포 2", "item": HERB})
        if p.changpo_found <= 2:
            p.say("물가에 칼처럼 곧은 잎이 무성하다. 창포다! 잎을 비비니 향긋하다. 삶은 물에 머리를 감으면 좋다던데.", "good")
        return True

    def _cmd_changpo_wash(self, p, msg):
        if not p.has(HERB):
            return p.say("창포가 없다. 여름 강가 풀숲에서 베어 오자.")
        if not self.muk_water(p):
            return p.say("머리를 감으려면 강가로 가야 한다.")
        if self.season == "겨울":
            return p.say("강이 얼어 머리를 감을 수 없다.")
        self._set_action(p, "changpo", B["changpo.time"], {})

    def _finish_changpo(self, p, a):
        if not p.take(HERB, 1):
            return
        dano = self.is_dano()
        days = B["changpo.days"] * (2 if dano else 1)
        p.changpo_until = max(self.t, getattr(p, "changpo_until", 0.0)) + days * CYCLE
        p.clean_until = max(getattr(p, "clean_until", 0.0), self.t + days * CYCLE)
        p.changpo_washes = getattr(p, "changpo_washes", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), 90.0)
        msg = "창포 삶은 물에 머리를 감았다. 머릿결이 찰랑이고 향긋하다. 모기도 덜 붙고 땡볕도 덜 따갑다."
        if dano:
            p.changpo_dano = getattr(p, "changpo_dano", 0) + 1
            msg = "단옷날 창포물에 머리를 감았다! 한여름 더위와 잡병을 막는다더니, 머리가 시원하고 향긋하다."
            for o in self.people.values():
                if o is not p and o.alive and o.present and dist(o.x, o.y, p.x, p.y) <= 10:
                    o.joy = max(getattr(o, "joy", 0.0), 60.0)
        p.say(msg, "good")

    def changpo_on(self, p):
        return self.t < getattr(p, "changpo_until", 0.0)

    def changpo_heat(self, p):
        return B["changpo.heat"] if self.changpo_on(p) else 1.0

    def changpo_mosq(self, p):
        return B["changpo.mosq"] if self.changpo_on(p) else 1.0
