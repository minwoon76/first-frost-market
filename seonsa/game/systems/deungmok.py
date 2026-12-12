"""등목 (이백마흔한째 장 "등목").

- 여름에 물 토기를 들고 이웃 곁(B["dm.reach"]m)에서 등목을 해 준다 (명령 dm_give{사람 id}):
  엎드린 등에 찬물을 쫙 끼얹는다. 물 토기 하나를 쓰고 빈 토기가 남는다.
  받은 사람은 더위가 B["dm.cool"] 식고, B["dm.secs"]초 동안 땡볕 더위가 B["dm.k"]배로만 쌓인다 (heat_k, dm_heat).
  둘 다 웃고(기쁨) 서로 이름을 알게 된다. AI 주민은 도움으로 B["dm.bot"]만큼 기억한다.
- 같은 사람에게는 하루 한 번 (self._dm_day, 저장 안 함). 혼자서는 못 한다.
- 기록: dm_given, dm_got, dm_until(시원한 끝 시각).
"""
from ..config import B
from ..terrain import dist


class DeungmokSystem:
    COMMANDS = {"dm_give": ("_cmd_dm_give", True)}

    def dm_heat(self, p):
        return B["dm.k"] if self.t < getattr(p, "dm_until", 0.0) else 1.0

    def dm_done_today(self, p, o):
        return (getattr(self, "_dm_day", None) or {}).get((p.id, o.id)) == self.day_no

    def _cmd_dm_give(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or not o.present or dist(o.x, o.y, p.x, p.y) > B["dm.reach"]:
            return p.say("등목은 등을 내밀 이웃 곁에서 해 준다.")
        if self.season != "여름":
            return p.say("등목은 땀 나는 여름에 한다. 지금 끼얹으면 고뿔 든다.")
        if not p.has("물 토기"):
            return p.say("끼얹을 물이 없다. 강이나 우물에서 토기에 물을 길어 오자.")
        if self.dm_done_today(p, o):
            return p.say("오늘은 벌써 끼얹어 주었다.")
        dd = getattr(self, "_dm_day", None)
        if dd is None:
            dd = self._dm_day = {}
        dd[(p.id, o.id)] = self.day_no
        p.take("물 토기")
        p.add("토기", 1)
        o.heat = max(0.0, getattr(o, "heat", 0.0) - B["dm.cool"])
        o.dm_until = self.t + B["dm.secs"]
        p.dm_given = getattr(p, "dm_given", 0) + 1
        o.dm_got = getattr(o, "dm_got", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["dm.joy"] * 0.7)
        o.joy = max(getattr(o, "joy", 0.0), B["dm.joy"])
        o.known.add(p.id)
        p.known.add(o.id)
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["dm.bot"])
        o.say(f"엎드린 등에 {self.label_for(o, p)}이(가) 찬물을 쫙 끼얹었다. \"어이 시원하다!\" 소름이 쫙 돋는다. 한동안 더위가 덜하다.", "good")
        p.say(f"{self.label_for(p, o)}의 등에 찬물을 쫙 끼얹었다. \"으아, 차가워!\" 깔깔 웃음이 터진다.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}에게 등목을 해 준다. 시원하겠다.", p.x, p.y, exclude=(o.id,))
