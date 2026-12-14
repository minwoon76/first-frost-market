"""감나무 (육백스물다섯째 장 "감나무").

- 숲 활엽수 가운데 몇 그루는 감나무다 (is_gamtree, js_hash(id, 101), 복숭아·대추·소나무 등 특별한 나무와 물가 버드나무는 빼고).
  가을이면 가지마다 주황 감이 주렁주렁 (그림).
- 감 따기(gmt_pick{id}): 가을, 나무 곁 B["gmt.reach"]m, 나무마다 해마다 한 번 (w.gmt_picked, 저장 안 함).
  · 맨손이면 낮은 가지 B["gmt.low"]개, 장대가 있으면 B["gmt.n"]개.
  · 꼭대기 하나는 언제나 까치밥으로 남긴다 (까치가 와서 쪼아 먹는다 — 그림).
  · 가을 B["gmt.soft"]일째부터는 남은 감이 말랑한 홍시가 된다: 장대로 따면 떨어져 B["gmt.splat"] 확률로 하나씩 터진다.
    망태기(감망태)를 장대 끝에 달면 안 터진다.
- 감은 덕장에 걸어 곶감으로 (rack.py). 홍시(food)는 달고 말랑하다: 먹으면 기쁘고 배도 든든.
- 기록: gmt_picks, gmt_hongsi, gmt_splats.
"""
import zlib

from ..config import B
from ..terrain import dist, river_x, river_w
from .solbang import js_hash, is_pine
from .chik import is_chik
from .daenamu import is_daesup
from .darae import is_darae
from .otchil import is_ot
from .daechu import is_daechu
from .boksunga import is_peach

GAM = "감"
SOFT = "홍시"
POLE = "장대"
BAG = "망태기"


def is_gamtree(r):
    return (r.kind == "tree" and int(js_hash(r.id, 101) * 13) == 7 and not is_pine(r) and not is_chik(r)
            and not is_daesup(r) and not is_darae(r) and not is_ot(r) and not is_daechu(r) and not is_peach(r)
            and abs(r.x - river_x(r.y)) - river_w(r.y) / 2 > B["bd.river"])   # 물가는 클라가 버드나무로 그린다 (isWillow)


class GamnamuSystem:
    COMMANDS = {"gmt_pick": ("_cmd_gmt_pick", True)}

    def _gmt_year(self):
        return ((self.day_no - 1) // 6 + 1) // 4

    def gmt_soft(self):
        return self.season == "가을" and self.season_day()[0] >= B["gmt.soft"]

    def gmt_picked(self, rid):
        return (rid, self._gmt_year()) in getattr(self, "gmt_picked_set", set())

    def _cmd_gmt_pick(self, p, msg):
        r = self.res.get(msg.get("id"))
        if not r or not is_gamtree(r):
            return p.say("감나무가 아니다. 가을에 주황 감이 달린 나무를 찾자.") or True
        if dist(p.x, p.y, r.x, r.y) > B["gmt.reach"]:
            return p.say("감나무 곁으로 가자.") or True
        if self.season != "가을":
            return p.say("감은 가을에 익는다.") or True
        if self.gmt_picked(r.id):
            return p.say("이 나무 감은 땄다. 꼭대기 하나는 까치밥이다.") or True
        pole = p.has(POLE)
        n = int(B["gmt.n"] if pole else B["gmt.low"]) + self.gkt_bonus(p, r.id)   # 감꽃 줍던 나무 (706장)
        soft = self.gmt_soft()
        if not hasattr(self, "gmt_picked_set"):
            self.gmt_picked_set = set()
        self.gmt_picked_set.add((r.id, self._gmt_year()))
        p.gmt_picks = getattr(p, "gmt_picks", 0) + 1
        if not soft:
            got = p.add(GAM, n)
            p.say((f"장대 끝을 가지에 걸어 비틀어 땄다. 단단한 감 {got}개. 덕장에 걸면 곶감이 된다." if pole
                   else f"낮은 가지 감 {got}개만 겨우 땄다. 장대가 있으면 높은 데 것도 딸 텐데.") + " 꼭대기 하나는 까치밥으로 남겼다.", "good")
        else:
            bag = p.has(BAG)
            ok = 0
            for k in range(n):
                if not bag and zlib.crc32(f"gmt:{r.id}:{self.day_no}:{k}".encode()) % 1000 / 1000.0 < B["gmt.splat"]:
                    p.gmt_splats = getattr(p, "gmt_splats", 0) + 1
                    continue
                ok += 1
            got = p.add(SOFT, ok) if ok else 0
            p.gmt_hongsi = getattr(p, "gmt_hongsi", 0) + got
            lost = n - ok
            if bag:
                p.say(f"장대 끝 망태기에 말랑한 홍시가 쏙쏙 들어온다. 하나도 안 터졌다! 홍시 {got}개.", "good")
            elif got:
                p.say(f"홍시 {got}개를 받았다." + (f" {lost}개는 떨어져 철퍼덕 터졌다... 망태기를 장대 끝에 달 걸." if lost else ""), "good")
            else:
                p.say("홍시가 죄다 떨어져 철퍼덕 터졌다! 망태기를 장대 끝에 달면 받아 낼 텐데.", "warn")
            p.say("꼭대기 홍시 하나는 까치밥으로 남겼다.")
        if p.gmt_picks == 1:
            self.chr_add(f"{p.name}이(가) 감을 따며 까치밥을 남겼다")
        return True

    def gmt_view(self, p):
        """[[id, x, y, 딴 것]] — 가을, B["gmt.show"]m 안 감나무. 홍시 철이면 view gmtSoft."""
        if p.bot or self.season != "가을":
            return None
        out = []
        for _, r in self.res_near(p.x, p.y, B["gmt.show"], "tree", need_amt=False):
            if is_gamtree(r):
                out.append([r.id, round(r.x, 1), round(r.y, 1), 1 if self.gmt_picked(r.id) else 0])
        return out or None
