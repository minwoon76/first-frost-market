"""구슬치기 (오백넷째 장 "구슬").

- 진흙을 동글동글 빚어 불에 구우면 구슬 여섯 알 (레시피 "구슬"). 아는 주민 곁(B["mbl.reach"]m)에서 구슬 홀짝을 한다 (mbl_open{id}).
  한 주민과 하루 B["mbl.daily"]판. 어두우면 못 한다. 내 구슬이 한 알은 있어야 한다.
- 한 판은 B["mbl.rounds"]번. 번갈아 한 사람은 주먹에 구슬을 쥐고(1~B["mbl.max"]알), 다른 사람은 홀·짝을 맞힌다.
  맞히면 쥔 만큼 가져오고, 틀리면 그만큼 내준다 (가진 만큼만).
  - 주민 차례(내가 맞히기, mbl_guess{g} 1 홀 0 짝): 주민마다 버릇이 있다. 어떤 이는 홀을, 어떤 이는 짝을 자주 쥔다.
    내가 본 그 주민의 홀·짝은 mbl_seen 에 쌓여 화면에 보인다 (보는 눈이 늘수록 잘 맞힌다).
  - 내 차례(내가 쥐기, mbl_hide{n}): 주민은 내 지난 쥐기를 기억한다 (mbl_hist). 한쪽만 쥐면 B["mbl.read"] 확률로 읽힌다.
- 주민 구슬 주머니는 B["mbl.start"]알로 시작해 하루마다 조금씩 채워진다 (w.mbl_bank, 저장 안 함). 주머니가 비면 판이 끝난다.
- 판이 끝나 B["mbl.big"]알 넘게 땄으면 그날 그 주민에게 딴 구슬을 돌려줄 수 있다 (mbl_back): 정 B["mbl.bond"], 기쁨.
- 기록: mbl(지금 판), mbl_day{봇: [날, 판 수]}, mbl_seen{봇: [홀, 번]}, mbl_hist, mbl_plays, mbl_won(딴 알 합), mbl_best, mbl_backs.
"""
import zlib

from ..config import B
from ..terrain import dist

HABITS = (0.2, 0.35, 0.65, 0.8)   # 주민이 홀을 쥘 확률


