"""승경도 (팔백다섯째 장 "승경도").

- 벼슬 이름을 칸마다 적은 놀이판. 아는 주민 곁(B["sgk.reach"]m)에서 한 판 벌인다 (sgk_open{id}). 한 주민과 하루 B["sgk.daily"]판.
- 윤목(다섯 모 막대)을 굴려 (sgk_roll) 나온 끗만큼 벼슬이 오른다. 내가 굴리면 주민도 곧이어 굴린다.
  · 1끗 "도": 파직! B["sgk.fall"]칸 깎인다. 판서 넘게 높이 올랐다면 사약… 귀양 가서 처음(유학)으로.
  · 2끗 +1, 3끗 +2, 4끗 +2, 5끗 "모" +3.
  · 먼저 영의정에 오르면 이긴다. B["sgk.max"]번 넘게 굴려도 안 끝나면 비긴다 (둘 다 그대로 물러남).
- 이기면 조가비 B["sgk.prize"]·기쁨, 주민과 가까워진다. 처음 이기면 연대기, 별명 "영의정 대감".
  "회사에선 만년 대리였는데…" — 지하철 타던 직장인에겐 각별하다.
- 기록: sgk(지금 판), sgk_day{주민 id: [날, 판]}, sgk_plays, sgk_wins, sgk_falls(사약 받은 번).
"""
from ..config import B
from ..terrain import dist

RANKS = ("유학", "진사", "참봉", "주부", "좌랑", "정랑", "참의", "참판", "판서", "우의정", "좌의정", "영의정")
MOVE = {1: None, 2: 1, 3: 2, 4: 2, 5: 3}
STICK = {1: "도", 2: "개", 3: "걸", 4: "윷", 5: "모"}


class SeunggyeongdoSystem:
    COMMANDS = {"sgk_open": ("_cmd_sgk_open", True), "sgk_roll": ("_cmd_sgk_roll", True)}

    def sgk_can(self, p):
        if getattr(p, "sgk", None):
            return None
        days = getattr(p, "sgk_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d0 = days.get(str(o.id))
            if d0 and d0[0] == self.day_no and d0[1] >= B["sgk.daily"]:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_sgk_open(self, p, msg):
        if getattr(p, "sgk", None):
            return p.say("벌써 승경도 판 앞에 앉아 있다.") or True
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > B["sgk.reach"]:
            return p.say("승경도 놀 이웃이 곁에 없다.") or True
        days = dict(getattr(p, "sgk_day", None) or {})
        d0 = days.get(str(o.id))
        n = d0[1] if d0 and d0[0] == self.day_no else 0
        if n >= B["sgk.daily"]:
            return p.say(f"{o.name}: \"오늘은 벼슬살이 그만. 귀양살이 하러 가야겠어.\"") or True
        days[str(o.id)] = [self.day_no, n + 1]
        p.sgk_day = days
        p.sgk = {"bot": o.id, "bname": o.name, "me": 0, "him": 0, "n": 0, "last": ""}
        p.sgk_plays = getattr(p, "sgk_plays", 0) + 1
        p.say(f"{o.name}와(과) 한지에 벼슬 칸을 그려 승경도 판을 폈다. 둘 다 유학(儒學)에서 시작. 먼저 영의정에 오르면 이긴다.", "info")
        return True

    def _sgk_step(self, pos, r):
        """(새 자리, 말)."""
        mv = MOVE[r]
        if mv is None:
            if pos >= RANKS.index("판서"):
                return 0, "사약"
            return max(0, pos - int(B["sgk.fall"])), "파직"
        return min(len(RANKS) - 1, pos + mv), ""

    def _cmd_sgk_roll(self, p, msg):
        g = getattr(p, "sgk", None)
        if not g:
            return p.say("승경도 판이 없다.") or True
        o = self.people.get(g["bot"])
        if not o or not o.alive or dist(o.x, o.y, p.x, p.y) > B["sgk.reach"] + 3:
            p.sgk = None
            return p.say("상대가 자리를 떴다. 판을 접었다.") or True
        top = len(RANKS) - 1
        r = self.rng.randint(1, 5)
        g["me"], how = self._sgk_step(g["me"], r)
        g["n"] += 1
        if how == "사약":
            p.sgk_falls = getattr(p, "sgk_falls", 0) + 1
            mine = f"윤목 {STICK[r]}! 사약을 받았다… 귀양 가서 유학부터 다시."
        elif how == "파직":
            mine = f"윤목 {STICK[r]}. 파직이다! {RANKS[g['me']]}(으)로 떨어졌다."
        else:
            mine = f"윤목 {STICK[r]}! {RANKS[g['me']]}(으)로 올랐다."
        if g["me"] >= top:
            return self._sgk_end(p, 1, mine)
        r2 = self.rng.randint(1, 5)
        g["him"], how2 = self._sgk_step(g["him"], r2)
        his = f"{g['bname']}: 윤목 {STICK[r2]}, " + ("사약! 유학으로." if how2 == "사약" else f"{'파직, ' if how2 else ''}{RANKS[g['him']]}.")
        g["last"] = f"{mine} {his}"
        if g["him"] >= top:
            return self._sgk_end(p, 2, g["last"])
        if g["n"] >= B["sgk.max"]:
            return self._sgk_end(p, 0, g["last"])
        p.say(g["last"], "info")
        return True

    def _sgk_end(self, p, who, line):
        g = p.sgk
        p.sgk = None
        o = self.people.get(g["bot"])
        if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        if who == 1:
            p.sgk_wins = getattr(p, "sgk_wins", 0) + 1
            n = int(B["sgk.prize"])
            if n > 0:
                p.add("조가비", n)
            p.joy = max(getattr(p, "joy", 0.0), B["sgk.joy"])
            p.say(f"{line} 영의정에 올랐다! (조가비 {n}) 회사에선 만년 대리였는데… 여기선 영의정 대감이다. {g['bname']}: \"대감, 한 판 더 하시지요!\"", "good")
            if p.sgk_wins == 1:
                self.chr_add(f"{p.name}이(가) 승경도 놀이에서 영의정에 올랐다")
        elif who == 2:
            p.say(f"{line} {g['bname']}이(가) 먼저 영의정에 올랐다. 졌다. \"대감 나리, 소인을 거두어 주십시오!\" 하고 깔깔 웃었다.", "info")
        else:
            p.say(f"{line} 굴리고 또 굴려도 벼슬살이가 끝이 없다. 무승부. 둘 다 낙향하기로 했다.", "good")
        return True

    def sgk_view(self, p):
        g = getattr(p, "sgk", None)
        if not g:
            return None
        return [g["bname"], RANKS[g["me"]], RANKS[g["him"]], g["me"], g["him"], len(RANKS) - 1]
