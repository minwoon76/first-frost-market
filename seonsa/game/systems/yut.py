"""윷놀이 (쉰다섯째 장 "윷놀이").

- 나뭇가지를 반으로 쪼개 **윷**(가락 넷)을 깎는다. 가방에 있으면 이웃(4m 안)과 한 판 놀 수 있다 (yut_play).
- 던질 때마다 가락 넷이 엎어진 수로 도(1)·개(2)·걸(3)·윷(4)·모(5). 윷과 모는 한 번 더 던진다.
  먼저 B["yut.goal"] 칸에 닿는 쪽이 이긴다. 한 판 놀고 나면 B["yut.rest"] 초 쉬어야 다시 논다.
- 놀고 나면 둘 다 기분이 좋아지고 (B["yut.joy"] 초), 주민은 함께 논 사람을 오래 기억한다.
  곁(B["yut.crowd"] m)에 있던 주민은 구경하며 웃는다.
- 기록: yut_plays, yut_wins, yut_mo (모를 던진 수), yut_crowd (구경꾼 수 합).
"""
from ..config import B
from ..terrain import dist

STICKS = "윷"
NAMES = {1: "도", 2: "개", 3: "걸", 4: "윷", 5: "모"}


class YutSystem:
    COMMANDS = {
        "yut_play": ("_cmd_yut_play", True),
    }

    def yut_throw(self):
        """가락 넷 가운데 엎어진(배가 위) 수. 0 이면 모, 넷이면 윷."""
        flat = sum(1 for _ in range(4) if self.rng.random() < B["yut.flat"])
        return 5 if flat == 0 else flat

    def yut_turn(self):
        """한 차례: 윷·모가 나오면 이어 던진다. (던진 것들, 합)"""
        out = []
        while True:
            r = self.yut_throw()
            out.append(r)
            if r < 4 or len(out) >= 4:
                return out, sum(out)

    def yut_game(self):
        """(이긴 쪽 0/1, 점수, 첫 차례들, 각자 모 수)"""
        score, mo, shown = [0, 0], [0, 0], []
        side = 0
        for _ in range(200):
            throws, n = self.yut_turn()
            mo[side] += throws.count(5)
            score[side] += n
            if len(shown) < 4:
                shown.append((side, throws))
            if score[side] >= B["yut.goal"]:
                return side, score, shown, mo
            side = 1 - side
        return (0 if score[0] >= score[1] else 1), score, shown, mo

    def _cmd_yut_play(self, p, msg):
        if not p.has(STICKS):
            return p.say("윷이 있어야 논다. 나뭇가지를 쪼개 깎자.")
        o = self._person_near(p, msg.get("id"), 4.0)
        if not o or o.downed or not o.alive:
            return p.say("같이 놀 사람이 곁에 없다.")
        if o.bot and o.bot.role == "thief":
            return p.say("저 사람은 윷판엔 관심이 없어 보인다.")
        if self.t < getattr(p, "yut_next", 0) or self.t < getattr(o, "yut_next", 0):
            return p.say("방금 한 판 놀았다. 숨 좀 돌리고 다시 하자.")
        p.yut_next = o.yut_next = self.t + B["yut.rest"]
        win, score, shown, mo = self.yut_game()
        for q in (p, o):
            q.yut_plays = getattr(q, "yut_plays", 0) + 1
            q.joy = max(getattr(q, "joy", 0.0), B["yut.joy"])
        p.yut_mo = getattr(p, "yut_mo", 0) + mo[0]
        o.yut_mo = getattr(o, "yut_mo", 0) + mo[1]
        winner = p if win == 0 else o
        winner.yut_wins = getattr(winner, "yut_wins", 0) + 1
        crowd = [c for c in self.people.values() if c.bot and c is not p and c is not o and c.alive and c.present
                 and not c.downed and dist(c.x, c.y, p.x, p.y) < B["yut.crowd"]]
        p.yut_crowd = getattr(p, "yut_crowd", 0) + len(crowd)
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (2 if win == 1 else 1)
            o.bot.line("yut_win" if win == 1 else "yut_lose")
        for c in crowd[:2]:
            c.bot.chat_maybe("yut_watch", 20)
        if not p.bot:
            who = self.label_for(p, o)
            play = " · ".join(("나 " if s == 0 else f"{who} ") + "·".join(NAMES[r] for r in th) for s, th in shown)
            tail = f" 모 {mo[0]}번!" if mo[0] else ""
            if win == 0:
                p.say(f"{who}와(과) 윷놀이 한 판: {play} … 내가 이겼다! ({score[0]}:{score[1]}){tail}", "good")
            else:
                p.say(f"{who}와(과) 윷놀이 한 판: {play} … 아깝게 졌다. ({score[0]}:{score[1]}) 다음 판엔 모가 나오길!{tail}", "info")
            if crowd:
                p.say(f"구경꾼 {len(crowd)}명이 둘러서서 '윷이야!' '모야!' 하고 소리친다.", "info")
        self.witness(p, lambda w: f"{self.label_for(w, p)}와(과) {self.label_for(w, o)}이(가) 윷을 던지며 웃고 떠든다.", p.x, p.y, exclude=(o.id,))
        return True
