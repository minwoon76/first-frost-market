"""계 (이백일흔여덟째 장 "계").

- 이웃 곁(B["gye.r"]m)에서 "계 들자"고 청한다 (명령 gye_join{id}). 상대도 나에게 청했거나 상대가 주민(봇)이면
  한 계로 묶인다 (한 계에 B["gye.max"]명까지, 사람은 한 계만). 세계 저장 gyes {id: {m, pot, turn, paid, day}}.
- 장날마다 계원은 곗돈 B["gye.due"] 조가비를 붓는다 (명령 gye_pay). 주민은 저절로 붓는다.
  모두 부으면 그 자리에서 이번 차례 계원이 곗돈을 다 탄다 (차례는 돌아간다). 계원은 모두 기쁘다 (곗날 잔치).
- 장날이 저물도록 안 부은 계원은 "곗돈 떼먹음"이 쌓인다. B["gye.max_skip"]번이면 계에서 쫓겨난다.
  그날 모인 곗돈은 그래도 차례 계원이 탄다.
- 계를 나갈 수 있다 (명령 gye_leave): 낸 곗돈은 못 돌려받는다.
- 기록: gye_joins, gye_paid, gye_got(탄 조가비), gye_skips, gye_kicked.
"""
from ..config import B
from ..terrain import dist

MONEY = "조가비"


