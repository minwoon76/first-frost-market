"""아카시아 잎 떼기 (오백열일곱째 장 "아카시아").

- 봄·여름 낮, 나무 곁(B["akc.tree"]m)에서 아카시아 잎줄기를 하나씩 꺾어 들고, 아는 주민(B["akc.reach"]m)과 가위바위보 (akc_open{id}).
  이긴 쪽이 제 줄기에서 잎을 하나 뗀다. 잎(B["akc.leaves"]장)을 먼저 다 뗀 쪽이 이긴다. 한 주민과 하루 B["akc.daily"]판.
- 가위바위보는 운이 아니라 사람 읽기다. 주민마다 버릇이 있다 (이름으로 정해짐):
  0 이기면 같은 것을 또 낸다, 1 가위→바위→보 차례로 돌린다, 2 주먹(바위)을 좋아한다.
  버릇은 B["akc.habit"] 만큼만 지키고 나머지는 아무거나. 지난 판에 주민이 낸 것을 보고 버릇을 읽자.
- 이기면 기쁨 B["akc.joy"], 지든 이기든 정 1 (helped).
- 잎 점 (akc_luv): 하루 한 번, 나무 곁에서 "좋아한다, 안 좋아한다…" 잎을 떼어 마음에 둔 이(짝, 없으면 가장 가까운 아는 이)를 점친다.
  "좋아한다"로 끝나면 기쁨 B["akc.luv_joy"].
- 기록: akc(지금 판, 저장 안 함), akc_day{봇: [날, 판]}, akc_plays, akc_wins, akc_luv_day, akc_luvs.
"""
import zlib

from ..config import B
from ..terrain import dist

HANDS = ("가위", "바위", "보")


def beats(m):
    """m 이 이기는 손."""
    return (m + 2) % 3


