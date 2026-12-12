"""소문 (오백스무째 장 "소문").

- 주민끼리 곁(B["somun.r"]m)에 모이면 B["somun.gap"]초마다 사람 얘기를 주고받는다 (_step_somun).
  한 주민이 고마워하는 사람(helped ≥ B["somun.good"])은, 그 사람을 모르는 다른 주민에게도 B["somun.chance"] 확률로
  좋은 소문이 난다: 듣는 주민 helped 1 (처음 보는데도 반긴다). 나쁜 짓(memory_bad ≥ 2)도 같은 식으로 번진다 (memory_bad 1).
- 소문을 들은 주민이 그 사람 곁(B["somun.meet"]m)에 처음 오면 "얘기 많이 들었어요!" 하고 서로 이름을 안다.
- 아는 주민에게 요즘 소문을 물을 수 있다 (somun_ask{id}, 하루 한 번 주민마다): 마을 연대기 최근 일 하나와,
  주민들이 나를 어떻게 말하는지 (좋게 말하는 주민 수·나쁘게 말하는 주민 수).
- 기록: smn_good(좋은 소문 난 번), smn_bad, smn_met(소문 듣고 반긴 주민), smn_asks, smn_ask_day{봇: 날}.
  주민 쪽 bot.smn_heard {pid: 1 좋음 / -1 나쁨} (저장 안 함).
"""
from ..config import B
from ..terrain import dist


class SomunSystem:
    COMMANDS = {"somun_ask": ("_cmd_somun_ask", True)}

    def _smn_bots(self):
        return [o for o in self.people.values() if o.bot and o.alive and o.active and not o.downed]

    def _step_somun(self, dt):
        self._smn_t = getattr(self, "_smn_t", 0.0) + dt
        if self._smn_t < B["somun.gap"]:
            return
        self._smn_t = 0.0
        bots = self._smn_bots()
        humans = [p for p in self.people.values() if not p.bot and p.alive]
        if not humans or len(bots) < 2:
            return
        for a in bots:
            for b in bots:
                if a is b or dist(a.x, a.y, b.x, b.y) > B["somun.r"]:
                    continue
                for h in humans:
                    self._smn_pass(a, b, h)
        for b in bots:   # 소문 들은 주민이 그 사람을 처음 만나면
            heard = getattr(b.bot, "smn_heard", None) or {}
            for pid, v in list(heard.items()):
                h = self.people.get(pid)
                if v != 1 or not h or h.bot or not h.active or dist(h.x, h.y, b.x, b.y) > B["somun.meet"]:
                    continue
                heard[pid] = 2   # 반겼음
                h.known.add(b.id)
                b.known.add(h.id)
                h.smn_met = getattr(h, "smn_met", 0) + 1
                h.say(f"{b.name}: \"혹시 {h.name} 님? 얘기 많이 들었어요! 다들 좋은 분이라던데요.\"", "good")

    def _smn_pass(self, a, b, h):
        ah, bh = a.bot.helped, b.bot.helped
        abad, bbad = getattr(a.bot, "memory_bad", {}), getattr(b.bot, "memory_bad", {})
        heard = getattr(b.bot, "smn_heard", None)
        if heard is None:
            heard = b.bot.smn_heard = {}
        if h.id in heard or h.id in b.known or bh.get(h.id, 0) or bbad.get(h.id, 0):
            return
        if abad.get(h.id, 0) >= 2:
            if self.rng.random() < B["somun.chance"]:
                bbad[h.id] = 1
                heard[h.id] = -1
                h.smn_bad = getattr(h, "smn_bad", 0) + 1
        elif ah.get(h.id, 0) >= B["somun.good"]:
            if self.rng.random() < B["somun.chance"]:
                bh[h.id] = 1
                heard[h.id] = 1
                h.smn_good = getattr(h, "smn_good", 0) + 1

    def somun_rep(self, p):
        good = bad = 0
        for o in self._smn_bots():
            if o.bot.memory_bad.get(p.id, 0) >= 2 or (getattr(o.bot, "smn_heard", None) or {}).get(p.id) == -1:
                bad += 1
            elif o.bot.helped.get(p.id, 0) >= 1:
                good += 1
        return [good, bad]

    def somun_can(self, p):
        """소문을 물을 만한 곁의 아는 주민 id."""
        if p.bot:
            return None
        days = getattr(p, "smn_ask_day", None) or {}
        best, bd = None, 30.0
        for o in self._smn_bots():
            if o.id in p.known and days.get(str(o.id)) != self.day_no:
                d = dist(o.x, o.y, p.x, p.y)
                if d < bd:
                    best, bd = o.id, d
        return best

    def _cmd_somun_ask(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["somun.ask_r"]:
            return p.say("소문을 물을 이웃이 곁에 없다.")
        days = dict(getattr(p, "smn_ask_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}: \"오늘 들은 얘긴 다 했어요. 내일 또 와요.\"")
        days[str(o.id)] = self.day_no
        p.smn_ask_day = days
        p.smn_asks = getattr(p, "smn_asks", 0) + 1
        chron = [c for c in (getattr(self, "chronicle", None) or []) if isinstance(c, (list, tuple)) and len(c) == 2]
        if chron:
            day, text = chron[-1 - int(self.rng.random() * min(5, len(chron)))]
            ago = self.day_no - day
            when = "오늘" if ago <= 0 else "어제" if ago == 1 else f"{ago}일 전에"
            news = f"{when} {text} …라더라고요."
        else:
            news = "요즘은 조용하네요. 별일 없는 게 제일이죠."
        good, bad = self.somun_rep(p)
        if bad > good:
            rep = f"그리고… 솔직히 말하면, {bad}명쯤은 {p.name} 님 조심하라더라고요."
        elif good >= 3:
            rep = f"아, 그리고 {p.name} 님 칭찬하는 사람이 {good}명은 돼요. 다들 고맙다고."
        elif good:
            rep = f"{p.name} 님 얘기도 들었어요. 좋은 얘기요."
        else:
            rep = f"{p.name} 님은… 아직 다들 잘 모르나 봐요. 도와주면 금방 소문나요."
        if isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (1 if p.smn_asks <= 1 else 0)
        p.say(f"{o.name}이(가) 목소리를 낮춘다. \"{news}\" {rep}", "info")
        return True
