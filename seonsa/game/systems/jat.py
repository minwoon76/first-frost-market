"""잣 (육백아홉째 장 "잣").

- 가을이면 잣나무(솔 모양 나무, solbang.is_pine) 우듬지에 잣송이가 달린다. 나무마다 해마다 0~3송이 (crc32 나무·해).
- 그런데 청설모가 먼저 딴다: 가을로 접어든 날부터 하루 B["jat.squirrel"]송이씩 사라진다 — 일찍 딸수록 많다.
- 잣송이 털기(jat_knock{id}, 잣나무 B["jat.r"]m 안, 낮, **장대**가 있어야 우듬지에 닿는다, 하루 B["jat.per_day"]번):
  잣송이 1. 처음 털면 청설모가 가지 끝에서 쪼르르 째려본다.
- 잣송이 까기(items._use "잣송이"): 잣 B["jat.seeds"]알. 잣은 고소한 먹을거리, 잣 4 + 가루 1 → **잣죽**(불, 배부르고 기운이 돈다).
- 올해 턴 송이(w.jat_taken {(나무 id, 해): 수})는 저장하지 않는다.
- 기록: jat_day, jat_n(오늘 턴 수), jat_cones(턴 송이), jat_opened.
"""
import zlib

from ..config import B
from ..terrain import dist
from .solbang import is_pine

CONE = "잣송이"
NUT = "잣"


class JatSystem:
    COMMANDS = {"jat_knock": ("_cmd_jat_knock", True)}

    def _jat_year(self):
        return ((self.day_no - 1) // max(1, int(B["time.season_days"])) + 1) // 4

    def _jat_fall_day(self):
        """가을 며칠째 (0부터). 가을이 아니면 None."""
        if self.season != "가을":
            return None
        return (self.day_no - 1) % max(1, int(B["time.season_days"]))

    def jat_left(self, r):
        k = self._jat_fall_day()
        if k is None or not is_pine(r) or r.amt <= 0:
            return 0
        yr = self._jat_year()
        base = zlib.crc32(f"jat:{r.id}:{yr}".encode()) % 4
        eaten = int(k * B["jat.squirrel"])
        return max(0, base - eaten - getattr(self, "jat_taken", {}).get((r.id, yr), 0))

    def _jat_tree(self, p, rid):
        r = self.res.get(rid) if rid is not None else None
        if r and dist(r.x, r.y, p.x, p.y) <= B["jat.r"] and is_pine(r):
            return r
        best, bd = None, B["jat.r"]
        for q in self.res.values():
            if q.kind == "tree" and abs(q.x - p.x) <= bd and abs(q.y - p.y) <= bd and is_pine(q):
                d = dist(q.x, q.y, p.x, p.y)
                if d <= bd:
                    best, bd = q, d
        return best

    def _cmd_jat_knock(self, p, msg):
        r = self._jat_tree(p, msg.get("id"))
        if not r:
            return p.say("잣나무(솔잎 달린 키 큰 나무) 밑으로 가자.") or True
        if self.season != "가을":
            return p.say("잣송이는 가을에 여문다.") or True
        if self.dark >= 0.5:
            return p.say("어두워서 우듬지가 안 보인다.") or True
        if not p.has("장대"):
            return p.say("우듬지가 너무 높다. 긴 장대가 있어야 잣송이를 털 수 있다.") or True
        if getattr(p, "jat_day", None) != self.day_no:
            p.jat_day, p.jat_n = self.day_no, 0
        if p.jat_n >= int(B["jat.per_day"]):
            return p.say("팔이 떨어질 것 같다. 장대 휘두르기는 내일 또 하자.") or True
        if self.jat_left(r) <= 0:
            return p.say("이 나무엔 잣송이가 안 보인다. 청설모가 벌써 다 따 갔나 보다. 다른 잣나무를 보자.", "warn") or True
        if not p.add(CONE):
            return p.say("가방이 꽉 찼다.", "warn") or True
        p.jat_n += 1
        yr = self._jat_year()
        if not hasattr(self, "jat_taken"):
            self.jat_taken = {}
        self.jat_taken[(r.id, yr)] = self.jat_taken.get((r.id, yr), 0) + 1
        p.jat_cones = getattr(p, "jat_cones", 0) + 1
        p.out.append({"k": "got", "m": "+" + CONE, "item": CONE})
        first = p.jat_cones == 1
        p.say("장대로 우듬지를 탁탁! 송진 묻은 잣송이가 툭 떨어졌다."
              + (" 가지 끝에서 귀 쫑긋한 청설모가 쪼르르 내려와 째려본다. 네 것이었구나, 미안." if first else "")
              + (" 송이를 까면 잣이 나온다." if first else ""), "good")
        if first:
            self.chr_add(f"{p.name}이(가) 청설모보다 먼저 잣송이를 털었다")
        return True

    def jat_open(self, p):
        """items._use "잣송이": 송이를 까서 잣을 꺼낸다."""
        if not p.has(CONE):
            return
        p.take(CONE, 1)
        n = p.add(NUT, int(B["jat.seeds"]))
        p.jat_opened = getattr(p, "jat_opened", 0) + 1
        p.out.append({"k": "got", "m": f"+{NUT} {n}", "item": NUT})
        p.say(f"끈적한 송진을 참고 비늘 사이를 벌리니 잣이 {n}알. 껍질을 톡 깨면 뽀얀 속살. 고소하다!", "good")

    def jat_view(self, p):
        """[[나무 id, x, y, 남은 송이]] — 가을, 곁(B["jat.show"]m) 잣나무 중 송이가 남은 것 (가까운 셋)."""
        if p.bot or self.season != "가을":
            return None
        out = []
        r0 = B["jat.show"]
        for r in self.res.values():
            if r.kind != "tree" or abs(r.x - p.x) > r0 or abs(r.y - p.y) > r0 or not is_pine(r):
                continue
            n = self.jat_left(r)
            if n > 0:
                out.append((dist(r.x, r.y, p.x, p.y), [r.id, round(r.x, 1), round(r.y, 1), n]))
        out.sort(key=lambda t: t[0])
        return [t[1] for t in out[:3]] or None
