"""우리 집에 왜 왔니 (육백여든아홉째 장 "우리 집에 왜 왔니").

- 곁(B["ujw.gather"]m)에 아는 이웃(봇)이 B["ujw.need"]명 넘게 모이면 낮에 편을 갈라 한다 (ujw_start, 하루 B["ujw.max"]판).
  우리 편: 나 + 이웃 하나. 저쪽 편: 나머지 이웃 (가장 많이 B["ujw.side"]명).
- "우리 집에 왜 왔니, 왜 왔니, 왜 왔니~" 두 줄이 손잡고 앞으로 뒤로 (B["ujw.chant"]초).
  "꽃 찾으러 왔단다 — 무슨 꽃을 찾으러 왔느냐" 하면 저쪽 편 아이 하나를 고른다 (ujw_call{id}): "○○ 꽃을 찾으러 왔단다!"
- 고른 아이와 가위바위보 (ujw_hand{h}: 0 가위 1 바위 2 보, 비기면 다시). 아이마다 손 버릇이 있다 —
  아카시아 잎 떼기(517장)에서 본 그 버릇 그대로 (이기면 또 내는 아이·차례로 돌리는 아이·주먹 좋아하는 아이).
  누구를 고르느냐가 솜씨다.
- 이기면 그 아이가 우리 편으로 온다. 지면 우리 편 아이가 저쪽으로 간다 (우리 편에 나만 남았으면 내가 끌려가 진다).
  저쪽 편을 다 데려오면 이긴다. B["ujw.rounds"]판이 지나면 비김.
- p.ujw 는 저장하지 않는다. 기록: ujw_games, ujw_wins.
"""
import math

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist

HANDS = ("가위", "바위", "보")