class GuseulSystem:
    COMMANDS = {"mbl_open": ("_cmd_mbl_open", True), "mbl_guess": ("_cmd_mbl_guess", True), "mbl_hide": ("_cmd_mbl_hide", True),
                "mbl_stop": ("_cmd_mbl_stop", True), "mbl_back": ("_cmd_mbl_back", True)}

    def _mbl_habit(self, o):
        return HABITS[zlib.crc32(f"mbl:{o.name}".encode()) % len(HABITS)]

    def _mbl_bank(self, bid):
        bank = getattr(self, "mbl_bank", None)
        if bank is None:
            bank = self.mbl_bank = {}
        k = str(bid)
        v = bank.get(k)
        if v is None or v[1] != self.day_no:
            n = int(B["mbl.start"]) if v is None else min(int(B["mbl.start"]), v[0] + int(B["mbl.refill"]))
            v = bank[k] = [n, self.day_no]
        return v

    def mbl_view(self, p):
        g = getattr(p, "mbl", None)
        if not g:
            return None
        seen = (getattr(p, "mbl_seen", None) or {}).get(str(g["bot"])) or [0, 0]
        return [g["bot"], g["bname"], g["round"], int(B["mbl.rounds"]), g["role"], self._mbl_bank(g["bot"])[0], seen[0], seen[1], g["net"]]

    def mbl_can(self, p):
        if getattr(p, "mbl", None) or self.dark > 0.5:
            return None
        days = getattr(p, "mbl_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d0 = days.get(str(o.id))
            if d0 and d0[0] == self.day_no and d0[1] >= B["mbl.daily"]:
                continue
            if self._mbl_bank(o.id)[0] <= 0:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def mbl_back_view(self, p):
        b = getattr(p, "mbl_back", None)
        return b[0] if b and b[1] == self.day_no else None

    def _cmd_mbl_open(self, p, msg):
        if getattr(p, "mbl", None):
            return p.say("벌써 구슬치기 중이다.")
        if self.dark > 0.5:
            return p.say("깜깜해서 주먹 속이 안 보인다. 내일 하자.")
        if p.inv.get("구슬", 0) < 1:
            return p.say("구슬이 한 알도 없다. 진흙을 빚어 구워 오자.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["mbl.reach"]:
            return p.say("구슬치기 할 이웃이 곁에 없다.")
        days = dict(getattr(p, "mbl_day", None) or {})
        d0 = days.get(str(o.id))
        n = d0[1] if d0 and d0[0] == self.day_no else 0
        if n >= B["mbl.daily"]:
            return p.say(f"{o.name}: \"오늘은 그만. 손가락이 저려.\"")
        if self._mbl_bank(o.id)[0] <= 0:
            return p.say(f"{o.name}: \"구슬 주머니가 텅 비었어… 내일 하자.\"")
        days[str(o.id)] = [self.day_no, n + 1]
        p.mbl_day = days
        p.mbl = {"bot": o.id, "bname": o.name, "round": 1, "role": 0, "k": 0, "net": 0}
        p.mbl_plays = getattr(p, "mbl_plays", 0) + 1
        self._mbl_bot_hides(p)
        p.say(f"{o.name}: \"구슬 홀짝! 내가 먼저 쥘게.\" 주먹을 등 뒤로 숨겼다 내민다. 홀일까 짝일까?", "info")
        return True

    def _mbl_bot_hides(self, p):
        g = p.mbl
        o = self.people.get(g["bot"])
        top = max(1, min(int(B["mbl.max"]), self._mbl_bank(g["bot"])[0]))
        odd = self.rng.random() < (self._mbl_habit(o) if o else 0.5)
        ks = [k for k in range(1, top + 1) if (k % 2 == 1) == odd] or list(range(1, top + 1))
        g["k"] = ks[int(self.rng.random() * len(ks)) % len(ks)]

    def _mbl_move(self, p, n, to_me):
        """구슬 n알을 옮긴다 (가진 만큼만). 옮긴 수."""
        g = p.mbl
        bank = self._mbl_bank(g["bot"])
        if to_me:
            n = min(n, bank[0])
            bank[0] -= n
            p.inv["구슬"] = p.inv.get("구슬", 0) + n
            g["net"] += n
        else:
            n = min(n, p.inv.get("구슬", 0))
            p.inv["구슬"] = p.inv.get("구슬", 0) - n
            if p.inv["구슬"] <= 0:
                p.inv.pop("구슬", None)
            bank[0] += n
            g["net"] -= n
        return n

    def _cmd_mbl_guess(self, p, msg):
        g = getattr(p, "mbl", None)
        if not g or g["role"] != 0:
            return p.say("지금은 맞힐 차례가 아니다.")
        guess = 1 if msg.get("g") in (1, "1", "홀") else 0
        k = g["k"]
        seen = dict(getattr(p, "mbl_seen", None) or {})
        s = list(seen.get(str(g["bot"])) or [0, 0])
        s[0] += k % 2
        s[1] += 1
        seen[str(g["bot"])] = s
        p.mbl_seen = seen
        word = "홀" if k % 2 else "짝"
        if (k % 2) == guess:
            n = self._mbl_move(p, k, True)
            p.say(f"{g['bname']}이(가) 주먹을 편다. {k}알, {word}! 맞혔다. 구슬 {n}알을 가져왔다.", "good")
        else:
            n = self._mbl_move(p, k, False)
            p.say(f"{g['bname']}이(가) 주먹을 편다. {k}알, {word}… 틀렸다. 구슬 {n}알을 내줬다.", "info")
        g["role"] = 1
        return self._mbl_next(p)

    def _cmd_mbl_hide(self, p, msg):
        g = getattr(p, "mbl", None)
        if not g or g["role"] != 1:
            return p.say("지금은 쥘 차례가 아니다.")
        try:
            n = int(msg.get("n"))
        except (TypeError, ValueError):
            return p.say("몇 알을 쥘지 모르겠다.")
        if n < 1 or n > int(B["mbl.max"]) or n > p.inv.get("구슬", 0):
            return p.say("그만큼 쥘 구슬이 없다.")
        hist = list(getattr(p, "mbl_hist", None) or [])[-4:]
        guess = None
        if len(hist) >= 2:
            odd = sum(hist)
            lean = 1 if odd * 2 > len(hist) else 0 if odd * 2 < len(hist) else None
            if lean is not None and abs(odd * 2 - len(hist)) >= len(hist) // 2 and self.rng.random() < B["mbl.read"]:
                guess = lean
        read = guess is not None
        if guess is None:
            guess = 1 if self.rng.random() < 0.5 else 0
        hist.append(n % 2)
        p.mbl_hist = hist[-6:]
        word = "홀" if guess else "짝"
        if (n % 2) == guess:
            m = self._mbl_move(p, n, False)
            p.say(f"{g['bname']}: \"{word}!\" " + ("\"너 또 그쪽이지?\" " if read else "") + f"들켰다. 구슬 {m}알을 내줬다.", "info")
        else:
            m = self._mbl_move(p, n, True)
            p.say(f"{g['bname']}: \"{word}!\" 주먹을 펴 보인다. {n}알! 속였다. 구슬 {m}알을 받았다.", "good")
        g["role"] = 0
        g["round"] += 1
        return self._mbl_next(p)

    def _mbl_next(self, p):
        g = p.mbl
        if g["round"] > int(B["mbl.rounds"]) or p.inv.get("구슬", 0) <= 0 or self._mbl_bank(g["bot"])[0] <= 0:
            return self._mbl_end(p)
        if g["role"] == 0:
            self._mbl_bot_hides(p)
        return True

    def _cmd_mbl_stop(self, p, msg):
        if not getattr(p, "mbl", None):
            return p.say("구슬치기를 하고 있지 않다.")
        return self._mbl_end(p)

    def _mbl_end(self, p):
        g = p.mbl
        p.mbl = None
        o = self.people.get(g["bot"])
        if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        net = g["net"]
        if net > 0:
            p.mbl_won = getattr(p, "mbl_won", 0) + net
            p.mbl_best = max(getattr(p, "mbl_best", 0), net)
            p.joy = max(getattr(p, "joy", 0.0), B["mbl.joy"])
            tail = ""
            if net >= B["mbl.big"]:
                p.mbl_back = [g["bot"], self.day_no, net]
                tail = f" {g['bname']}이(가) 빈 주머니를 만지작거린다…"
            p.say(f"구슬치기 끝! {net}알을 땄다.{tail}", "good")
            self.broadcast(f"{p.name}이(가) 구슬치기에서 {g['bname']}의 구슬 {net}알을 땄다.", "info", p.x, p.y, 15)
        elif net < 0:
            p.say(f"구슬치기 끝. {-net}알을 잃었다. {g['bname']}: \"다음엔 내 버릇을 잘 봐 둬. 헤헤.\"", "info")
        else:
            p.say(f"구슬치기 끝. 본전이다. {g['bname']}: \"재밌었다!\"", "good")
        return True

    def _cmd_mbl_back(self, p, msg):
        b = getattr(p, "mbl_back", None)
        if not b or b[1] != self.day_no:
            return p.say("돌려줄 구슬이 없다.")
        o = self.people.get(b[0])
        if not o or not o.alive or dist(o.x, o.y, p.x, p.y) > B["mbl.reach"] * 2:
            return p.say("구슬을 돌려줄 이웃이 곁에 없다.")
        n = min(b[2], p.inv.get("구슬", 0))
        p.mbl_back = None
        if n <= 0:
            return p.say("돌려줄 구슬이 없다.")
        p.inv["구슬"] -= n
        if p.inv["구슬"] <= 0:
            p.inv.pop("구슬", None)
        self._mbl_bank(o.id)[0] += n
        if o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["mbl.bond"])
        p.mbl_backs = getattr(p, "mbl_backs", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["mbl.joy"])
        p.say(f"딴 구슬 {n}알을 {o.name}의 주머니에 도로 넣어 줬다. {o.name}: \"정말? …너 좋은 사람이구나!\"", "good")
        return True
