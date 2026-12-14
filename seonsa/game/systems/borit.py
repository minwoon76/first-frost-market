"""보릿고개 (칠백서른셋째 장 "보릿고개").

- 봄 B["bgg.from"]째 날부터 봄 끝까지는 보릿고개: 지난가을 거둔 곡식은 바닥나고 보리는 아직 안 여문 배고픈 때.
  날마다 아침, 마을 이웃(주민) 가운데 B["bgg.n"]명이 굶주린다 (o.bgg_day = 그날, 저장 안 함). 머리 위에 빈 그릇 "꼬르륵".
  그날 첫 보릿고개 아침엔 한 번 알림.
- 나눠 주기 (bgg_give{id}): 굶주린 이웃 곁(B["bgg.reach"]m)에서 먹을 것(배 B["bgg.hunger"] 넘게 채우는 것 가운데 가장 가벼운 것)을 건넨다.
  · 그 이웃 마음 +B["bgg.helped"] — 보릿고개에 받은 밥 한 술은 잊지 않는다. 기쁨.
  · 그해 처음 나누면 마을 사람들 사이에 소문이 난다 (곁 B["bgg.r"]m 사람 모두 기쁨).
- 기록: bgg_gives(나눈 번), bgg_heard.
"""
import zlib

from ..config import B, ITEMS
from ..terrain import dist


class BoritSystem:
    COMMANDS = {"bgg_give": ("_cmd_bgg_give", True)}

    def bgg_window(self):
        return self.season == "봄" and self.season_day()[0] >= int(B["bgg.from"])

    def _bgg_bots(self):
        return [o for o in self.people.values() if o.bot and o.alive and not getattr(o, "waiting_train", False)
                and o.bot.role != "thief"]

    def _step_borit(self, dt):
        if not self.bgg_window() or self.dark >= 0.15:
            return
        if getattr(self, "_bgg_day", None) != self.day_no:
            self._bgg_day = self.day_no
            bots = sorted(self._bgg_bots(), key=lambda o: zlib.crc32(f"bgg:{o.id}:{self.day_no}".encode()))
            for o in bots[:int(B["bgg.n"])]:
                o.bgg_day = self.day_no
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "_bgg_note", None) == self.day_no:
                continue
            p._bgg_note = self.day_no
            p.bgg_heard = getattr(p, "bgg_heard", 0) + 1
            if p.bgg_heard == 1 or self.season_day()[0] == int(B["bgg.from"]):
                p.say("보릿고개다. 지난가을 곡식은 바닥났는데 보리는 아직 파랗다. 이웃 가운데 끼니를 거르는 이가 있다. "
                      "먹을 것을 조금 나눠 주자. 보릿고개에 받은 밥 한 술은 평생 잊지 않는다.", "info")

    def _bgg_hungry(self, o):
        return o is not None and o.bot and o.alive and getattr(o, "bgg_day", None) == self.day_no and self.bgg_window()

    def _bgg_food(self, p):
        best = None
        for k, n in p.inv.items():
            if n <= 0:
                continue
            h = ((ITEMS.get(k) or {}).get("food") or {}).get("hunger", 0)
            if h >= B["bgg.hunger"] and (best is None or h < best[0]):
                best = (h, k)
        return best[1] if best else None

    def _cmd_bgg_give(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not self._bgg_hungry(o):
            return p.say("배곯는 이웃 곁에서 나눠 주자.") or True
        if dist(o.x, o.y, p.x, p.y) > B["bgg.reach"]:
            return p.say("곁으로 가서 건네자.") or True
        k = self._bgg_food(p)
        if k is None:
            return p.say("나눠 줄 먹을 것이 없다.") or True
        p.take(k)
        o.bgg_day = None
        o.hunger = min(100.0, getattr(o, "hunger", 50.0) + ((ITEMS.get(k) or {}).get("food") or {}).get("hunger", 0))
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["bgg.helped"])
        o.joy = max(getattr(o, "joy", 0.0), B["bgg.joy"])
        p.bgg_gives = getattr(p, "bgg_gives", 0) + 1
        nm = self.label_for(p, o) if hasattr(self, "label_for") else o.name
        tail = ""
        yr = (self.day_no - 1) // 24
        if getattr(p, "_bgg_rumor_year", None) != yr:
            p._bgg_rumor_year = yr
            near = [q for q in self.people.values() if q.alive and q is not p and q is not o and dist(q.x, q.y, p.x, p.y) <= B["bgg.r"]]
            for q in near:
                q.joy = max(getattr(q, "joy", 0.0), B["bgg.joy"] * 0.5)
            if near:
                tail = " 곁에서 보던 이웃들이 고개를 끄덕인다. 보릿고개 인심이 소문나겠다."
        p.say(f"{nm}에게 {k}을(를) 건넸다. \"고맙네... 이 은혜는 안 잊겠네.\" 허겁지겁 먹고는 눈시울이 붉어진다." + tail, "good")
        return True

    def bgg_view(self, p):
        """보릿고개 [[굶는 이웃 id, x, y]] (B["bgg.show"]m 안), 내 나눌 음식 이름."""
        if p.bot or not self.bgg_window():
            return None
        out = [[o.id, round(o.x, 1), round(o.y, 1)] for o in self._bgg_bots()
               if self._bgg_hungry(o) and dist(o.x, o.y, p.x, p.y) <= B["bgg.show"]]
        if not out:
            return None
        return [out, self._bgg_food(p) or ""]
