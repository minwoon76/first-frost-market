"""오디 (이백예순넷째 장 "오디").

- 여름 뽕나무엔 까맣게 익은 오디가 달린다. 뽕잎을 따다 보면 B["odi.find"] 확률로 **오디**를 한두 알 딴다 (odi_find).
- 오디를 먹으면(food "odi") 달고 기쁘지만 입가가 B["odi.lips"]초 동안 보랏빛으로 물든다 (gear "odi" → 얼굴에 보라 얼룩).
- 입가가 보랏빛인 채로 곁(B["odi.near"]m)의 사람과 마주치면 서로 보고 깔깔 웃는다: 둘 다 B["odi.joy"]초 기쁘고 이름을 알게 된다
  (하루 한 번, _step_odi).
- **오디청**(레시피, 오디 4·꿀·토기, 두 병): 마시면(food "odi_cheong") 기운이 차고 더위를 B["odi.cool_time"]초 동안 덜 탄다
  (heat_k ×B["odi.cool"], odi_cool → heat).
- 기록: odi_found, odi_eaten, odi_laughs, odi_laugh_day, odi_cheong.
"""
from ..config import B
from ..terrain import dist

BERRY = "오디"


class OdiSystem:
    COMMANDS = {"odi_show": ("_cmd_odi_show", True)}

    def odi_find(self, p, r):
        """gathering 이 뽕잎을 딴 뒤 부른다."""
        if p.bot or r.kind != "mulberry" or self.season != "여름":
            return False
        if self.rng.random() >= B["odi.find"]:
            return False
        n = 1 + (self.rng.random() < 0.5)
        got = p.add(BERRY, n)
        if got <= 0:
            return False
        p.odi_found = getattr(p, "odi_found", 0) + got
        p.out.append({"k": "got", "m": f"+오디 {got}", "item": BERRY})
        if p.odi_found <= 2:
            p.say("뽕잎 사이에 까맣게 익은 오디가 조롱조롱! 하나 따서 입에 넣으면 달큰하다. 입가가 시커메지는 건 덤이다.", "good")
        return True

    def odi_eat(self, p):
        p.odi_eaten = getattr(p, "odi_eaten", 0) + 1
        p.odi_lips = self.t + B["odi.lips"]
        p.say("오디를 오물오물. 달고 새콤하다! ...입가와 손끝이 보랏빛으로 물들었다.", "good")
        p.joy = max(getattr(p, "joy", 0.0), B["odi.eat_joy"])

    def odi_purple(self, p):
        return self.t < getattr(p, "odi_lips", 0.0)

    def _step_odi(self, dt):
        self._odi_t = getattr(self, "_odi_t", 0.0) + dt
        if self._odi_t < 1.0:
            return
        self._odi_t = 0.0
        day = self.day_no
        for p in self.people.values():
            if not p.active or not self.odi_purple(p) or getattr(p, "odi_laugh_day", -1) == day:
                continue
            for o in self.people.values():
                if o is not p and o.active and dist(o.x, o.y, p.x, p.y) <= B["odi.near"]:
                    self._odi_laugh(p, o)
                    break

    def _odi_laugh(self, p, o):
        p.odi_laugh_day = self.day_no
        p.odi_laughs = getattr(p, "odi_laughs", 0) + 1
        for a, b in ((p, o), (o, p)):
            a.known.add(b.id)
        p.say(f"{self.label_for(p, o)}이(가) 내 시커먼 입가를 보고 웃음을 터뜨렸다. 오디 먹은 걸 들켰다! 둘이 한참 깔깔 웃었다.", "good")
        if not o.bot:
            o.say(f"{self.label_for(o, p)}의 입가가 오디 물로 시커멓다. 웃음이 터졌다!", "good")
        for a in (p, o):
            a.joy = max(getattr(a, "joy", 0.0), B["odi.joy"])

    def _cmd_odi_show(self, p, msg):
        """보랏빛 입가를 이웃에게 보여 준다 (곁에 가면 저절로도 웃는다)."""
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.active or dist(o.x, o.y, p.x, p.y) > B["odi.near"]:
            return
        if not self.odi_purple(p):
            p.say("입가가 멀쩡하다. 오디를 먹어야 보랏빛이 된다.", "info")
            return
        if getattr(p, "odi_laugh_day", -1) == self.day_no:
            p.say("오늘은 벌써 한바탕 웃었다.", "info")
            return
        self._odi_laugh(p, o)

    def odi_cheong_drink(self, p):
        p.odi_cheong = getattr(p, "odi_cheong", 0) + 1
        p.stamina = 100.0
        p.odi_cool_until = self.t + B["odi.cool_time"]
        p.say("시원한 물에 오디청을 타 마셨다. 새콤달콤 보랏빛 물. 더위가 한결 가신다.", "good")
        p.joy = max(getattr(p, "joy", 0.0), B["odi.eat_joy"])

    def odi_cool(self, p):
        return B["odi.cool"] if self.t < getattr(p, "odi_cool_until", 0.0) else 1.0
