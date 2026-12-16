"""등 긁기 (오백쉰한째 장 "등 긁기").

- 20초마다 B["dgk.base"] 확률로 등 한가운데가 근질근질해진다 (dgk_until, B["dgk.secs"]초).
  땀이 나면(더위 heat ≥ 50) B["dgk.sweat"]배, 이가 들끓으면(chambit lice_itchy) B["dgk.lice"]배.
- 가려운 동안엔 일이 B["dgk.slow"]배 느리다 (dgk_slow: 채집·만들기). 손은 등 한가운데에 안 닿는다.
- 긁는 법:
  · 혼자 용쓰기 (dgk_self): B["dgk.reach"] 확률로만 닿는다. 못 닿으면 기운 B["dgk.strain"]만 빠진다.
  · 나무에 비비기 (dgk_tree): 곁(B["dgk.tree_r"]m)에 나무가 있으면 곰처럼 비빈다. 곁 이웃이 보면 깔깔 웃는다 (주민 기쁨).
  · 이웃에게 부탁 (dgk_ask{id}): 곁(B["dgk.r"]m) 아는 주민에게 주민마다 하루 한 번. "조금 위… 왼쪽… 거기!" 서로 정 +1.
  · 효자손 (대나무로 만든다, items 쓰기): 언제든 시원하게.
- 시원하게 긁으면 기쁨 B["dgk.joy"]초.
- 기록: dgk_n, dgk_selfs, dgk_trees, dgk_asks, dgk_hands, dgk_day{봇: 날}.
"""
from ..config import B
from ..terrain import dist

HAND = "효자손"


class DeunggeukSystem:
    COMMANDS = {"dgk_self": ("_cmd_dgk_self", True), "dgk_tree": ("_cmd_dgk_tree", True), "dgk_ask": ("_cmd_dgk_ask", True)}

    def dgk_on(self, p):
        return getattr(p, "dgk_until", 0.0) > self.t

    def dgk_slow(self, p):
        return B["dgk.slow"] if not p.bot and self.dgk_on(p) else 1.0

    def _step_deunggeuk(self, dt):
        self._dgk_t = getattr(self, "_dgk_t", 0.0) + dt
        if self._dgk_t < 20.0:
            return
        self._dgk_t = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or p.downed or self.dgk_on(p):
                continue
            if p.action and p.action.get("kind") == "sleep":
                continue
            k = B["dgk.base"]
            if getattr(p, "heat", 0.0) >= 50:
                k *= B["dgk.sweat"]
            if self.lice_itchy(p):
                k *= B["dgk.lice"]
            k *= self.gml_itch(p)   # 갈옷 (galot.py)
            if self.rng.random() < k:
                p.dgk_until = self.t + B["dgk.secs"]
                p.dgk_n = getattr(p, "dgk_n", 0) + 1
                p.say("어우, 등 한가운데가 근질근질! 손이 안 닿는 바로 거기다." + (" (효자손이 있었으면…)" if not p.has(HAND) and p.dgk_n <= 2 else ""), "info")

    def _dgk_relief(self, p, line):
        p.dgk_until = 0.0
        p.joy = max(getattr(p, "joy", 0.0), B["dgk.joy"])
        p.say(line, "good")

    def _dgk_tree_near(self, p):
        return bool(self.res_near(p.x, p.y, B["dgk.tree_r"], kind="tree", need_amt=False))

    def _cmd_dgk_self(self, p, msg):
        if not self.dgk_on(p):
            return p.say("가려운 데가 없다.") or True
        p.dgk_selfs = getattr(p, "dgk_selfs", 0) + 1
        if self.rng.random() < B["dgk.reach"]:
            self._dgk_relief(p, "팔을 뒤로 꺾어 꺾어… 닿았다! 벅벅. 아이고 시원해.")
        else:
            p.stamina = max(0.0, p.stamina - B["dgk.strain"])
            p.say("팔을 위로, 아래로 꺾어 봐도 딱 거기만 안 닿는다. 으으으…", "info")
        return True

    def _cmd_dgk_tree(self, p, msg):
        if not self.dgk_on(p):
            return p.say("가려운 데가 없다.") or True
        if not self._dgk_tree_near(p):
            return p.say("등을 비빌 나무가 곁에 없다.") or True
        p.dgk_trees = getattr(p, "dgk_trees", 0) + 1
        watch = [o for o in self.people.values() if o is not p and o.alive and o.active and dist(o.x, o.y, p.x, p.y) <= B["dgk.r"] * 2]
        for o in watch:
            o.joy = max(getattr(o, "joy", 0.0), 30.0)
        self._dgk_relief(p, "나무 둥치에 등을 대고 곰처럼 위아래로 쓱쓱… 아~ 시원하다!"
                         + (f" {watch[0].name}이(가) 그걸 보고 배를 잡고 웃는다." if watch else ""))
        return True

    def dgk_ask_to(self, p):
        if p.bot or not self.dgk_on(p):
            return None
        days = getattr(p, "dgk_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known or days.get(str(o.id)) == self.day_no:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_dgk_ask(self, p, msg):
        if not self.dgk_on(p):
            return p.say("가려운 데가 없다.") or True
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["dgk.r"]:
            return p.say("긁어 달랄 이웃이 곁에 없다.") or True
        days = dict(getattr(p, "dgk_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}: \"아까 긁어 줬잖아. 또?\"", "info") or True
        days[str(o.id)] = self.day_no
        p.dgk_day = days
        p.dgk_asks = getattr(p, "dgk_asks", 0) + 1
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        self._dgk_relief(p, f"\"{o.name}, 등 좀 긁어 줘.\" — \"여기? 조금 위? 왼쪽?\" \"거기, 거기!\" 벅벅벅. 둘이 한참 웃었다.")
        return True

    def dgk_use_hand(self, p):
        """items._use: 효자손"""
        if not self.dgk_on(p):
            return p.say("효자손으로 등을 톡톡. 지금은 가렵지 않다.", "info")
        p.dgk_hands = getattr(p, "dgk_hands", 0) + 1
        self._dgk_relief(p, "효자손을 쑥 넣어 벅벅벅! 손이 닿지 않던 바로 거기. 효자가 따로 없다.")

    def dgk_made(self, p, name):
        if name == HAND and not p.bot and not getattr(p, "dgk_hand_made", 0):
            p.dgk_hand_made = 1
            p.say("대나무 끝을 쪼개 손가락처럼 구부렸다. 효자손! 이제 등 가려울 걱정 없다.", "good")

    def dgk_view(self, p):
        if p.bot or not self.dgk_on(p):
            return None
        return [1 if p.has(HAND) else 0, 1 if self._dgk_tree_near(p) else 0, self.dgk_ask_to(p)]