class AkasiaSystem:
    COMMANDS = {"akc_open": ("_cmd_akc_open", True), "akc_rps": ("_cmd_akc_rps", True), "akc_luv": ("_cmd_akc_luv", True)}

    def _akc_habit(self, bid):
        return zlib.crc32(f"akc:{bid}".encode()) % 3

    def _akc_tree(self, p, o=None):
        """나무 곁 (나 또는 같이 할 주민 곁)."""
        return any(bool(self.res_near(q.x, q.y, B["akc.tree"], "tree", need_amt=False)) for q in (p, o) if q is not None)

    def _akc_ok_time(self):
        return self.season in ("봄", "여름") and self.dark <= 0.4

    def akc_view(self, p):
        g = getattr(p, "akc", None)
        if not g:
            return None
        return [g["bot"], g["bname"], g["me"], g["it"], g["last"] if g["last"] is not None else -1, 1 if g["lastwin"] else 0, g["n"]]

    def akc_can(self, p):
        if p.bot or getattr(p, "akc", None) or not self._akc_ok_time():
            return None
        days = getattr(p, "akc_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d0 = days.get(str(o.id))
            if d0 and d0[0] == self.day_no and d0[1] >= B["akc.daily"]:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd and self._akc_tree(p, o):
                best, bd = o.id, d
        return best

    def akc_luv_can(self, p):
        return bool(not p.bot and getattr(p, "akc_luv_day", None) != self.day_no and self._akc_ok_time() and self._akc_tree(p))

    def _akc_pick(self, g):
        """주민이 낼 손 (버릇 + 흔들림)."""
        if self.rng.random() >= B["akc.habit"] or g["last"] is None:
            return 1 if (g["habit"] == 2 and g["last"] is None) else int(self.rng.random() * 3) % 3
        h = g["habit"]
        if h == 0:
            return g["last"] if g["lastwin"] else (g["last"] + 1) % 3
        if h == 1:
            return (g["last"] + 1) % 3
        return 1

    def _cmd_akc_open(self, p, msg):
        if getattr(p, "akc", None):
            return p.say("벌써 잎 떼기 중이다.")
        if not self._akc_ok_time():
            return p.say("아카시아 잎은 봄·여름 밝을 때 딴다.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["akc.reach"]:
            return p.say("같이 할 이웃이 곁에 없다.")
        if not self._akc_tree(p, o):
            return p.say("곁에 잎줄기를 꺾을 나무가 없다.")
        days = dict(getattr(p, "akc_day", None) or {})
        d0 = days.get(str(o.id))
        n = d0[1] if d0 and d0[0] == self.day_no else 0
        if n >= B["akc.daily"]:
            return p.say(f"{o.name}: \"오늘은 손이 아파. 내일 또 하자.\"")
        days[str(o.id)] = [self.day_no, n + 1]
        p.akc_day = days
        L = int(B["akc.leaves"])
        p.akc = {"bot": o.id, "bname": o.name, "me": L, "it": L, "habit": self._akc_habit(o.id), "last": None, "lastwin": False, "n": 0}
        p.akc_plays = getattr(p, "akc_plays", 0) + 1
        p.say(f"잎줄기를 하나씩 꺾어 들었다. 잎이 {L}장씩. {o.name}: \"가위, 바위, 보!\"", "info")
        return True

    def _cmd_akc_rps(self, p, msg):
        g = getattr(p, "akc", None)
        if not g:
            return p.say("잎 떼기를 하고 있지 않다.")
        try:
            m = int(msg.get("m"))
        except (TypeError, ValueError):
            return p.say("무얼 낼지 모르겠다.")
        if m not in (0, 1, 2):
            return p.say("무얼 낼지 모르겠다.")
        o = self.people.get(g["bot"])
        if not o or not o.alive or dist(o.x, o.y, p.x, p.y) > B["akc.reach"] * 2:
            p.akc = None
            return p.say("상대가 가 버렸다. 잎줄기만 손에 남았다.")
        bm = self._akc_pick(g)
        g["n"] += 1
        if bm == m:
            line = f"나 {HANDS[m]}, {g['bname']} {HANDS[bm]}. 비겼다! 다시."
            g["lastwin"] = False
        elif beats(m) == bm:
            g["me"] -= 1
            line = f"나 {HANDS[m]}, {g['bname']} {HANDS[bm]}. 이겼다! 잎 하나 똑. (남은 잎 {g['me']}장 · {g['bname']} {g['it']}장)"
            g["lastwin"] = False
        else:
            g["it"] -= 1
            line = f"나 {HANDS[m]}, {g['bname']} {HANDS[bm]}. 졌다… {g['bname']}이(가) 잎을 똑 뗀다. (남은 잎 {g['me']}장 · {g['bname']} {g['it']}장)"
            g["lastwin"] = True
        g["last"] = bm
        if g["me"] <= 0 or g["it"] <= 0:
            return self._akc_end(p, line, g["me"] <= 0)
        p.say(line, "info")
        return True

    def _akc_end(self, p, line, won):
        g = p.akc
        p.akc = None
        o = self.people.get(g["bot"])
        if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        if won:
            p.akc_wins = getattr(p, "akc_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["akc.joy"])
            p.say(f"{line} 마지막 잎을 떼고 맨 줄기를 흔들었다. 이겼다! {g['bname']}: \"한 판 더 해!\"", "good")
            self.broadcast(f"{p.name}이(가) 아카시아 잎 떼기에서 {g['bname']}을(를) 이겼다.", "info", p.x, p.y, 15)
        else:
            p.say(f"{line} {g['bname']}의 줄기가 먼저 맨숭맨숭해졌다. 졌다. {g['bname']}: \"헤헤, 내 손 읽기 어렵지?\"", "info")
        return True

    def _akc_sweetheart(self, p):
        sp = self.people.get(getattr(p, "spouse", None))
        if sp and sp.alive:
            return sp
        best, bd = None, 1e9
        for o in self.people.values():
            if o is p or not o.alive or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        return best

    def _cmd_akc_luv(self, p, msg):
        if getattr(p, "akc_luv_day", None) == self.day_no:
            return p.say("오늘은 벌써 점쳤다. 같은 날 두 번 치면 안 맞는댔다.")
        if not self._akc_ok_time() or not self._akc_tree(p):
            return p.say("봄·여름 낮, 나무 곁에서 잎줄기를 꺾어야 한다.")
        p.akc_luv_day = self.day_no
        who = self._akc_sweetheart(p)
        name = who.name if who else "아직 모를 누군가"
        n = 7 + int(self.rng.random() * 9)   # 7~15장
        p.akc_luvs = getattr(p, "akc_luvs", 0) + 1
        if n % 2 == 1:
            p.joy = max(getattr(p, "joy", 0.0), B["akc.luv_joy"])
            p.say(f"{name}을(를) 떠올리며 잎을 뗐다. 좋아한다, 안 좋아한다… ({n}장) …좋아한다! 얼굴이 화끈하다.", "good")
        else:
            p.say(f"{name}을(를) 떠올리며 잎을 뗐다. 좋아한다, 안 좋아한다… ({n}장) …안 좋아한다. 에이, 잎이 잘못 났겠지.", "info")
        return True
