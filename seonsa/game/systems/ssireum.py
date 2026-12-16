"""씨름 (예순여섯째 장 "씨름").

- 마른풀을 깔고 돌로 둘레를 두른 **씨름판**(Struct "씨름판", place "ssireum")을 집 곁에 놓는다.
- 씨름판 곁(B["ssireum.ring"] m)에서 이웃(4m 안)에게 샅바를 잡자고 청한다 (ssireum). 떠돌이 도둑도 씨름판에선 마다하지 않는다.
  이길 확률 = B["ssireum.base"] + (내 체력 - 상대 체력)/200 + 배부르면(배 60 넘게) B["ssireum.fed"], 아니면 그만큼 뺌
  + 북 흥(heung)이 있으면 B["ssireum.heung"]. 0.1~0.9 사이로 자른다.
  한 판 하면 그 사람과 B["ssireum.rest"] 초 쉬어야 다시 붙는다. 지면 배가 B["ssireum.tired"] 꺼진다.
- 하루에 B["ssireum.streak"] 판을 내리 이기면 **장사**: 쌀 B["ssireum.prize"] 되를 상으로 받고 온 세상에 이름이 난다.
- 곁(B["ssireum.crowd"] m)의 주민은 구경하며 소리친다.
- 기록: ssireum_plays, ssireum_wins, ssireum_streak/ssireum_day(오늘 내리 이긴 수), ssireum_champs, ssireum_crowd.
"""
from ..config import B
from ..terrain import dist

RING = "씨름판"
PRIZE = "쌀"


class SsireumSystem:
    COMMANDS = {
        "ssireum": ("_cmd_ssireum", True),
    }

    def ssireum_ring_near(self, p):
        return next((s for s in self.structs.values() if s.kind == RING and dist(s.x, s.y, p.x, p.y) <= B["ssireum.ring"]), None)

    def ssireum_chance(self, p, o):
        c = B["ssireum.base"] + (p.hp - o.hp) / 200.0
        c += B["ssireum.fed"] if p.hunger >= 60 else -B["ssireum.fed"]
        if self.t < getattr(p, "heung_until", 0):
            c += B["ssireum.heung"]
        return max(0.1, min(0.9, c)) if B["ssireum.base"] <= 1 else 1.0   # base 를 1 넘게 두면 늘 이긴다 (시험용)

    def _cmd_ssireum(self, p, msg):
        ring = self.ssireum_ring_near(p)
        if not ring:
            return p.say("씨름은 모래 깐 씨름판에서 한다. 씨름판 곁으로 가자.")
        o = self._person_near(p, msg.get("id"), 4.0)
        if not o or o.downed or not o.alive or o is p:
            return p.say("샅바를 잡을 상대가 곁에 없다.")
        rest = getattr(p, "ssireum_rest", {}) or {}
        if self.t < rest.get(str(o.id), 0):
            return p.say("방금 붙었던 상대다. 숨 좀 돌리고 다른 이웃과 붙어 보자.")
        rest[str(o.id)] = self.t + B["ssireum.rest"]
        p.ssireum_rest = rest
        if getattr(p, "ssireum_day", -1) != self.day_no:
            p.ssireum_day, p.ssireum_streak = self.day_no, 0
        won = self.rng.random() < self.ssireum_chance(p, o)
        for q in (p, o):
            q.ssireum_plays = getattr(q, "ssireum_plays", 0) + 1
            q.joy = max(getattr(q, "joy", 0.0), B["yut.joy"])
        crowd = [c for c in self.people.values() if c.bot and c is not p and c is not o and c.alive and c.present
                 and not c.downed and dist(c.x, c.y, ring.x, ring.y) < B["ssireum.crowd"]]
        p.ssireum_crowd = getattr(p, "ssireum_crowd", 0) + len(crowd)
        who = self.label_for(p, o)
        if won:
            p.ssireum_wins = getattr(p, "ssireum_wins", 0) + 1
            p.ssireum_streak = getattr(p, "ssireum_streak", 0) + 1
            if o.bot:
                if o.bot.role != "thief":
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.bot.line("ssireum_lose")
            p.say(f"{who}와(과) 샅바를 잡고 밀고 당기다 … 들배지기! 모래판에 눕혔다! (오늘 {p.ssireum_streak}연승)", "good")
        else:
            o.ssireum_wins = getattr(o, "ssireum_wins", 0) + 1
            p.ssireum_streak = 0
            p.hunger = max(0.0, p.hunger - B["ssireum.tired"])
            if o.bot:
                if o.bot.role != "thief":
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 2
                o.bot.line("ssireum_win")
            p.say(f"{who}와(과) 샅바를 잡았는데 … 안다리에 걸려 넘어졌다. 배를 채우고 힘을 길러 다시 붙자.", "info")
        for c in crowd[:2]:
            c.bot.chat_maybe("ssireum_watch", 20)
        if crowd:
            p.say(f"구경꾼 {len(crowd)}명이 둘러서서 '으라차!' 하고 소리친다.", "info")
        if won and p.ssireum_streak >= B["ssireum.streak"] and getattr(p, "ssireum_champ_day", -1) != self.day_no:   # 하루에 장사는 한 번
            p.ssireum_streak = 0
            p.ssireum_champ_day = self.day_no
            p.ssireum_champs = getattr(p, "ssireum_champs", 0) + 1
            n = max(0, p.add(PRIZE, int(B["ssireum.prize"])))
            p.out.append({"k": "got", "m": f"+{PRIZE} {n}", "item": PRIZE})
            p.say(f"내리 {int(B['ssireum.streak'])}판을 이겼다! 오늘의 장사다! 상으로 쌀 {n}되를 받았다.", "good")
            self.broadcast(f"{p.name}이(가) 씨름판에서 내리 {int(B['ssireum.streak'])}판을 이겨 장사가 되었다!", "legend")
        self.witness(p, lambda w: f"{self.label_for(w, p)}와(과) {self.label_for(w, o)}이(가) 씨름판에서 샅바를 잡고 붙었다.", p.x, p.y, exclude=(o.id,))
        return True
