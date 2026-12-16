"""사슴벌레 씨름 (오백쉰셋째 장 "사슴벌레").

- 여름밤(어둠 ≥ 0.5), 곁(B["btl.tree_r"]m)에 나무가 있으면 수액 냄새에 모인 벌레를 찾는다 (btl_search, 밤마다 B["btl.tries"]번):
  B["btl.find"] 확률로 사슴벌레(힘 3~6), 그중 B["btl.rare"] 확률로 장수풍뎅이(힘 5~8). 한꺼번에 B["btl.max"]마리까지 기른다 (p.btl, 저장).
- 먹이 주기 (btl_feed{i}): 열매 1, 벌레마다 하루 한 번 → 힘 +B["btl.grow"] (최대 12).
- 씨름 (btl_fight{i, id}): 곁(B["btl.r"]m) 아는 주민의 벌레와 붙인다 (주민마다 하루 한 번, 그 벌레도 하루 한 번).
  주민 벌레 힘은 crc32(주민·날) 로 B["btl.bot_lo"]~B["btl.bot_hi"]. 이길 확률 = 내 힘 / (내 힘 + 상대 힘).
  이기면 힘 +1, 정 +1, 기쁨. 지면 그 벌레는 오늘 지쳐 쉰다.
- 벌레는 B["btl.days"]일 살고, 가을이 오면 모두 숲으로 돌아간다 (놓아줌).
- 기록: btl_found, btl_fights, btl_wins, btl_best(가장 센 힘), btl_day(밤 찾기 날, 횟수), btl_bot_day{봇: 날}.
"""
import zlib

from ..config import B
from ..core import CYCLE
from ..terrain import dist

STAG, RHINO = "사슴벌레", "장수풍뎅이"


