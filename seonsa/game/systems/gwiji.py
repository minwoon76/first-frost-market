"""귀지 (팔백스물여덟째 장 "귀지").

- 귓속에 귀지가 쌓인다 (p.gwj 0~100): 날마다 B["gwj.day"]씩, 흙먼지 날리는 일(채집·만들기 중)엔 조금 더 (하루 한 번 셈).
- B["gwj.dull"] 넘게 쌓이면 귀가 먹먹하다: 범이 풀숲에서 내는 낮은 숨소리를 (gwj - dull)/(100 - dull) × B["gwj.miss"] 확률로
  못 듣는다 (tiger 가 gwj_deaf 를 묻는다). 처음 먹먹해질 때 알려 준다.
- **귀이개**(대나무나 나뭇가지 1, 돌날): 스스로 파기(gwj_dig): 귀지 B["gwj.dig"] 줄어든다. 귀지가 적은데 파면(< B["gwj.low"]) 귓속이 따끔 (체력 -B["gwj.ouch"]).
- 무릎베개(gwj_lap{id}): 귀이개를 든 채 곁 이웃(사람·주민)에게 귀를 맡기면 말끔히(0) 파 준다. 둘 다 기쁘고, 주민은 한 번 더 믿는다.
- 귀밝이술(gwibalgi)을 마시면 귀지도 B["gwj.sul"] 줄어든다 (gwj_clear).
- 기록: gwj, gwj_digs, gwj_laps, gwj_ouch, gwj_missed, gwj_day.
"""
import random

from ..config import B
from ..terrain import dist

PICK = "귀이개"


class GwijiSystem:
    COMMANDS = {"gwj_dig": ("_cmd_gwj_dig", True), "gwj_lap": ("_cmd_gwj_lap", True)}

    def _gwj_rng(self):
        r = getattr(self, "_gwj_r", None)
        if r is None:
            r = self._gwj_r = random.Random(17)   # 공용 w.rng 차례를 흔들지 않게
        return r

    def gwj_deaf(self, o):
        """tiger.py: 범 숨소리를 못 들었나."""
        g = getattr(o, "gwj", 0.0)
        if o.bot or g <= B["gwj.dull"]:
            return False
        if self._gwj_rng().random() < (g - B["gwj.dull"]) / max(1.0, 100.0 - B["gwj.dull"]) * B["gwj.miss"]:
            o.gwj_missed = getattr(o, "gwj_missed", 0) + 1
            return True
        return False

    def gwj_clear(self, p, n):
        p.gwj = max(0.0, getattr(p, "gwj", 0.0) - n)

    def _step_gwiji(self, dt):
        self._gwj_acc = getattr(self, "_gwj_acc", 0.0) + dt
        if self._gwj_acc < 10.0:
            return
        self._gwj_acc = 0.0
        day = self.day_no
        for p in self.people.values():
            if p.bot or not p.alive or p.waiting_train:
                continue
            if getattr(p, "gwj_day", None) == day:
                continue
            if getattr(p, "gwj_day", None) is None:
                p.gwj_day = day
                continue
            n = max(1, day - p.gwj_day)
            p.gwj_day = day
            before = getattr(p, "gwj", 0.0)
            p.gwj = min(100.0, before + B["gwj.day"] * n)
            if before <= B["gwj.dull"] < p.gwj and p.active:
                p.say("귓속이 먹먹하고 간질간질하다. 귀지가 꽉 찼나 보다. 이러다 풀숲 숨소리도 못 듣겠다. 귀이개로 파자.", "warn")

    def _cmd_gwj_dig(self, p, msg):
        if not p.has(PICK):
            return p.say("귀이개가 없다. 대나무나 나뭇가지를 돌날로 가늘게 깎자.") or True
        g = getattr(p, "gwj", 0.0)
        if g < B["gwj.low"]:
            p.hp = max(1.0, p.hp - B["gwj.ouch"])
            p.gwj_ouch = getattr(p, "gwj_ouch", 0) + 1
            return p.say("앗, 따끔! 파낼 것도 없는데 너무 깊이 쑤셨다. 귀는 가끔만 파자.", "warn") or True
        self.gwj_clear(p, B["gwj.dig"])
        p.gwj_digs = getattr(p, "gwj_digs", 0) + 1
        p.say("귀이개로 살살 긁어냈다. 사각사각… 커다란 귀지 덩어리가 나왔다! 귀가 뻥 뚫린다." if g > B["gwj.dull"] else "귀이개로 살살 파냈다. 시원하다.", "good")
        return True

    def _cmd_gwj_lap(self, p, msg):
        if not p.has(PICK):
            return p.say("귀이개가 있어야 맡길 수 있다.") or True
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or o.waiting_train or dist(o.x, o.y, p.x, p.y) > B["gwj.reach"]:
            return p.say("귀를 맡길 이웃이 곁에 없다.") or True
        if getattr(p, "gwj", 0.0) < B["gwj.low"]:
            return p.say(f"{self.label_for(p, o)}: \"귀가 깨끗한데요? 다음에 해 줄게요.\"", "info") or True
        p.gwj = 0.0
        p.gwj_laps = getattr(p, "gwj_laps", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["mood.joy_secs"])
        o.joy = max(getattr(o, "joy", 0.0), B["mood.joy_secs"])
        p.known.add(o.id)
        o.known.add(p.id)
        self.lonely_ease(p, B["gwj.lonely"])   # 외로움 (oeroum.py)
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            p.say(f"{o.name}의 무릎을 베고 누웠다. \"가만있어 봐요… 어머, 이것 봐!\" 사각사각, 귀가 말끔해졌다. 스르르 잠이 올 것 같다.", "good")
        else:
            if o.active:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 무릎을 베고 누웠다. 귀를 살살 파 주었다."})
            p.say(f"{self.label_for(p, o)}의 무릎을 베고 누웠다. 사각사각, 귀가 말끔해졌다.", "good")
        return True

    def gwj_view(self, p):
        """[귀지, 먹먹한가] — 적으면 None."""
        if p is None:
            return None
        g = getattr(p, "gwj", 0.0)
        if g < B["gwj.low"] and not p.has(PICK):
            return None
        return [int(g), 1 if g > B["gwj.dull"] else 0]
