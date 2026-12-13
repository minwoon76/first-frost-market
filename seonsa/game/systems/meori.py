"""머리 깎기 (오백쉰아홉째 장 "머리 깎기").

- 머리카락은 날마다 자란다 (p.hcut_t: 마지막으로 깎은 때, 저장. 처음엔 온 날).
  B["hcut.long"]일 넘으면 덥수룩: 여름 땡볕 더위가 B["hcut.hot"]배 (heat.heat_k), 겨울밤 추위는 B["hcut.warm"]배 (survival 밤 추위).
- 깎는 법:
  - 혼자 (hcut_self, 돌날): 솜씨(p.hcut_skill)에 따라 B["hcut.self_ok"] + 솜씨 확률로 말끔, 아니면 "쥐 파먹은 머리"가
    B["hcut.bad_days"]일 간다 (곁 아는 주민이 하루 한 번 놀린다, 기쁨이 식는다).
  - 이웃에게 부탁 (hcut_ask{id}): 정 B["hcut.trust"] 넘는 아는 주민, B["hcut.bot_ok"] 확률로 말끔. 정 +1.
  - 이웃 머리를 깎아 주기 (hcut_give{id}, 돌날): 주민마다 B["hcut.bot_days"]일에 한 번. 말끔하면 정 +B["hcut.bond"],
    망치면 앙금 +1 (그래도 솜씨는 는다). 깎을 때마다 솜씨 +B["hcut.learn"] (최대 0.5).
- 기록: hcut_t, hcut_n, hcut_skill, hcut_bad_until, hcut_teased_day, hcut_given{봇: 날}, hcut_ask_day, hcut_gives, hcut_flops.
"""
from ..config import B
from ..core import CYCLE
from ..terrain import dist

BLADE = "돌날"


