"""닭싸움 (오백아홉째 장 "닭싸움").

- 아는 주민 곁(B["dks.reach"]m)에서 한 발을 들고 무릎을 맞댄다 (dks_open{id}). 한 주민과 하루 B["dks.daily"]판, 밝을 때만.
- 차례마다 셋 중 하나를 고른다 (dks_move{m}): 0 내리찍기, 1 걷어올리기, 2 밀치기.
  내리찍기는 걷어올리기를, 걷어올리기는 밀치기를, 밀치기는 내리찍기를 이긴다. 진 쪽은 휘청 (균형 B["dks.hit"]).
  같으면 무릎만 부딪고 둘 다 조금씩 (B["dks.bump"]). 균형이 0이 되면 든 발이 땅에 닿아 진다.
- 주민은 수를 내기 전 몸짓을 한다 (무릎을 높이 든다 → 내리찍기, 몸을 낮춘다 → 걷어올리기, 어깨를 앞으로 → 밀치기).
  몸짓은 B["dks.tell"] 확률로 참이고, 나머지는 속임수. 주민마다 즐겨 쓰는 수가 있다.
- 기운이 B["dks.stam"]씩 든다. 이기면 기쁨 B["dks.joy"], 지든 이기든 정 1.
- 기록: dks(지금 판, 저장 안 함), dks_day{봇: [날, 판]}, dks_plays, dks_wins.
"""
import zlib

from ..config import B
from ..terrain import dist

MOVES = ("내리찍기", "걷어올리기", "밀치기")
TELLS = ("무릎을 높이 치켜든다", "몸을 낮게 웅크린다", "어깨를 앞으로 들이민다")
BEATS = {0: 1, 1: 2, 2: 0}   # 이 수가 이기는 수


class DakssaumSystem:
    COMMANDS = {"dks_open": ("_cmd_dks_open", True), "dks_move": ("_cmd_dks_move", True)}

    def _dks_fav(self, bid):
        return zlib.crc32(f"dks:{bid}".encode()) % 3

    def dks_view(self, p):
        g = getattr(p, "dks", None)
        if not g:
            return None
        return [g["bot"], g["bname"], round(g["me"]), round(g["it"]), TELLS[g["tell"]], g["n"], g["tell"]]

    def dks_can(self, p):
        if getattr(p, "dks", None) or self.dark > 0.5:
            return None
        days = getattr(p, "dks_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d0 = days.get(str(o.id))
            if d0 and d0[0] == self.day_no and d0[1] >= B["dks.daily"]:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _dks_plan(self, g):
        r = self.rng.random()
        mv = g["fav"] if r < 0.45 else int(self.rng.random() * 3) % 3
        g["mv"] = mv
        g["tell"] = mv if self.rng.random() < B["dks.tell"] else (mv + 1 + int(self.rng.random() * 2)) % 3

    def _cmd_dks_open(self, p, msg):
        if getattr(p, "dks", None):
            return p.say("벌써 닭싸움 중이다.")
        if self.dark > 0.5:
            return p.say("깜깜해서 넘어지기 딱 좋다. 내일 하자.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["dks.reach"]:
            return p.say("닭싸움 할 이웃이 곁에 없다.")
        days = dict(getattr(p, "dks_day", None) or {})
        d0 = days.get(str(o.id))
        n = d0[1] if d0 and d0[0] == self.day_no else 0
        if n >= B["dks.daily"]:
            return p.say(f"{o.name}: \"다리가 후들거려. 내일 하자.\"")
        if p.stamina < B["dks.stam"] * 2:
            return p.say("기운이 없어 한 발로 서 있기도 힘들다.")
        days[str(o.id)] = [self.day_no, n + 1]
        p.dks_day = days
        g = {"bot": o.id, "bname": o.name, "me": 100.0, "it": 100.0, "fav": self._dks_fav(o.id), "n": 0}
        self._dks_plan(g)
        p.dks = g
        p.dks_plays = getattr(p, "dks_plays", 0) + 1
        p.say(f"{o.name}이(가) 한쪽 발목을 잡고 깽깽이로 선다. \"덤벼라!\" …{o.name}이(가) {TELLS[g['tell']]}.", "info")
        return True

    def _cmd_dks_move(self, p, msg):
        g = getattr(p, "dks", None)
        if not g:
            return p.say("닭싸움을 하고 있지 않다.")
        try:
            m = int(msg.get("m"))
        except (TypeError, ValueError):
            return p.say("어떻게 할지 모르겠다.")
        if m not in (0, 1, 2):
            return p.say("어떻게 할지 모르겠다.")
        o = self.people.get(g["bot"])
        if not o or not o.alive or dist(o.x, o.y, p.x, p.y) > B["dks.reach"] * 2:
            p.dks = None
            return p.say("상대가 가 버렸다. 닭싸움은 흐지부지 끝났다.")
        p.stamina = max(0.0, p.stamina - B["dks.stam"])
        bm = g["mv"]
        g["n"] += 1
        if m == bm:
            g["me"] -= B["dks.bump"]
            g["it"] -= B["dks.bump"]
            line = f"둘 다 {MOVES[m]}! 무릎이 쿵 부딪혀 둘 다 휘청."
        elif BEATS[m] == bm:
            g["it"] -= B["dks.hit"]
            line = f"{g['bname']}의 {MOVES[bm]}를 {MOVES[m]}로 받아쳤다! {g['bname']}이(가) 크게 휘청인다."
        else:
            g["me"] -= B["dks.hit"]
            line = f"{MOVES[m]}… {g['bname']}의 {MOVES[bm]}에 당했다! 몸이 크게 휘청인다."
        if g["it"] <= 0 or g["me"] <= 0 or p.stamina <= 0:
            return self._dks_end(p, line, g["it"] <= 0 and g["me"] > 0 and p.stamina > 0)
        self._dks_plan(g)
        p.say(f"{line} …{g['bname']}이(가) {TELLS[g['tell']]}.", "info")
        return True

    def _dks_end(self, p, line, won):
        g = p.dks
        p.dks = None
        o = self.people.get(g["bot"])
        if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        if won:
            p.dks_wins = getattr(p, "dks_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["dks.joy"])
            p.say(f"{line} {g['bname']}의 든 발이 털썩 땅에 닿았다. 이겼다! {g['bname']}: \"으, 한 판 더!\"", "good")
            self.broadcast(f"{p.name}이(가) 닭싸움에서 {g['bname']}을(를) 넘어뜨렸다.", "info", p.x, p.y, 15)
        else:
            p.say(f"{line} 든 발이 땅에 닿고 말았다. 졌다. {g['bname']}: \"꼬끼오~!\" 하고 날갯짓을 한다.", "info")
        return True
