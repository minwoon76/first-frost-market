"""미꾸라지 (이백셋째 장 "미꾸라지").

- 여름·가을, 물이 찬(물 ≥ B["farm.paddy_wet"]) 논 진흙엔 미꾸라지가 깃든다 (논 inv "미꾸라지", 10초마다 B["miku.rate"] 확률로 하나씩, 많아야 B["miku.max"]).
  겨울이면 깊이 파고들어 사라진다.
- 미꾸라지 잡기(miku_dig{id}): **가을**, 벼를 다 거둔 빈 논에서 진흙을 뒤진다 (B["miku.time"]초).
  돌괭이가 있으면 B["miku.hoe"]마리, 맨손이면 1마리. 논에 사는 만큼만 잡힌다. 미꾸라지가 진흙을 뒤집어 놓은 논은 땅심이 B["miku.soil"] 오른다.
- 추어탕(레시피: 미꾸라지 3, 토기, 불 → 2): 먹으면 기운 B["miku.stamina"]. 가을 보양식.
- 기록: miku_caught, miku_digs, chueo_eaten.
"""
from ..config import B
from ..terrain import dist
from .farming import planted

LOACH = "미꾸라지"


class MikkurajiSystem:
    COMMANDS = {
        "miku_dig": ("_cmd_miku_dig", True),
    }

    def _step_miku(self, dt):
        self._miku_acc = getattr(self, "_miku_acc", 0.0) + dt
        if self._miku_acc < 10.0:
            return
        self._miku_acc = 0.0
        for s in self.structs.values():
            if s.kind != "논":
                continue
            n = s.inv.get(LOACH, 0)
            if self.season == "겨울" or self.season == "봄":
                if n:
                    s.inv.pop(LOACH, None)
                    self.structs_changed = True
                continue
            if n < B["miku.max"] and s.inv.get("물", 0) >= B["farm.paddy_wet"] and self.rng.random() < B["miku.rate"] * self.mjn_miku(s):   # 물장군 (muljanggun.py)
                s.inv[LOACH] = n + 1
                self.structs_changed = True

    def _cmd_miku_dig(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "논" or dist(p.x, p.y, s.x, s.y) > B["miku.reach"]:
            return p.say("논 곁에 서야 한다.")
        if self.season != "가을":
            return p.say("미꾸라지는 가을걷이 끝난 논 진흙에서 잡는다.")
        if planted(s)[0]:
            return p.say("벼가 서 있는 논을 뒤집을 수는 없다. 거두고 나서 뒤지자.")
        if s.inv.get(LOACH, 0) < 1:
            return p.say("이 논 진흙엔 미꾸라지가 안 보인다. 물 찬 논에 여름내 깃든다.")
        self._set_action(p, "miku", B["miku.time"], {"sid": s.id})

    def _finish_miku(self, p, a):
        s = self.structs.get(a.get("sid"))
        if not s or s.inv.get(LOACH, 0) < 1:
            return p.say("미꾸라지가 진흙 속으로 다 빠져나갔다.")
        want = int(B["miku.hoe"]) if p.has("돌괭이") else 1
        n = min(want, int(s.inv.get(LOACH, 0)))
        got = p.add(LOACH, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        s.inv[LOACH] = s.inv.get(LOACH, 0) - got
        if s.inv[LOACH] <= 0:
            s.inv.pop(LOACH, None)
        s.inv["땅심"] = round(min(150.0, s.inv.get("땅심", 100.0) + B["miku.soil"]), 1)
        self.structs_changed = True
        p.miku_caught = getattr(p, "miku_caught", 0) + got
        p.miku_digs = getattr(p, "miku_digs", 0) + 1
        p.out.append({"k": "got", "m": f"+미꾸라지 {got}", "item": LOACH})
        p.say(f"진흙을 뒤집자 미끌미끌한 미꾸라지 {got}마리가 꿈틀거린다!" + ("" if p.has("돌괭이") else " 돌괭이로 뒤지면 더 잡힌다.") + " 셋이면 추어탕을 끓이자.", "good")

    def chueo_eat(self, p):
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["miku.stamina"])
        p.chueo_eaten = getattr(p, "chueo_eaten", 0) + 1
