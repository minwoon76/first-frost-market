"""시소 (사백예순다섯째 장 "시소").

- **시소**(Struct, place "seesaw": 장작 4 + 돌 2, 돌도끼): 둥근 돌 받침 위에 긴 널을 얹은 놀이 기구.
  놀이터 시소에서 아이와 마주 앉던 기억.
- 곁(B["ss.r"]m)에서 "시소 타기"(ss_ride)로 한쪽에 앉는다. 혼자 앉으면 B["ss.call"]m 안 한가한 주민 하나가
  건너편에 앉으러 온다 (gather_at, bots.listen_maybe).
- 둘이 앉으면 B["ss.bounce"]초마다 콩닥 오르내린다 (기력 B["ss.stamina"]씩). B["ss.joy_n"]번마다 둘 다 기쁘고
  (joy B["ss.joy"]초) 서로 이름을 알며, 주민은 고마워한다 (helped).
- 무게(몸 B["ss.body"]kg + 짐 한 개 B["ss.kg"]kg)가 B["ss.heavy"]kg 넘게 차이 나면 한쪽으로 쿵 기울어 꿈쩍도 않는다:
  가방을 내려놓아야 탈 수 있다 (ss_stuck).
- 기록: ss_built, ss_bounces, ss_joys, ss_stuck.
"""
from ..config import B
from ..terrain import dist

SISO = "시소"


class SisoSystem:
    COMMANDS = {"ss_ride": ("_cmd_ss_ride", True)}

    def ss_built(self, p, name):
        if name != SISO:
            return
        p.ss_built = getattr(p, "ss_built", 0) + 1
        if p.ss_built <= 1 and not p.bot:
            p.say("마당에 시소를 놓았다. 퇴근길 놀이터에서 아이와 마주 앉던 저녁이 떠오른다.", "good")

    def ss_near(self, x, y):
        best, bd = None, B["ss.r"]
        for s in self.structs.values():
            if s.kind == SISO:
                d = dist(s.x, s.y, x, y)
                if d <= bd:
                    best, bd = s, d
        return best

    def ss_weight(self, o):
        return B["ss.body"] + o.count() * B["ss.kg"]

    def _ss_humans(self, s):
        return [o for o in self.people.values() if getattr(o, "ss_seat", None) == s.id]

    def _ss_riders(self, s):
        hs = self._ss_humans(s)
        ids = {o.id for o in hs}
        bots = sorted((b for b in self.people.values() if b.bot and b.alive and b.present and not b.downed
                       and getattr(b.bot, "listen_to", None) in ids and dist(b.x, b.y, s.x, s.y) <= B["ss.r"]),
                      key=lambda b: dist(b.x, b.y, s.x, s.y))
        return (hs + bots)[:2]

    def _cmd_ss_ride(self, p, msg):
        if getattr(p, "ss_seat", None) is not None:
            p.ss_seat = None
            return p.say("시소에서 내렸다.")
        s = self.ss_near(p.x, p.y)
        if not s:
            return p.say("시소 곁으로 가야 탈 수 있다.")
        if len(self._ss_riders(s)) >= 2:
            return p.say("시소 양쪽에 벌써 누가 앉아 있다.")
        p.ss_seat = s.id
        s._ss_stuck = False
        if len(self._ss_humans(s)) >= 2:
            return p.say("시소 건너편에 마주 앉았다.", "info")
        return p.say("시소 한쪽에 앉았다. 건너편에 누가 앉아 주면 좋겠다.", "info")

    def ss_view(self, p):
        sid = getattr(p, "ss_seat", None)
        s = self.structs.get(sid) if sid is not None else None
        if not s:
            return None
        r = self._ss_riders(s)
        other = next((o for o in r if o is not p), None)
        return [getattr(s, "_ss_state", 0), other.name if other else ""]

    def ss_wx(self):
        return [[s.id, s._ss_state] for s in self.structs.values() if s.kind == SISO and getattr(s, "_ss_state", 0)]

    def _step_siso(self, dt):
        self._ss_acc = getattr(self, "_ss_acc", 0.0) + dt
        if self._ss_acc < 0.5:
            return
        step, self._ss_acc = self._ss_acc, 0.0
        for s in [s for s in self.structs.values() if s.kind == SISO]:
            for o in self._ss_humans(s):
                if not o.alive or not o.present or o.downed or dist(o.x, o.y, s.x, s.y) > B["ss.r"] + 0.5:
                    o.ss_seat = None
            hs = self._ss_humans(s)
            if not hs:
                s._ss_state = 0
                continue
            host = hs[0]
            riders = self._ss_riders(s)
            if len(riders) < 2:
                s._ss_state, s._ss_t = 0, 0.0
                if getattr(host, "gather_until", 0.0) < self.t + 2:
                    host.gather_until, host.gather_at = self.t + B["ss.wait"], (s.x, s.y)
                if not any(b.bot and getattr(b.bot, "listen_to", None) == host.id for b in self.people.values()):
                    free = [b for b in self.people.values() if b.bot and b.alive and b.present and not b.downed and not b.action
                            and b.bot.role != "thief" and getattr(b.bot, "listen_to", None) is None and dist(b.x, b.y, s.x, s.y) < B["ss.call"]]
                    if free:
                        b = min(free, key=lambda b: dist(b.x, b.y, s.x, s.y))
                        b.bot.listen_to = host.id
                        b.bot.chat_maybe("seesaw", 30)
                continue
            a, c = riders
            if abs(self.ss_weight(a) - self.ss_weight(c)) > B["ss.heavy"]:
                if not getattr(s, "_ss_stuck", False):
                    s._ss_stuck = True
                    heavy = a if self.ss_weight(a) > self.ss_weight(c) else c
                    for o in riders:
                        if not o.bot:
                            o.ss_stuck = getattr(o, "ss_stuck", 0) + 1
                            o.say(("쿵! 내 쪽으로 기운 채 꿈쩍도 않는다. 가방이 너무 무겁다. 짐을 내려놓고 타자." if heavy is o
                                   else f"쿵! {heavy.name} 쪽으로 기운 채 꿈쩍도 않는다. 저쪽 짐이 너무 무겁다."), "warn")
                s._ss_state = 2
                continue
            s._ss_stuck = False
            s._ss_state = 1
            host.gather_until, host.gather_at = max(getattr(host, "gather_until", 0.0), self.t + 10), (s.x, s.y)
            s._ss_t = getattr(s, "_ss_t", 0.0) + step
            if s._ss_t < B["ss.bounce"]:
                continue
            s._ss_t -= B["ss.bounce"]
            s._ss_n = getattr(s, "_ss_n", 0) + 1
            for o in riders:
                if not o.bot:
                    o.stamina = max(0.0, o.stamina - B["ss.stamina"])
                    o.ss_bounces = getattr(o, "ss_bounces", 0) + 1
            if s._ss_n % int(max(1, B["ss.joy_n"])):
                continue
            for o in riders:
                other = c if o is a else a
                o.joy = max(getattr(o, "joy", 0.0), B["ss.joy"])
                o.known.add(other.id)
                if o.bot:
                    o.bot.helped[other.id] = o.bot.helped.get(other.id, 0) + 1
                    o.bot.chat_maybe("seesaw", 25)
                else:
                    o.ss_joys = getattr(o, "ss_joys", 0) + 1
                    if o.ss_joys == 1 or o.ss_joys % 5 == 0:
                        o.say(f"콩닥콩닥! {other.name}와(과) 시소를 오르내리며 깔깔 웃었다.", "good")
