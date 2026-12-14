"""탱자 (육백일흔한째 장 "탱자").

- 마을 가 풀밭 한 곳(tjj_spot, 앞 장 자리들과 25m 떨어진 곳)에 가시투성이 탱자나무 덤불이 있다.
  가을 2~6일째 노란 탱자가 달린다. 시고 써서 못 먹지만 향이 좋고, 씨를 심으면 가시 울타리가 된다.
- 따기 (tjj_pick): 덤불 B["tjj.r"]m 안, 하루 한 번 "탱자" B["tjj.n"]개. 가시가 길어 조심조심.
- 탱자 울타리 심기 (tjj_plant{id}): 내 밭 곁 B["tjj.reach"]m 에서 탱자 B["tjj.seed"]개로 밭 둘레에 씨를 묻는다
  (밭 inv "탱자울" = 심은 날). B["tjj.grow"]일이 지나면 가시 울타리로 자라 그 밭엔 토끼·고라니가 들어오지 못한다
  (farming._field_pests·gorani 에서 tjj_hedge). 썩지도 무너지지도 않는 살아 있는 울타리다.
- 기록: tjj_picks, tjj_plants.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist

FRUIT, KEY = "탱자", "탱자울"


class TangjaSystem:
    COMMANDS = {"tjj_pick": ("_cmd_tjj_pick", True), "tjj_plant": ("_cmd_tjj_plant", True)}

    def tjj_spot(self):
        c = getattr(self, "_tjj_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "ckk_spot", "sso_spot",
                  "mgw_spot", "omj_spot", "bcj_spot", "ppk_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"tjj:{k}".encode())
            a = math.radians(h % 360)
            r = B["tjj.near"] + (h >> 9) % max(1, int(B["tjj.far"] - B["tjj.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            if self.res_near(x, y, 5, "tree", need_amt=False):
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._tjj_cache = best or (round(CAMP[0] - B["tjj.near"], 1), round(CAMP[1] - 5, 1))
        return self._tjj_cache

    def tjj_ripe(self):
        return self.season == "가을" and (self.day_no - 1) % 6 >= 1

    def tjj_hedge(self, s):
        """밭 둘레 탱자 울타리가 다 자랐나."""
        d = s.inv.get(KEY) if s else None
        return d is not None and self.day_no - d >= B["tjj.grow"]

    def _tjj_field(self, p, sid=None):
        best = None
        for s in self.structs.values():
            if s.kind != "밭" or s.owner != p.id or KEY in s.inv:
                continue
            if sid is not None and s.id != sid:
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["tjj.reach"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_tjj_pick(self, p, msg):
        if not self.tjj_ripe():
            return p.say("탱자는 가을에 노랗게 익는다.") or True
        x, y = self.tjj_spot()
        if dist(x, y, p.x, p.y) > B["tjj.r"]:
            return p.say("탱자나무 덤불 곁으로 가자. 가시가 손가락만 하다.") or True
        if getattr(p, "tjj_pick_day", None) == self.day_no:
            return p.say("오늘은 땄다. 손등이 벌써 따끔따끔하다.") or True
        n = p.add(FRUIT, int(B["tjj.n"]))
        if n <= 0:
            return p.say("짐이 꽉 찼다.") or True
        p.tjj_pick_day = self.day_no
        p.tjj_picks = getattr(p, "tjj_picks", 0) + 1
        p.say(f"긴 가시 사이로 손을 조심조심 넣어 노란 탱자를 {n}개 땄다. 향은 귤 같은데 깨물면 시고 쓰다. "
              "씨를 밭 둘레에 심으면 가시 울타리가 된다던데.", "good")
        if p.tjj_picks == 1:
            self.chr_add(f"{p.name}이(가) 가시 덤불에서 탱자를 땄다")
        return True

    def _cmd_tjj_plant(self, p, msg):
        s = self._tjj_field(p, msg.get("id"))
        if not s:
            return p.say("탱자 울타리를 두를 내 밭 곁으로 가자.") or True
        if p.inv.get(FRUIT, 0) < int(B["tjj.seed"]):
            return p.say(f"탱자 {int(B['tjj.seed'])}개는 있어야 밭 둘레에 씨를 고루 묻는다.") or True
        p.take(FRUIT, int(B["tjj.seed"]))
        s.inv[KEY] = self.day_no
        p.tjj_plants = getattr(p, "tjj_plants", 0) + 1
        p.say(f"탱자를 쪼개 씨를 꺼내 밭 둘레에 빙 둘러 묻었다. {int(B['tjj.grow'])}일쯤 지나면 가시 울타리가 자라 "
              "토끼도 고라니도 못 들어온다. 썩지도 않는 산 울타리다.", "good")
        self.chr_add(f"{p.name}이(가) 밭 둘레에 탱자 울타리를 심었다")
        return True

    def tjj_view(self, p):
        """[덤불 x, y, 익었나, 곁인가, 오늘 땄나, [[밭 x, y, 자람 0~1, 열매]...], 심을 밭 id|null]."""
        if p.bot:
            return None
        x, y = self.tjj_spot()
        hedges = []
        for s in self.structs.values():
            d0 = s.inv.get(KEY) if s.kind == "밭" else None
            if d0 is None or abs(s.x - p.x) > B["tjj.show"] or abs(s.y - p.y) > B["tjj.show"]:
                continue
            g = min(1.0, max(0.0, (self.day_no - d0) / max(1.0, B["tjj.grow"])))
            hedges.append([s.x, s.y, round(g, 2), 1 if g >= 1 and self.tjj_ripe() else 0])
        f = self._tjj_field(p) if p.inv.get(FRUIT, 0) >= int(B["tjj.seed"]) else None
        near_bush = dist(x, y, p.x, p.y) <= B["tjj.show"]
        if not near_bush and not hedges and not f:
            return None
        return [x, y, 1 if self.tjj_ripe() else 0, 1 if dist(x, y, p.x, p.y) <= B["tjj.r"] else 0,
                1 if getattr(p, "tjj_pick_day", None) == self.day_no else 0, hedges, f.id if f else None]
