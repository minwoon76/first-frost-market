"""개구리 (백예순아홉째 장 "개구리").

- 봄·여름, 물이 찬(물 ≥ B["farm.paddy_wet"]) 논에는 개구리가 모여든다 (논 Struct inv "개구리", 10초마다 B["frog.rate"] 확률로 하나씩,
  많아야 B["frog.max"]). 겨울이 오면 땅속으로 겨울잠을 자러 가 사라진다. 밤이면 개굴개굴 운다 (그림).
- 개구리는 모기 장구벌레를 먹는다: 개구리 B["frog.many"]마리 넘게 사는 논 B["frog.range"]m 안에서는 모기가 B["frog.mosq"]배로 문다.
- 개구리 잡기(frog_catch{id}): 논 곁에서 (B["frog.time"]초) 낮엔 B["frog.day"], 밤엔 울음소리를 따라가 B["frog.night"] 확률로 한 마리.
  잡을수록 논의 모기 막이는 준다 — 배를 채울지 모기를 막을지 고른다.
- 개구리 2를 불에 구우면 구운 개구리 (레시피).
- 기록: frog_caught, frog_miss.
"""
from ..config import B
from ..terrain import dist

FROG = "개구리"


class GaeguriSystem:
    COMMANDS = {
        "frog_catch": ("_cmd_frog_catch", True),
    }

    def init_gaeguri(self):
        self._frog_acc = 0.0

    def _paddies(self):
        return [s for s in self.structs.values() if s.kind == "논"]

    def _step_gaeguri(self, dt):
        self._frog_acc += dt
        if self._frog_acc < 10.0:
            return
        self._frog_acc = 0.0
        warm = self.season in ("봄", "여름")
        for s in self._paddies():
            n = s.inv.get(FROG, 0)
            if not warm or self.season == "겨울":
                if n:
                    s.inv.pop(FROG, None)
                    self.structs_changed = True
                continue
            if n < B["frog.max"] and s.inv.get("물", 0) >= B["farm.paddy_wet"] and self.rng.random() < B["frog.rate"]:
                s.inv[FROG] = n + 1
                self.structs_changed = True

    def frog_mosq(self, p):
        for s in self._paddies():
            if s.inv.get(FROG, 0) >= B["frog.many"] and dist(s.x, s.y, p.x, p.y) <= B["frog.range"]:
                return B["frog.mosq"]
        return 1.0

    def _cmd_frog_catch(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "논" or dist(p.x, p.y, s.x, s.y) > B["frog.reach"]:
            return p.say("개구리가 우는 논 곁에 서야 한다.")
        if s.inv.get(FROG, 0) < 1:
            return p.say("이 논엔 개구리가 안 보인다.")
        self._set_action(p, "frog", B["frog.time"], {"sid": s.id})

    def _finish_frog(self, p, a):
        s = self.structs.get(a.get("sid"))
        if not s or s.inv.get(FROG, 0) < 1:
            return p.say("개구리가 모두 물속으로 숨었다.")
        self.tbg_scare(s, p)   # 첨벙첨벙: 뜸부기가 놀라 떠난다 (ttumbugi.py)
        night = self.dark > 0.6
        if self.rng.random() >= (B["frog.night"] if night else B["frog.day"]):
            p.frog_miss = getattr(p, "frog_miss", 0) + 1
            return p.say("첨벙! 손을 덮치자 개구리가 쏙 빠져나가 물속으로 뛰어들었다." + ("" if night else " 밤에 울음소리를 따라가면 잡기 쉽다."), "info")
        if not p.add(FROG):
            return p.say("가방이 꽉 찼다.")
        s.inv[FROG] -= 1
        if s.inv[FROG] <= 0:
            s.inv.pop(FROG, None)
        self.structs_changed = True
        p.frog_caught = getattr(p, "frog_caught", 0) + 1
        p.out.append({"k": "got", "m": "+개구리", "item": FROG})
        left = s.inv.get(FROG, 0)
        p.say("논두렁에서 통통한 개구리를 덥석 잡았다!" + (" 논에 개구리가 줄면 모기가 늘 텐데." if left < B["frog.many"] else ""), "good")
