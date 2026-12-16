"""우물고누 (사백아흔둘째 장 "고누").

- 땅바닥에 막대로 판을 그리고 아는 주민 곁(B["gonu.reach"]m)에서 한 판 둔다 (gonu_open{id}). 한 주민과 하루 B["gonu.daily"]판.
- 판: 네 귀(0 왼위·1 오른위·2 왼아래·3 오른아래)와 가운데(4). 선은 귀-가운데 넷, 왼쪽(0-2)·오른쪽(1-3)·아래(2-3).
  위쪽 두 귀 사이(0-1)는 우물이라 길이 없다.
- 나는 아래 두 말(2·3), 주민은 위 두 말(0·1). 내가 먼저 둔다. 한 번에 말 하나를 선을 따라 빈 자리로 옮긴다 (gonu_move{f}).
  - 첫 수로 곧바로 가두어 이길 수는 없다 (옛 규칙).
  - 상대가 더 옮길 곳이 없으면 이긴다. B["gonu.max"]수가 넘으면 비긴다.
- 주민은 몇 수 앞을 내다본다 (깊이 B["gonu.depth"], 주민마다 실수할 때도 있다 B["gonu.blunder"]).
- 이기면 조가비 B["gonu.prize"]와 기쁨, 주민과 가까워진다. 지면 "한 수 물러 줄까?" 하고 웃는다.
- 기록: gonu(지금 판), gonu_day, gonu_plays, gonu_wins, gonu_draws.
"""
from ..config import B
from ..terrain import dist

EDGES = ((0, 4), (1, 4), (2, 4), (3, 4), (0, 2), (1, 3), (2, 3))
ADJ = {i: tuple(sorted({b for a, b in EDGES if a == i} | {a for a, b in EDGES if b == i})) for i in range(5)}
NAMES = ("왼쪽 위", "오른쪽 위", "왼쪽 아래", "오른쪽 아래", "가운데")


def _moves(board, side):
    """board: 5칸 (0 빈칸, 1 나, 2 주민). side 가 옮길 수 있는 (from, to)."""
    empty = board.index(0)
    return [(f, empty) for f in ADJ[empty] if board[f] == side]


def _play(board, f, t):
    b = list(board)
    b[t], b[f] = b[f], 0
    return b


def _score(board, side, depth):
    """side 차례에서 side 쪽 형세 (+1 이김, -1 짐)."""
    ms = _moves(board, side)
    if not ms:
        return -1
    if depth <= 0:
        return 0
    other = 2 if side == 1 else 1
    return max(-_score(_play(board, f, t), other, depth - 1) for f, t in ms)


