"""동백 (칠백예순셋째 장 "동백").

- 마을 둘레 풀밭 한 곳(dbk_spot)에 늘푸른 동백나무가 있다. 모든 꽃이 진 겨울에 새빨간 꽃이 핀다.
- 겨울 낮: 꽃이 시들기 전에 통째로 툭 떨어진다. 나무 아래(B["dbk.reach"]m)에서 떨어진 동백꽃 줍기 (dbk_pick) → 동백꽃 B["dbk.flowers"]송이. 한 사람 하루 한 번.
  겨울에 동백꽃을 이웃에게 건네면 (social._give) "한겨울 꽃 선물": 정 +B["dbk.bond"] (dbk_gifts).
- 가을 낮: 단단한 동백 열매 따기 (같은 dbk_pick) → 동백 열매 B["dbk.seeds"]개.
- 동백기름 (레시피: 동백 열매 4 + 토기, 불): 열매를 볶아 짓찧어 짠 맑은 기름.
  · 쓰면(items._use) 머리에 바른다: B["dbk.days"]일 동안 머리가 반지르르 — 댕기 없이도 주민이 곱다고 칭찬한다 (daenggi._step_daenggi → dbk_glossy).
  · 연등에 부으면 (yeondeung.deung_fill) 들기름보다 B["dbk.lamp"]배 오래 탄다.
- 기록: dbk_picks, dbk_oiled(머리에 바른 번), dbk_gifts.
"""
import math
import zlib

from ..config import B
from ..terrain import dist, river_x, river_w, in_wreck, CAMP, MEADOW, GRAVEL

FLOWER = "동백꽃"
SEED = "동백 열매"
OIL = "동백기름"


class DongbaekSystem:
    COMMANDS = {"dbk_pick": ("_cmd_dbk_pick", True)}

    def dbk_spot(self):
        c = getattr(self, "_dbk_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        avoid = [self.ipb_tree(), self.dmj_spot(), self.uey_spot(), self.ayk_spot(), self.gnr_spot()] + list(self.mru_trees())
        out = None
        for k in range(400):
            h = zlib.crc32(f"dbk:{k}".encode())
            a = math.radians(h % 360)
            r = B["dbk.near"] + (h >> 9) % 15
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if (all(self.cell(x + dx, y + dy) in (MEADOW, GRAVEL) for dx in (-2, 0, 2) for dy in (-2, 0, 2))
                    and not in_wreck(x, y) and not self.in_shelter(x, y)
                    and all(dist(x, y, q[0], q[1]) >= 12 for q in avoid)
                    and not any(dist(x, y, s.x, s.y) < 8 for s in self.structs.values())
                    and not any(dist(x, y, r.x, r.y) < 4 for r in self.res.values() if getattr(r, "kind", "") in ("tree", "bush"))
                    and (x - river_x(y)) * side > river_w(y) / 2 + 6):
                out = (round(x, 1), round(y, 1))
                break
        if out is None:
            out = (round(CAMP[0] - B["dbk.near"], 1), round(CAMP[1] - 12, 1))
        self._dbk_cache = out
        return out

    def _dbk_what(self):
        return {"겨울": FLOWER, "가을": SEED}.get(self.season)

    def dbk_can_pick(self, p):
        x, y = self.dbk_spot()
        return (self._dbk_what() is not None and not self.is_night and getattr(p, "dbk_day", None) != self.day_no
                and dist(x, y, p.x, p.y) <= B["dbk.reach"])

    def _cmd_dbk_pick(self, p, msg):
        x, y = self.dbk_spot()
        if dist(x, y, p.x, p.y) > B["dbk.reach"]:
            return p.say("동백나무 아래로 가자.") or True
        what = self._dbk_what()
        if what is None:
            return p.say("동백은 겨울에 꽃이 지고, 가을에 열매가 여문다. 지금은 반질반질한 잎뿐이다.") or True
        if self.is_night:
            return p.say("어두워서 안 보인다. 날 밝으면 줍자.") or True
        if getattr(p, "dbk_day", None) == self.day_no:
            return p.say("오늘 떨어진 건 다 주웠다. 내일 또 오자.") or True
        n = int(B["dbk.flowers"] if what == FLOWER else B["dbk.seeds"])
        extra = self.dbs_bonus() if what == SEED else 0   # 동박새가 지난겨울 꽃가루를 날랐다 (dongbaksae.py)
        n += extra
        got = max(0, p.add(what, n))
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.dbk_day = self.day_no
        p.dbk_picks = getattr(p, "dbk_picks", 0) + 1
        p.out.append({"k": "got", "m": f"+{what} {got}", "item": what})
        if what == FLOWER:
            p.say(f"눈 위에 새빨간 동백꽃이 통째로 뚝뚝 떨어져 있다. 시들지도 않은 채로 {got}송이 주웠다. 한겨울 꽃 선물로 그만이다.", "good")
        else:
            p.say(f"동백 열매 {got}개를 땄다. 껍질이 단단하다. 볶아 짓찧어 짜면 맑은 동백기름이 나온다." + (" 지난겨울 동박새들이 꽃가루를 부지런히 날라 준 덕에 열매가 주렁주렁하다." if extra else ""), "good")
        if p.dbk_picks == 1:
            self.chr_add(f"{p.name}이(가) 동백나무 아래서 {what}을(를) 주웠다")
        return True

    def dbk_use(self, p):
        """동백기름을 머리에 바른다."""
        if not p.take(OIL):
            return
        p.dbk_until = self.day_no + int(B["dbk.days"]) - 1
        p.dbk_oiled = getattr(p, "dbk_oiled", 0) + 1
        p.say(f"동백기름을 손바닥에 펴 머리에 발랐다. 머리칼이 반지르르 윤이 난다 ({int(B['dbk.days'])}일). 마을을 한 바퀴 돌면 다들 알아보겠다.", "good")

    def dbk_glossy(self, p):
        return getattr(p, "dbk_until", -1) >= self.day_no

    def dbk_lamp(self, p):
        """연등에 부을 동백기름이 있으면 하나 쓰고 B["dbk.lamp"]배 (없으면 0)."""
        if p.take(OIL):
            return B["dbk.lamp"]
        return 0

    def dbk_gift(self, p, o, item):
        if item != FLOWER or self.season != "겨울":
            return
        p.dbk_gifts = getattr(p, "dbk_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["dbk.bond"])

    def dbk_view(self, p):
        """[나무 x, y, 주울 수 있나 1/0, 0 잎/1 열매/2 꽃, 머리 반지르르 1/0] 또는 None (80m 밖)."""
        if p.bot:
            return None
        x, y = self.dbk_spot()
        if dist(x, y, p.x, p.y) > 80:
            return None
        what = self._dbk_what()
        return [x, y, 1 if self.dbk_can_pick(p) else 0, 2 if what == FLOWER else (1 if what == SEED else 0), 1 if self.dbk_glossy(p) else 0]
