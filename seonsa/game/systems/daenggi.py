"""댕기 (칠백예순하나째 장 "댕기").

- 댕기(레시피: 삼베 1 + 쪽물 1): 삼베 끈을 쪽물에 담가 파랗게 물들인 머리끈. 가방에 있으면 맨 것이다.
  뒤통수에 땋은 머리끝으로 파란 댕기가 나풀거린다 (view.gear_of → "daenggi", 다른 사람 눈에도 보인다).
- 하루 한 번, 댕기를 맨 채 주민 곁(B["dg.near"]m)을 지나면 "댕기가 곱네요" 칭찬을 듣는다:
  기쁨 B["dg.joy"]초 (dg_praised). 사람만.
- 이웃에게 건네면 (social._give) 정 +B["dg.bond"] (dg_gifts). 받은 주민도 댕기를 매고 다닌다.
- 기록: dg_praised, dg_gifts.
"""
from ..config import B
from ..terrain import dist

RIBBON = "댕기"
PRAISE = ("어머, 쪽빛 댕기가 참 곱네요!", "댕기 나풀거리는 게 봄바람 같구먼.", "누가 매 줬어요? 댕기가 머리에 착 어울리네.", "파란 댕기 보니 명절 같네요!")


class DaenggiSystem:
    def dg_on(self, p):
        return p.inv.get(RIBBON, 0) > 0

    def _step_daenggi(self, dt):
        self._dg_acc = getattr(self, "_dg_acc", 0.0) + dt
        if self._dg_acc < 2.0:
            return
        self._dg_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not getattr(p, "connected", False) or not (self.dg_on(p) or self.dbk_glossy(p)):   # 동백기름 바른 머리도 (dongbaek.py)
                continue
            if getattr(p, "dg_day", None) == self.day_no:
                continue
            near = [o for o in self.people.values() if o.bot and o.alive and dist(o.x, o.y, p.x, p.y) <= B["dg.near"]]
            if not near:
                continue
            o = min(near, key=lambda q: dist(q.x, q.y, p.x, p.y))
            p.dg_day = self.day_no
            p.dg_praised = getattr(p, "dg_praised", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["dg.joy"])
            line = PRAISE[(p.dg_praised + o.id) % len(PRAISE)] if self.dg_on(p) else "어머, 머리가 반지르르하네! 동백기름 발랐구먼."
            p.out.append({"k": "chat", "who": o.id, "name": self.label_for(p, o), "m": line})
            if p.dg_praised == 1:
                p.say("댕기 칭찬을 들었다. 괜히 어깨가 으쓱하다. 하루 한 번쯤 마을을 한 바퀴 돌아볼까.", "good")

    def dg_gift(self, p, o, item):
        if item != RIBBON:
            return
        p.dg_gifts = getattr(p, "dg_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["dg.bond"])