class MeoriSystem:
    COMMANDS = {"hcut_self": ("_cmd_hcut_self", True), "hcut_ask": ("_cmd_hcut_ask", True), "hcut_give": ("_cmd_hcut_give", True)}

    def hcut_days(self, p):
        t0 = getattr(p, "hcut_t", None)
        if t0 is None:
            t0 = p.hcut_t = getattr(p, "born", self.t)
        return (self.t - t0) / CYCLE

    def hcut_long(self, p):
        return not p.bot and self.hcut_days(p) >= B["hcut.long"]

    def hcut_heat(self, p):
        return B["hcut.hot"] if self.hcut_long(p) else 1.0

    def hcut_cold(self, p):
        return B["hcut.warm"] if self.hcut_long(p) and self.season == "겨울" else 1.0

    def _hcut_bad(self, p):
        return self.t < getattr(p, "hcut_bad_until", 0.0)

    def _hcut_done(self, p, ok, who):
        p.hcut_t = self.t
        p.hcut_n = getattr(p, "hcut_n", 0) + 1
        if ok:
            p.hcut_bad_until = 0.0
            p.say(f"{who} 덥수룩하던 머리가 말끔해졌다! 목덜미에 바람이 솔솔.", "good")
        else:
            p.hcut_bad_until = self.t + B["hcut.bad_days"] * CYCLE
            p.say(f"{who} 거울 삼아 물에 비춰 보니… 쥐가 파먹은 것 같다. 며칠은 놀림 받겠다.", "warn")

    def _hcut_learn(self, p):
        p.hcut_skill = min(0.5, getattr(p, "hcut_skill", 0.0) + B["hcut.learn"])

    def _cmd_hcut_self(self, p, msg):
        if not p.has(BLADE):
            return p.say("머리를 깎으려면 돌날이 있어야 한다.") or True
        if self.hcut_days(p) < 1:
            return p.say("머리는 오늘 깎았다.") or True
        ok = self.rng.random() < B["hcut.self_ok"] + getattr(p, "hcut_skill", 0.0)
        self._hcut_learn(p)
        self._hcut_done(p, ok, "돌날로 사각사각 혼자 깎았다.")
        return True

    def hcut_who(self, p, ask, reach=30.0):
        best, bd = None, reach
        given = getattr(p, "hcut_given", None) or {}
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            if ask and (o.bot.helped.get(p.id, 0) < B["hcut.trust"] or getattr(p, "hcut_ask_day", None) == self.day_no):
                continue
            if not ask:
                g = given.get(str(o.id))
                if g is not None and self.day_no - g < B["hcut.bot_days"]:
                    continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        return best

    def _hcut_target(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["hcut.r"]:
            return None
        return o

    def _cmd_hcut_ask(self, p, msg):
        o = self._hcut_target(p, msg)
        if not o:
            return p.say("머리를 맡길 이웃이 곁에 없다.") or True
        if getattr(p, "hcut_ask_day", None) == self.day_no:
            return p.say("오늘은 이미 부탁했다.") or True
        if o.bot.helped.get(p.id, 0) < B["hcut.trust"]:
            return p.say(f"{o.name}: \"남의 머리에 날붙이를 대기엔… 우리 아직 그렇게 친하진 않잖아요.\"", "info") or True
        if self.hcut_days(p) < 1:
            return p.say("머리는 오늘 깎았다.") or True
        p.hcut_ask_day = self.day_no
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        self._hcut_done(p, self.rng.random() < B["hcut.bot_ok"], f"{o.name}이(가) 뒤에 서서 조심조심 깎아 주었다.")
        return True

    def _cmd_hcut_give(self, p, msg):
        if not p.has(BLADE):
            return p.say("돌날이 있어야 깎아 준다.") or True
        o = self._hcut_target(p, msg)
        if not o:
            return p.say("머리를 깎아 줄 이웃이 곁에 없다.") or True
        given = dict(getattr(p, "hcut_given", None) or {})
        g = given.get(str(o.id))
        if g is not None and self.day_no - g < B["hcut.bot_days"]:
            return p.say(f"{o.name}: \"며칠 전에 깎았잖아요. 아직 짧아요.\"", "info") or True
        given[str(o.id)] = self.day_no
        p.hcut_given = given
        ok = self.rng.random() < B["hcut.self_ok"] + 0.2 + getattr(p, "hcut_skill", 0.0)
        self._hcut_learn(p)
        if ok:
            p.hcut_gives = getattr(p, "hcut_gives", 0) + 1
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["hcut.bond"])
            p.joy = max(getattr(p, "joy", 0.0), B["hcut.joy"])
            p.say(f"{o.name}의 머리를 말끔히 다듬어 주었다. {o.name}: \"와, 십 년은 젊어 보이겠네요!\"", "good")
        else:
            p.hcut_flops = getattr(p, "hcut_flops", 0) + 1
            o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
            p.say(f"앗, 너무 짧게 잘랐다. {o.name}: \"이게 뭐예요! 한동안 모자 쓰고 다녀야겠네…\"", "warn")
        return True

    def _step_meori(self, dt):
        self._hcut_acc = getattr(self, "_hcut_acc", 0.0) + dt
        if self._hcut_acc < 10.0:
            return
        self._hcut_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or not self._hcut_bad(p) or getattr(p, "hcut_teased_day", None) == self.day_no:
                continue
            o = next((o for o in self.people.values() if o.bot and o.alive and o.active and o.id in p.known
                      and dist(o.x, o.y, p.x, p.y) < B["hcut.r"] * 2), None)
            if o:
                p.hcut_teased_day = self.day_no
                p.joy = 0.0
                p.say(f"{o.name}: \"푸핫! 머리 누가 그랬어요? 쥐가 파먹었나?\" 얼굴이 화끈거린다.", "info")

    def hcut_view(self, p):
        if p.bot:
            return None
        days = self.hcut_days(p)
        long_ = 2 if days >= B["hcut.long"] * 2 else 1 if days >= B["hcut.long"] else 0
        ask = self.hcut_who(p, True) if long_ else None
        give = self.hcut_who(p, False) if p.has(BLADE) else None
        if not long_ and not give:
            return None
        return [int(days), long_, 1 if p.has(BLADE) and days >= 1 else 0,
                [ask.id, ask.name, 1 if dist(ask.x, ask.y, p.x, p.y) <= B["hcut.r"] else 0] if ask else None,
                [give.id, give.name, 1 if dist(give.x, give.y, p.x, p.y) <= B["hcut.r"] else 0] if give else None,
                1 if self._hcut_bad(p) else 0]