class UrijipSystem:
    COMMANDS = {"ujw_start": ("_cmd_ujw_start", True), "ujw_call": ("_cmd_ujw_call", True), "ujw_hand": ("_cmd_ujw_hand", True)}

    def _ujw_mates(self, p):
        return sorted((o for o in self.people.values() if o is not p and o.bot and o.alive and o.active and o.id in p.known
                       and dist(o.x, o.y, p.x, p.y) <= B["ujw.gather"]), key=lambda o: dist(o.x, o.y, p.x, p.y))

    def _ujw_left(self, p):
        return int(B["ujw.max"]) - (getattr(p, "ujw_today", 0) if getattr(p, "ujw_day", None) == self.day_no else 0)

    def _cmd_ujw_start(self, p, msg):
        if getattr(p, "ujw", None):
            return True
        if self.t % CYCLE >= DAY_LEN:
            return p.say("밤엔 못 논다. 낮에 하자.") or True
        if self._ujw_left(p) <= 0:
            return p.say("오늘은 목이 쉬도록 불렀다. 내일 하자.") or True
        mates = self._ujw_mates(p)
        if len(mates) < int(B["ujw.need"]):
            return p.say(f"편을 가르려면 아는 이웃이 {int(B['ujw.need'])}명은 곁에 있어야 한다.") or True
        if getattr(p, "ujw_day", None) != self.day_no:
            p.ujw_day, p.ujw_today = self.day_no, 0
        p.ujw_today += 1
        p.ujw_games = getattr(p, "ujw_games", 0) + 1
        mine = [mates[0].id]
        other = [o.id for o in mates[1:1 + int(B["ujw.side"])]]
        cx, cy = p.x, p.y - 3.0
        fires = [(f.x, f.y) for f in getattr(self, "fires", {}).values()]
        for k in range(16):   # 두 줄이 설 빈터 (집·불가에서 떨어진 곳)
            a = -1.571 + k * 0.785 + (k // 8) * 0.39
            r = 5.0 + (k // 8) * 3.0
            x, y = p.x + math.cos(a) * r, p.y + math.sin(a) * r
            if all(dist(s.x, s.y, x, y) > B["ujw.clear"] for s in self.structs.values()) and all(dist(fx, fy, x, y) > B["ujw.clear"] for fx, fy in fires):
                cx, cy = x, y
                break
        p.ujw = {"mine": mine, "other": other, "phase": 0, "until": self.t + B["ujw.chant"], "pick": None, "hist": {},
                 "round": 0, "x": cx, "y": cy, "last": None}
        p.say("\"우리 집에 왜 왔니, 왜 왔니, 왜 왔니~\" 두 줄로 손잡고 마주 섰다. 저쪽 편 아이를 하나씩 데려오자!", "good")
        return True

    def _ujw_bot_hand(self, g, bid):
        h = getattr(self, "_akc_habit", None)
        habit = h(bid) if h else 2
        last, lastwin = g["hist"].get(bid, (None, False))
        if self.rng.random() >= B["ujw.habit"] or last is None:
            if habit == 2 and last is None:
                return 1
            return int(self.rng.random() * 3) % 3
        if habit == 0:
            return last if lastwin else (last + 1) % 3
        if habit == 1:
            return (last + 1) % 3
        return 1

    def _cmd_ujw_call(self, p, msg):
        g = getattr(p, "ujw", None)
        if not g or g["phase"] != 1:
            return True
        bid = msg.get("id")
        if bid not in g["other"]:
            return p.say("저쪽 편 아이를 골라야지.") or True
        g["pick"], g["phase"] = bid, 2
        o = self.people.get(bid)
        p.say(f"\"{o.name if o else '그 아이'} 꽃을 찾으러 왔단다!\" — 앞으로 나와 가위바위보!", "info")
        return True

    def _cmd_ujw_hand(self, p, msg):
        g = getattr(p, "ujw", None)
        if not g or g["phase"] != 2:
            return True
        try:
            h = int(msg.get("h", -1)) % 3
        except (TypeError, ValueError):
            return True
        bid = g["pick"]
        o = self.people.get(bid)
        name = o.name if o else "그 아이"
        b = self._ujw_bot_hand(g, bid)
        g["last"] = (h, b, self.t)
        if h == b:
            g["hist"][bid] = (b, False)
            p.say(f"{HANDS[h]} 대 {HANDS[b]} — 비겼다! 다시.", "info")
            return True
        won = (h + 2) % 3 == b   # 가위(0)는 보(2)를, 바위(1)는 가위(0)를, 보(2)는 바위(1)를 이긴다
        g["hist"][bid] = (b, not won)
        g["round"] += 1
        if won:
            g["other"].remove(bid)
            g["mine"].append(bid)
            p.say(f"{HANDS[h]} 대 {HANDS[b]} — 이겼다! {name}이(가) 깡충깡충 우리 편으로 왔다.", "good")
            if not g["other"]:
                self._ujw_end(p, 1, "저쪽 편을 다 데려왔다! \"우리가 이겼다!\" 모두 한 줄로 손잡고 빙글빙글. 어릴 적 골목 같다.")
                return True
        else:
            if len(g["mine"]) <= 0:
                self._ujw_end(p, 0, f"{HANDS[h]} 대 {HANDS[b]} — 졌다. 우리 편엔 나밖에 없어 저쪽으로 끌려갔다. 그래도 깔깔 웃었다.")
                return True
            moved = g["mine"].pop()
            g["other"].append(moved)
            m = self.people.get(moved)
            p.say(f"{HANDS[h]} 대 {HANDS[b]} — 졌다. {m.name if m else '우리 편 아이'}이(가) 저쪽으로 넘어갔다.", "warn")
        if g["round"] >= B["ujw.rounds"]:
            self._ujw_end(p, -1, "해가 기울도록 주고받았다. 오늘은 비김. \"내일 또 하자!\"")
            return True
        g["phase"], g["until"], g["pick"] = 0, self.t + B["ujw.chant"], None
        return True

    def _ujw_end(self, p, res, why):
        g = p.ujw
        p.ujw = None
        p.ujw_result = (res, self.t, round(g["x"], 2), round(g["y"], 2))
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["ujw.ease"] * (1.0 if res == 1 else 0.5))
        for bid in g["mine"] + g["other"]:
            o = self.people.get(bid)
            if o and o.alive and o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (1 if res == 1 else 0)
        if res == 1:
            p.ujw_wins = getattr(p, "ujw_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["ujw.joy"])
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["ujw.hyang"])
            if p.ujw_wins == 1:
                self.chr_add(f"{p.name}이(가) 이웃들과 \"우리 집에 왜 왔니\"를 하며 저쪽 편을 다 데려왔다")
        p.say(why, "good" if res == 1 else "")

    def _step_urijip(self, dt):
        for p in self.people.values():
            g = getattr(p, "ujw", None)
            if not g:
                continue
            if not p.alive or not p.active or self.t % CYCLE >= DAY_LEN or dist(p.x, p.y, g["x"], g["y"]) > B["ujw.away"]:
                p.ujw = None
                continue
            if g["phase"] == 0 and self.t >= g["until"]:
                g["phase"] = 1
                p.say("\"꽃 찾으러 왔단다~\" \"무슨 꽃을 찾으러 왔느냐~\" 저쪽 편에서 누구를 데려올까?", "info")

    def ujw_view(self, p):
        """[단계(-2 할 수 있음, 1 하는 중, 3 끝), 차례(0 노래, 1 고르기, 2 가위바위보), 우리 편 [[id, 이름]], 저쪽 편 [[id, 이름]],
        고른 아이 id, 마지막 손 [내 손, 상대 손, 지난 초] 또는 None, 결과, 오늘 남은 판, 줄 x, y, 노래 남은 초]."""
        if p.bot:
            return None
        left = self._ujw_left(p)
        g = getattr(p, "ujw", None)

        def names(ids):
            return [[i, self.people[i].name] for i in ids if i in self.people]
        if g:
            last = [g["last"][0], g["last"][1], round(self.t - g["last"][2], 1)] if g["last"] else None
            return [1, g["phase"], names(g["mine"]), names(g["other"]), g["pick"], last, None, left,
                    round(g["x"], 2), round(g["y"], 2), round(max(0.0, g["until"] - self.t), 1)]
        res = getattr(p, "ujw_result", None)
        if res and self.t - res[1] < 4.0:
            return [3, 0, [], [], None, None, res[0], left, res[2], res[3], 0]
        if self.t % CYCLE >= DAY_LEN or left <= 0:
            return None
        n = len(self._ujw_mates(p))
        if n < int(B["ujw.need"]):
            return None
        return [-2, 0, [], [], None, None, None, left, None, None, n]
