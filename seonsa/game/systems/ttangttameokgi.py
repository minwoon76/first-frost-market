"""땅따먹기 (오백열두째 장 "땅따먹기").

- 아는 주민 곁(B["ddm.reach"]m)에서 밝을 때 땅에 다섯 칸×다섯 칸 판을 그린다 (ddm_open{id}). 한 주민과 하루 B["ddm.daily"]판.
  나는 왼쪽 위 모서리, 주민은 오른쪽 아래 모서리에서 시작한다.
- 번갈아 납작돌을 손가락으로 튕긴다 (ddm_flick{c}): 내 땅에서 한 칸 떨어진 빈 칸은 B["ddm.near"] 확률,
  두 칸 떨어진 빈 칸은 B["ddm.far"] 확률로 들어가 따먹는다. 두 칸을 건너 튕기면 가운데 빈 칸도 함께 먹는다.
  금을 넘으면 차례만 넘어간다.
- 주민은 기대값(확률 × 먹는 칸)이 큰 쪽을 고르되 솜씨가 사람마다 다르다. 판이 다 차거나 B["ddm.turns"]번이 지나면 땅이 많은 쪽이 이긴다.
- 이기면 기쁨 B["ddm.joy"], 이기든 지든 정 1.
- 기록: ddm(지금 판, 저장 안 함), ddm_day{봇: [날, 판]}, ddm_plays, ddm_wins, ddm_best(가장 많이 먹은 칸).
"""
import zlib

from ..config import B
from ..terrain import dist

N = 5


def _rc(c):
    return divmod(c, N)


def _cheb(a, b):
    (ra, ca), (rb, cb) = _rc(a), _rc(b)
    return max(abs(ra - rb), abs(ca - cb))


