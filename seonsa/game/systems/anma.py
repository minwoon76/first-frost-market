"""어깨 주무르기 (오백예순한째 장 "어깨 주무르기").

- 고단함(gwaro p.fatigue)이 B["anm.need"] 넘으면 정 B["anm.trust"] 넘는 아는 주민에게 어깨를 맡긴다 (anm_ask{id}, 하루 한 번):
  고단함 -B["anm.cut"]. 주민은 "다음엔 내 어깨도"라며 받을 것을 기억한다 (p.anm_owe{봇: 날}, 저장).
- 이웃 어깨를 주물러 준다 (anm_give{id}, 주민마다 하루 한 번): 내 고단함 +B["anm.cost"], 정 +B["anm.bond"].
  갚을 것이 있던 주민이면 빚을 갚는다 (anm_repaid).
- B["anm.days"]일 안에 안 갚으면 그 주민 앙금 +1: "받기만 하고 말이야" (anm_late, _step_anma 10초).
- 기록: anm_asks, anm_gives, anm_repaid, anm_late, anm_ask_day, anm_give_day{봇: 날}.
"""
from ..config import B
from ..terrain import dist


class AnmaSystem:
    COMMANDS = {"anm_ask": ("_cmd_anm_ask", True), "anm_give": ("_cmd_anm_give", True)}

    def _anm_bots(self, p, reach=30.0):
        out = [o for o in self.people.values() if o.bot and o.alive and o.active and not o.downed and o.id in p.known
               and dist(o.x, o.y, p.x, p.y) <= reach]
        out.sort(key=lambda o: dist(o.x, o.y, p.x, p.y))
        return out

    def _anm_target(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["anm.r"]:
            return None
        return o

    def _cmd_anm_ask(self, p, msg):
        o = self._anm_target(p, msg)
        if not o:
            return p.say("어깨를 맡길 이웃이 곁에 없다.") or True
        if getattr(p, "fatigue", 0.0) < B["anm.need"]:
            return p.say("아직 어깨가 그렇게 뭉치진 않았다.") or True
        if getattr(p, "anm_ask_day", None) == self.day_no:
            return p.say("오늘은 이미 주물러 받았다.") or True
        if o.bot.helped.get(p.id, 0) < B["anm.trust"]:
            return p.say(f"{o.name}: \"어깨를요? 에이, 우리 사이에 좀 쑥스럽네요.\"", "info") or True
        p.anm_ask_day = self.day_no
        p.anm_asks = getattr(p, "anm_asks", 0) + 1
        self._mom_set(p, p.fatigue - B["anm.cut"])
        owe = dict(getattr(p, "anm_owe", None) or {})
        owe.setdefault(str(o.id), self.day_no)
        p.anm_owe = owe
        p.say(f"{o.name}이(가) 뭉친 어깨를 꾹꾹 주물러 준다. 아이고 시원해라! 몸이 한결 가볍다. {o.name}: \"다음엔 내 어깨도 부탁해요.\"", "good")
        return True

    def _cmd_anm_give(self, p, msg):
        o = self._anm_target(p, msg)
        if not o:
            return p.say("주물러 줄 이웃이 곁에 없다.") or True
        days = dict(getattr(p, "anm_give_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}: \"오늘은 됐어요. 고마워요.\"", "info") or True
        days[str(o.id)] = self.day_no
        p.anm_give_day = days
        p.anm_gives = getattr(p, "anm_gives", 0) + 1
        self._mom_set(p, getattr(p, "fatigue", 0.0) + B["anm.cost"])
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["anm.bond"])
        owe = dict(getattr(p, "anm_owe", None) or {})
        if owe.pop(str(o.id), None) is not None:
            p.anm_repaid = getattr(p, "anm_repaid", 0) + 1
            p.say(f"{o.name}의 어깨를 주물러 주었다. {o.name}: \"으아, 이제 서로 빚 없는 거예요!\"", "good")
        else:
            p.say(f"{o.name}의 어깨를 주물러 주었다. {o.name}: \"어머, 손이 약손이네요!\"", "good")
        p.anm_owe = owe
        return True

    def _step_anma(self, dt):
        self._anm_acc = getattr(self, "_anm_acc", 0.0) + dt
        if self._anm_acc < 10.0:
            return
        self._anm_acc = 0.0
        for p in self.people.values():
            owe = getattr(p, "anm_owe", None)
            if p.bot or not owe or not p.alive:
                continue
            for bid, day in list(owe.items()):
                if self.day_no - day <= B["anm.days"]:
                    continue
                owe.pop(bid, None)
                o = self.people.get(int(bid)) if str(bid).lstrip("-").isdigit() else None
                if o and o.bot:
                    o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
                    p.anm_late = getattr(p, "anm_late", 0) + 1
                    if p.active:
                        p.say(f"{o.name}이(가) 서운한 눈치다. \"내 어깨는 언제 주물러 줘요? 받기만 하고 말이야.\"", "warn")

    def anm_view(self, p):
        if p.bot:
            return None
        bs = self._anm_bots(p)
        if not bs:
            return None
        owe = getattr(p, "anm_owe", None) or {}
        given = getattr(p, "anm_give_day", None) or {}
        ask = None
        if getattr(p, "fatigue", 0.0) >= B["anm.need"] and getattr(p, "anm_ask_day", None) != self.day_no:
            o = next((o for o in bs if o.bot.helped.get(p.id, 0) >= B["anm.trust"]), None)
            if o:
                ask = [o.id, o.name, 1 if dist(o.x, o.y, p.x, p.y) <= B["anm.r"] else 0]
        o = next((o for o in bs if str(o.id) in owe and given.get(str(o.id)) != self.day_no), None) \
            or next((o for o in bs if given.get(str(o.id)) != self.day_no), None)
        give = [o.id, o.name, 1 if dist(o.x, o.y, p.x, p.y) <= B["anm.r"] else 0, 1 if str(o.id) in owe else 0] if o else None
        if not ask and not give:
            return None
        return {"ask": ask, "give": give, "owe": len(owe)}