class BeolleSystem:
    COMMANDS = {"btl_search": ("_cmd_btl_search", True), "btl_feed": ("_cmd_btl_feed", True), "btl_fight": ("_cmd_btl_fight", True)}

    def _btl_list(self, p):
        bs = getattr(p, "btl", None)
        if not isinstance(bs, list):
            bs = []
        keep = []
        for b in bs:
            if self.season != "여름" or self.day_no - b[2] >= B["btl.days"]:
                if not p.bot and p.active:
                    p.say(f"{b[0]}이(가) 날개를 펴고 숲으로 붕 날아갔다. 잘 가!" if self.season != "여름" else f"{b[0]}이(가) 기운이 다했다. 나무 밑에 고이 놓아 주었다.", "info")
                continue
            keep.append(b)
        p.btl = keep
        return keep

    def _btl_can_search(self, p):
        if self.season != "여름" or self.dark < 0.5:
            return False
        if not self.res_near(p.x, p.y, B["btl.tree_r"], kind="tree", need_amt=False):
            return False
        d = getattr(p, "btl_day", None) or [None, 0]
        return not (d[0] == self.day_no and d[1] >= B["btl.tries"])

    def _cmd_btl_search(self, p, msg):
        if not self._btl_can_search(p):
            return p.say("여름밤 나무 곁에서 찾자. (오늘 밤은 다 찾아봤을 수도)") or True
        bs = self._btl_list(p)
        if len(bs) >= B["btl.max"]:
            return p.say("벌레집이 꽉 찼다. 더는 못 기른다.") or True
        d = getattr(p, "btl_day", None) or [None, 0]
        p.btl_day = [self.day_no, (d[1] if d[0] == self.day_no else 0) + 1]
        if self.rng.random() >= B["btl.find"]:
            return p.say("나무껍질을 살살 뒤져 봤지만 개미만 바글바글하다.", "info") or True
        rare = self.rng.random() < B["btl.rare"]
        kind = RHINO if rare else STAG
        power = (5 if rare else 3) + int(self.rng.random() * 4)
        bs.append([kind, power, self.day_no, None, None])   # [종류, 힘, 잡은 날, 먹인 날, 진 날]
        p.btl = bs
        p.btl_found = getattr(p, "btl_found", 0) + 1
        p.btl_best = max(getattr(p, "btl_best", 0), power)
        p.say(f"수액 냄새 나는 나무 틈에서 {kind}을(를) 잡았다! " + ("뿔이 우람하다!" if rare else "집게가 번쩍번쩍!") + f" (힘 {power})", "good")
        return True

    def _btl_get(self, p, msg):
        bs = self._btl_list(p)
        try:
            i = int(msg.get("i", 0))
        except (TypeError, ValueError):
            i = 0
        return (i, bs[i]) if 0 <= i < len(bs) else (None, None)

    def _cmd_btl_feed(self, p, msg):
        i, b = self._btl_get(p, msg)
        if b is None:
            return p.say("먹일 벌레가 없다.") or True
        if b[3] == self.day_no:
            return p.say(f"{b[0]}은(는) 오늘 배불리 먹었다.") or True
        if not p.inv.get("열매"):
            return p.say("벌레 먹이로 열매가 하나 있어야 한다.") or True
        p.take("열매")
        b[3] = self.day_no
        b[1] = min(12, b[1] + int(B["btl.grow"]))
        p.btl_best = max(getattr(p, "btl_best", 0), b[1])
        p.say(f"{b[0]}이(가) 열매 즙을 쪽쪽 빨아 먹는다. 기운이 솟는다! (힘 {b[1]})", "good")
        return True

    def btl_bot_power(self, o):
        lo, hi = int(B["btl.bot_lo"]), int(B["btl.bot_hi"])
        return lo + zlib.crc32(f"{o.id}:{self.day_no}".encode()) % max(1, hi - lo + 1)

    def btl_rival(self, p):
        days = getattr(p, "btl_bot_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known or days.get(str(o.id)) == self.day_no:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        return best

    def _cmd_btl_fight(self, p, msg):
        i, b = self._btl_get(p, msg)
        if b is None:
            return p.say("붙일 벌레가 없다.") or True
        if b[4] == self.day_no:
            return p.say(f"{b[0]}은(는) 오늘 지쳐서 쉰다.") or True
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["btl.r"]:
            return p.say("벌레를 붙일 이웃이 곁에 없다.") or True
        days = dict(getattr(p, "btl_bot_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}: \"내 녀석은 오늘 한 판 했어. 내일 하자.\"", "info") or True
        days[str(o.id)] = self.day_no
        p.btl_bot_day = days
        p.btl_fights = getattr(p, "btl_fights", 0) + 1
        them = self.btl_bot_power(o)
        if self.rng.random() < b[1] / (b[1] + them):
            p.btl_wins = getattr(p, "btl_wins", 0) + 1
            b[1] = min(12, b[1] + 1)
            p.btl_best = max(getattr(p, "btl_best", 0), b[1])
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["btl.joy"])
            p.say(f"나뭇가지 위에서 {b[0]}와 {o.name}의 벌레(힘 {them})가 맞붙었다! 집게로 번쩍 들어 휙! 이겼다! (힘 {b[1]})", "good")
        else:
            b[4] = self.day_no
            p.say(f"{o.name}의 벌레(힘 {them})가 {b[0]}을(를) 밀어내 떨어뜨렸다. 졌다… {o.name}: \"내일 또 붙자!\"", "info")
        return True

    def btl_view(self, p):
        if p.bot:
            return None
        bs = self._btl_list(p) if getattr(p, "btl", None) else []
        can = 1 if self._btl_can_search(p) and len(bs) < B["btl.max"] else 0
        if not bs and not can:
            return None
        o = self.btl_rival(p) if bs else None
        return {"bugs": [[b[0], b[1], 1 if b[3] != self.day_no else 0, 1 if b[4] != self.day_no else 0] for b in bs], "search": can,
                "rival": [o.id, o.name, self.btl_bot_power(o)] if o else None}