class GonuSystem:
    COMMANDS = {"gonu_open": ("_cmd_gonu_open", True), "gonu_move": ("_cmd_gonu_move", True)}

    def gonu_view(self, p):
        g = getattr(p, "gonu", None)
        if not g:
            return None
        return [g["bot"], g["bname"], list(g["board"]), [f for f, _ in _moves(g["board"], 1)], g["n"]]

    def gonu_can(self, p):
        if getattr(p, "gonu", None) or self.dark > 0.5:
            return None
        days = getattr(p, "gonu_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d0 = days.get(str(o.id))
            if d0 and d0[0] == self.day_no and d0[1] >= B["gonu.daily"]:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_gonu_open(self, p, msg):
        if getattr(p, "gonu", None):
            return p.say("벌써 고누판 앞에 앉아 있다.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > B["gonu.reach"]:
            return p.say("고누 둘 이웃이 곁에 없다.")
        days = dict(getattr(p, "gonu_day", None) or {})
        d0 = days.get(str(o.id))
        n = d0[1] if d0 and d0[0] == self.day_no else 0
        if n >= B["gonu.daily"]:
            return p.say(f"{o.name}: \"오늘은 그만. 머리에 쥐 나겠어.\"")
        days[str(o.id)] = [self.day_no, n + 1]
        p.gonu_day = days
        p.gonu = {"bot": o.id, "bname": o.name, "board": [2, 2, 1, 1, 0], "n": 0}
        p.gonu_plays = getattr(p, "gonu_plays", 0) + 1
        p.say(f"{o.name}와(과) 땅바닥에 우물고누 판을 그렸다. 내 말은 아래 둘. 내가 먼저 둔다.", "info")
        return True

    def _cmd_gonu_move(self, p, msg):
        g = getattr(p, "gonu", None)
        if not g:
            return p.say("고누판이 없다.")
        o = self.people.get(g["bot"])
        if not o or not o.alive or dist(o.x, o.y, p.x, p.y) > B["gonu.reach"] + 3:
            p.gonu = None
            return p.say("상대가 자리를 떴다. 판을 쓸었다.")
        try:
            f = int(msg.get("f"))
        except (TypeError, ValueError):
            return p.say("옮길 말을 고르자.")
        legal = dict(_moves(g["board"], 1))
        if f not in legal:
            return p.say("그 말은 옮길 수 없다.")
        b = _play(g["board"], f, legal[f])
        g["n"] += 1
        if not _moves(b, 2) and g["n"] > 1:
            g["board"] = b
            return self._gonu_end(p, 1)
        if not _moves(b, 2):   # 첫 수로는 가두지 못한다: 무른다
            return p.say("첫 수로 곧바로 가둘 수는 없다. 다른 말을 옮기자.")
        g["board"] = b
        # 주민 차례
        ms = _moves(b, 2)
        if self.rng.random() < B["gonu.blunder"]:
            mv = ms[self.rng.randrange(len(ms))]
        else:
            depth = int(B["gonu.depth"])
            mv = max(ms, key=lambda m: (-_score(_play(b, *m), 1, depth), self.rng.random()))
        b = _play(b, *mv)
        g["board"] = b
        g["n"] += 1
        p.say(f"{g['bname']}이(가) {NAMES[mv[0]]} 말을 {NAMES[mv[1]]}(으)로 옮겼다.", "info")
        if not _moves(b, 1):
            return self._gonu_end(p, 2)
        if g["n"] >= B["gonu.max"]:
            return self._gonu_end(p, 0)
        return True

    def _gonu_end(self, p, who):
        g = p.gonu
        p.gonu = None
        o = self.people.get(g["bot"])
        if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        if who == 1:
            p.gonu_wins = getattr(p, "gonu_wins", 0) + 1
            n = int(B["gonu.prize"])
            if n > 0:
                p.inv["조가비"] = p.inv.get("조가비", 0) + n
            p.joy = max(getattr(p, "joy", 0.0), B["gonu.joy"])
            p.say(f"{g['bname']}의 말이 꼼짝 못 한다. 이겼다! (조가비 {n}) {g['bname']}: \"어라? 한 판 더!\"", "good")
            self.broadcast(f"{p.name}이(가) 우물고누에서 {g['bname']}을(를) 이겼다.", "info", p.x, p.y, 15)
        elif who == 2:
            p.say(f"내 말이 갇혔다. 졌다. {g['bname']}: \"한 수 물러 줄까? 하하.\"", "info")
        else:
            p.gonu_draws = getattr(p, "gonu_draws", 0) + 1
            p.say(f"말이 빙빙 돌기만 한다. 비겼다. {g['bname']}와(과) 마주 보고 웃었다.", "good")
        return True

    def _step_gonu(self, dt):
        self._gonu_acc = getattr(self, "_gonu_acc", 0.0) + dt
        if self._gonu_acc < 2.0:
            return
        self._gonu_acc = 0.0
        for p in self.people.values():
            g = getattr(p, "gonu", None)
            if not g:
                continue
            o = self.people.get(g["bot"])
            if not p.alive or not o or not o.alive or dist(o.x, o.y, p.x, p.y) > B["gonu.reach"] + 3:
                p.gonu = None
                if p.alive:
                    p.say("고누판을 두고 자리를 떴다. 판을 쓸었다.", "info")