def _mid(a, b):
    (ra, ca), (rb, cb) = _rc(a), _rc(b)
    if (ra - rb) % 2 or (ca - cb) % 2:
        return None
    return ((ra + rb) // 2) * N + (ca + cb) // 2


class TtangttameokgiSystem:
    COMMANDS = {"ddm_open": ("_cmd_ddm_open", True), "ddm_flick": ("_cmd_ddm_flick", True)}

    def _ddm_moves(self, board, who):
        """[(칸, 확률, 먹는 칸 수)] — 내 땅에서 1·2칸 떨어진 빈 칸."""
        mine = [i for i, v in enumerate(board) if v == who]
        out = []
        for c in range(N * N):
            if board[c] != ".":
                continue
            d = min((_cheb(c, m) for m in mine), default=9)
            if d == 1:
                out.append((c, B["ddm.near"], 1))
            elif d == 2:
                gain = 1
                for m in mine:
                    if _cheb(c, m) == 2:
                        md = _mid(c, m)
                        if md is not None and board[md] == ".":
                            gain = 2
                            break
                out.append((c, B["ddm.far"], gain))
        out.sort(key=lambda t: -t[1] * t[2])
        return out

    def _ddm_take(self, board, c, who):
        board[c] = who
        mine = [i for i, v in enumerate(board) if v == who and i != c]
        if min((_cheb(c, m) for m in mine), default=9) == 2:
            for m in mine:
                if _cheb(c, m) == 2:
                    md = _mid(c, m)
                    if md is not None and board[md] == ".":
                        board[md] = who
                        return 2
        return 1

    def ddm_view(self, p):
        g = getattr(p, "ddm", None)
        if not g:
            return None
        opts = [[c, round(pr * 100), gain] for c, pr, gain in self._ddm_moves(g["board"], "A")[:6]]
        return [g["bot"], g["bname"], "".join(g["board"]), opts, g["turn"], int(B["ddm.turns"])]

    def ddm_can(self, p):
        if getattr(p, "ddm", None) or self.dark > 0.5 or p.bot:
            return None
        days = getattr(p, "ddm_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d0 = days.get(str(o.id))
            if d0 and d0[0] == self.day_no and d0[1] >= B["ddm.daily"]:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_ddm_open(self, p, msg):
        if getattr(p, "ddm", None):
            return p.say("벌써 땅따먹기 중이다.")
        if self.dark > 0.5:
            return p.say("어두워서 금이 안 보인다. 내일 하자.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["ddm.reach"]:
            return p.say("땅따먹기 할 이웃이 곁에 없다.")
        days = dict(getattr(p, "ddm_day", None) or {})
        d0 = days.get(str(o.id))
        n = d0[1] if d0 and d0[0] == self.day_no else 0
        if n >= B["ddm.daily"]:
            return p.say(f"{o.name}: \"손톱이 다 닳았어. 내일 하자.\"")
        days[str(o.id)] = [self.day_no, n + 1]
        p.ddm_day = days
        board = ["."] * (N * N)
        board[0], board[N * N - 1] = "A", "B"
        p.ddm = {"bot": o.id, "bname": o.name, "board": board, "turn": 0,
                 "skill": 0.7 + (zlib.crc32(f"ddm:{o.id}".encode()) % 30) / 100.0}
        p.ddm_plays = getattr(p, "ddm_plays", 0) + 1
        p.say(f"나뭇가지로 땅에 큰 네모를 긋고 다섯 칸씩 나눴다. {o.name}: \"내 땅은 저 끝이야. 먼저 튕겨!\"", "info")
        return True

    def _cmd_ddm_flick(self, p, msg):
        g = getattr(p, "ddm", None)
        if not g:
            return p.say("땅따먹기를 하고 있지 않다.")
        try:
            c = int(msg.get("c"))
        except (TypeError, ValueError):
            return p.say("어느 칸으로 튕길지 모르겠다.")
        mv = next((m for m in self._ddm_moves(g["board"], "A") if m[0] == c), None)
        if not mv:
            return p.say("거기는 튕겨서 닿을 수 없는 칸이다.")
        board = g["board"]
        r, col = _rc(c)
        if self.rng.random() < mv[1]:
            n = self._ddm_take(board, c, "A")
            line = f"톡! 돌이 {r + 1}줄 {col + 1}칸에 멈췄다. 땅 {n}칸을 먹었다."
        else:
            line = "톡… 돌이 금을 넘어갔다."
        g["turn"] += 1
        bm = self._ddm_moves(board, "B")
        if bm:
            pick = bm[0] if self.rng.random() < g["skill"] else bm[int(self.rng.random() * len(bm)) % len(bm)]
            if self.rng.random() < pick[1] * (0.7 + 0.3 * g["skill"]):
                n = self._ddm_take(board, pick[0], "B")
                line += f" {g['bname']}의 차례 — 톡, {n}칸 먹었다."
            else:
                line += f" {g['bname']}의 차례 — 아이고, 금을 넘었다."
        if "." not in board or g["turn"] >= B["ddm.turns"] or (not self._ddm_moves(board, "A") and not self._ddm_moves(board, "B")):
            return self._ddm_end(p, line)
        p.say(line, "info")
        return True

    def _ddm_end(self, p, line):
        g = p.ddm
        p.ddm = None
        a, b = g["board"].count("A"), g["board"].count("B")
        p.ddm_best = max(getattr(p, "ddm_best", 0), a)
        o = self.people.get(g["bot"])
        if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        if a > b:
            p.ddm_wins = getattr(p, "ddm_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["ddm.joy"])
            p.say(f"{line} 판이 끝났다. 내 땅 {a}칸, {g['bname']} {b}칸. 이겼다! {g['bname']}: \"땅 부자 났네!\"", "good")
        elif a < b:
            p.say(f"{line} 판이 끝났다. 내 땅 {a}칸, {g['bname']} {b}칸. 졌다. {g['bname']}: \"내 땅이 더 넓다!\"", "info")
        else:
            p.say(f"{line} 판이 끝났다. {a}칸씩 똑같다. 비겼다!", "good")
        return True