class GyeSystem:
    COMMANDS = {"gye_join": ("_cmd_gye_join", True), "gye_pay": ("_cmd_gye_pay", True), "gye_leave": ("_cmd_gye_leave", True)}

    def _gyes(self):
        if not hasattr(self, "gyes"):
            self.gyes = {}
        return self.gyes

    def gye_of(self, p):
        return next((g for g in self._gyes().values() if p.id in g["m"]), None)

    def _gye_members(self, g):
        return [self.people[i] for i in g["m"] if i in self.people and self.people[i].alive]

    def _cmd_gye_join(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or not o.present or dist(o.x, o.y, p.x, p.y) > B["gye.r"]:
            return p.say("계 들 이웃 곁으로 가자.")
        mine, theirs = self.gye_of(p), self.gye_of(o)
        if mine and mine is theirs:
            return p.say(f"{self.label_for(p, o)}과(와)는 벌써 한 계다.")
        if mine and theirs:
            return p.say(f"{self.label_for(p, o)}은(는) 벌써 다른 계에 들었다.")
        if not (o.bot or getattr(o, "gye_invite", None) == p.id):
            p.gye_invite = o.id
            if not o.bot:
                o.out.append({"k": "info", "m": f"{self.label_for(o, p)}이(가) \"우리 계 하나 듭시다. 장날마다 곗돈 붓고 차례로 탑시다\" 한다. (곁에서 계 들기)"})
            return p.say(f"{self.label_for(p, o)}에게 계를 들자고 청했다. 저쪽도 계 들기를 누르면 묶인다.", "info")
        g = mine or theirs
        if not g:
            gid = max(self._gyes().keys(), default=0) + 1
            g = self._gyes()[gid] = {"id": gid, "m": [], "pot": 0, "turn": 0, "paid": [], "day": None, "skips": {}}
        if len(g["m"]) + (0 if mine else 1) + (0 if theirs else 1) > int(B["gye.max"]):
            return p.say("계원이 꽉 찼다.")
        for x in (p, o):
            if x.id not in g["m"]:
                g["m"].append(x.id)
                x.gye_joins = getattr(x, "gye_joins", 0) + 1
            x.gye_invite = None
            x.known.add((o if x is p else p).id)
        p.joy = max(getattr(p, "joy", 0.0), B["gye.joy"] * 0.5)
        if not o.bot:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}과(와) 계를 들었다. 장날마다 곗돈 {int(B['gye.due'])} 조가비씩, 차례로 탄다."})
        return p.say(f"{self.label_for(p, o)}과(와) 계를 들었다 (계원 {len(g['m'])}명). 장날마다 곗돈 {int(B['gye.due'])} 조가비를 붓고, 차례가 오면 모인 곗돈을 다 탄다.", "good")

    def gye_due_now(self, p):
        g = self.gye_of(p)
        return bool(g and self.jangnal_day() and p.id not in g["paid"])

    def _gye_pay(self, g, x):
        if self.jangnal_day() and g["day"] != self.day_no:
            g["day"], g["paid"] = self.day_no, []
        if x.id in g["paid"]:
            return False
        due = int(B["gye.due"])
        if not x.bot:
            if not x.take(MONEY, due):
                return False
        g["pot"] += due
        g["paid"].append(x.id)
        x.gye_paid = getattr(x, "gye_paid", 0) + 1
        return True

    def _cmd_gye_pay(self, p, msg):
        g = self.gye_of(p)
        if not g:
            return p.say("든 계가 없다.")
        if not self.jangnal_day():
            return p.say(f"곗돈은 장날에 붓는다 (다음 장날까지 {self.jangnal_next()}일).")
        if p.id in g["paid"] and g["day"] == self.day_no:
            return p.say("오늘 곗돈은 벌써 부었다.")
        if not self._gye_pay(g, p):
            return p.say(f"곗돈 {int(B['gye.due'])} 조가비가 모자란다.")
        p.say(f"곗돈 {int(B['gye.due'])} 조가비를 부었다. 모인 곗돈 {g['pot']} 조가비.", "good")
        self._gye_settle(g)
        return True

    def _gye_settle(self, g, force=False):
        live = self._gye_members(g)
        if len(live) < 2 or g["pot"] <= 0:
            return False
        if not force and not all(x.id in g["paid"] for x in live):
            return False
        g["turn"] %= len(g["m"])
        tid = g["m"][g["turn"]]
        taker = self.people.get(tid)
        g["turn"] = (g["turn"] + 1) % len(g["m"])
        if not taker or not taker.alive:
            return False
        pot, g["pot"] = g["pot"], 0
        taker.add(MONEY, pot)
        taker.gye_got = getattr(taker, "gye_got", 0) + pot
        for x in live:
            x.joy = max(getattr(x, "joy", 0.0), B["gye.joy"])
            if x.bot:
                continue
            if x is taker:
                x.say(f"곗날이다! 이번 차례라 곗돈 {pot} 조가비를 몽땅 탔다. 목돈이 생겼다.", "good")
            else:
                x.out.append({"k": "good", "m": f"곗날이다. 이번엔 {self.label_for(x, taker)}이(가) 곗돈 {pot} 조가비를 탔다. 다음 차례를 기다리자."})
        return True

    def _step_gye(self, dt):
        gs = getattr(self, "gyes", None)
        if not gs:
            return
        jang = self.jangnal_day()
        for gid in list(gs):
            g = gs[gid]
            g["m"] = [i for i in g["m"] if i in self.people and self.people[i].alive]
            if len(g["m"]) < 2:
                for i in g["m"]:
                    if not self.people[i].bot:
                        self.people[i].say("계원이 다 떠나 계가 깨졌다.", "warn")
                del gs[gid]
                continue
            if jang and g["day"] != self.day_no:   # 장날 아침: 새 곗날
                g["day"], g["paid"] = self.day_no, []
            if jang:
                for x in self._gye_members(g):
                    if x.bot and x.id not in g["paid"]:
                        self._gye_pay(g, x)
                self._gye_settle(g)
                continue
            if g["day"] is not None and g["day"] != self.day_no and g.get("closed") != g["day"]:   # 장이 파했다: 안 부은 사람 셈
                g["closed"] = g["day"]
                for x in self._gye_members(g):
                    if x.id in g["paid"]:
                        continue
                    sk = g["skips"][str(x.id)] = g["skips"].get(str(x.id), 0) + 1
                    x.gye_skips = getattr(x, "gye_skips", 0) + 1
                    if sk >= int(B["gye.max_skip"]):
                        g["m"].remove(x.id)
                        x.gye_kicked = getattr(x, "gye_kicked", 0) + 1
                        if not x.bot:
                            x.say("곗돈을 거듭 떼먹어 계에서 쫓겨났다. 이웃 보기가 민망하다.", "danger")
                    elif not x.bot:
                        x.say("어제 장날 곗돈을 안 부었다. 계원들이 수군댄다. 또 그러면 쫓겨난다.", "warn")
                self._gye_settle(g, force=True)

    def _cmd_gye_leave(self, p, msg):
        g = self.gye_of(p)
        if not g:
            return p.say("든 계가 없다.")
        g["m"].remove(p.id)
        return p.say("계에서 빠졌다. 부은 곗돈은 못 돌려받는다.", "warn")

    def gye_view(self, p):
        g = self.gye_of(p)
        invited = [o.id for o in self.people.values() if getattr(o, "gye_invite", None) == p.id]
        if not g:
            return {"inv": invited} if invited else None
        live = self._gye_members(g)
        tid = g["m"][g["turn"] % len(g["m"])] if g["m"] else None
        return {"m": [x.id for x in live], "pot": g["pot"], "turn": self.label_for(p, self.people[tid]) if tid in self.people else "",
                "mine": tid == p.id, "paid": p.id in g["paid"] and g["day"] == self.day_no, "inv": invited}
