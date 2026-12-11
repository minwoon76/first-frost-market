"""파출소 (사백스무째 장 "파출소").

- 발명(invent): 파출소(돌 8 + 장작 4 + 진흙 4 + 포승줄 1, 돌도끼; Struct "파출소", place "police"):
  돌담에 진흙을 바른 작은 집, 처마에 등불과 "파출소" 나무 현판. 동네 어귀 파란 지붕 파출소.
- 곁(B["pol.r"]m)에서 남의 가방을 뒤지면 B["pol.deter"] 확률로 "파출소 코앞이다" 하고 손을 빼고 수배된다
  (social._finish_steal 첫머리 pol_blocks).
- 수배된 사람이 파출소 곁(B["pol.catch"]m)에 오면 붙잡혀 B["rope.bound"]초 묶이고, 훔친 물건은 파출소 분실물로 맡겨진다
  (_step_pachulso). 파출소 주인이 분실물을 찾아 간다(pol_take{id}).
- 기록: pol_built, pol_deters, pol_caught, pol_returned.
"""
from ..config import B
from ..terrain import dist

POLICE = "파출소"


class PachulsoSystem:
    COMMANDS = {"pol_take": ("_cmd_pol_take", True)}

    def pol_built(self, p, name):
        if name != POLICE:
            return
        p.pol_built = getattr(p, "pol_built", 0) + 1
        if p.pol_built <= 1 and not p.bot:
            p.say("돌담에 진흙을 바르고 처마에 등불을 달았다. 나무 현판에 \"파출소\". 이제 동네 어귀가 든든하다.", "good")

    def _pol_near(self, x, y, r):
        best, bd = None, r
        for s in self.structs.values():
            if s.kind == POLICE:
                d = dist(s.x, s.y, x, y)
                if d <= bd:
                    best, bd = s, d
        return best

    def pol_blocks(self, thief, o):
        """social._finish_steal 첫머리: 파출소 코앞이면 손을 뺀다."""
        s = self._pol_near(o.x, o.y, B["pol.r"])
        if not s or self.rng.random() >= B["pol.deter"]:
            return False
        thief.wanted_until = self.t + B["rope.wanted"]
        owner = self.people.get(s.owner)
        if owner is not None:
            owner.pol_deters = getattr(owner, "pol_deters", 0) + 1
        thief.say("저만치 파출소 등불이 보인다. 덜컥 겁이 나 손을 뺐다.", "warn")
        o.out.append({"k": "alarm", "m": f"{self.label_for(o, thief)}이(가) 내 가방에 손을 대다 파출소 쪽을 보고 손을 뺐다! 수배됐다.", "who": thief.id})
        if o.bot:
            o.bot.memory_bad[thief.id] = o.bot.memory_bad.get(thief.id, 0) + 2
        return True

    def _step_pachulso(self, dt):
        self._pol_acc = getattr(self, "_pol_acc", 0.0) + dt
        if self._pol_acc < 2.0:
            return
        self._pol_acc = 0.0
        for p in self.people.values():
            if not p.alive or not p.present or not self.wanted(p) or self.bound(p):
                continue
            s = self._pol_near(p.x, p.y, B["pol.catch"])
            if not s:
                continue
            p.bound_until = self.t + B["rope.bound"]
            p.action = None
            p.mx = p.my = 0.0
            p.rope_caught = getattr(p, "rope_caught", 0) + 1
            back = 0
            for item in list(getattr(p, "stolen_goods", None) or []):
                if item and p.inv.get(item):
                    p.take(item, 1)
                    s.inv[item] = s.inv.get(item, 0) + 1
                    back += 1
            p.stolen_goods = []
            self.structs_changed = True
            owner = self.people.get(s.owner)
            if owner is not None:
                owner.pol_caught = getattr(owner, "pol_caught", 0) + 1
                owner.pol_returned = getattr(owner, "pol_returned", 0) + back
                if not owner.bot:
                    owner.out.append({"k": "good", "m": f"파출소 앞에서 수배된 {self.label_for(owner, p)}이(가) 붙잡혔다!" + (f" 훔친 물건 {back}개를 분실물로 맡았다." if back else "")})
            self.broadcast("\"거기 서!\" 파출소 앞에서 도둑이 붙잡혔다.", "sound", s.x, s.y, 40, snd="bell")
            if p.bot:
                p.bot.chat_maybe("rope", 0)
            else:
                p.out.append({"k": "alarm", "m": "파출소 앞에서 붙잡혔다! 훔친 물건을 내놓고 한동안 꼼짝 못 한다."})

    def _cmd_pol_take(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != POLICE or dist(s.x, s.y, p.x, p.y) > B["pol.reach"]:
            return p.say("파출소 곁에서 찾는다.")
        if s.owner != p.id:
            return p.say("분실물은 파출소를 지은 사람이 내준다.")
        got = 0
        for item in [k for k in s.inv if isinstance(s.inv.get(k), (int, float)) and s.inv[k] > 0]:
            n = p.add(item, int(s.inv[item]))
            if n:
                s.inv[item] -= n
                got += n
                if s.inv[item] <= 0:
                    del s.inv[item]
        if not got:
            return p.say("맡아 둔 분실물이 없거나 가방이 꽉 찼다.")
        self.structs_changed = True
        p.say(f"파출소에 맡겨 둔 분실물 {got}개를 찾았다.", "good")
        return True
