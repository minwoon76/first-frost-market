"""빈대 (칠백열셋째 장 "빈대").

"빈대 잡으려다 초가삼간 태운다."
- 여름·가을, 사람이 사는 집(임자 있는 움막·흙집 따위)에 날마다 B["bdd.chance"] 확률로 빈대가 든다 (집 짐 inv "빈대" = 1~3).
  들끓으면 B["bdd.grow"]일마다 한 단계씩 는다 (최대 3). 빈대막이(inv "빈대막이" = 날)한 지 B["bdd.guard"]일 안이면 안 든다.
- 빈대 든 집에서 자면 밤새 뜯겨 잠이 얕다 (sleep → bdd_rest: 1 − B["bdd.k"] × 단계).
- 잡는 법 (내 집 곁 B["bdd.r"]m):
  · 쑥 연기 (bdd_smoke): 쑥 다발 하나를 태워 방을 그을린다 — 빈대가 싹 죽고 빈대막이.
  · 볕에 이불 널기 (bdd_sun): 맑은 낮에 하루 한 번, 한 단계 준다.
  · 횃불로 지지기 (bdd_burn): 불 붙은 횃불이면 단번에 — 그런데 B["bdd.fire"] 확률로 초가지붕에 불이 옮아 지붕이 B["bdd.roof"] 상한다.
- 기록: bdd_cleared, bdd_smokes, bdd_burns, bdd_roofs, bdd_bitten.
"""
import zlib

from ..config import B
from ..terrain import dist

KEY, GUARD, ROOF, BUNDLE = "빈대", "빈대막이", "지붕", "쑥 다발"


class BindaeSystem:
    COMMANDS = {"bdd_smoke": ("_cmd_bdd_smoke", True), "bdd_sun": ("_cmd_bdd_sun", True), "bdd_burn": ("_cmd_bdd_burn", True)}

    def _bdd_houses(self):
        from .village import struct_role
        return [s for s in self.structs.values() if s.owner is not None and struct_role(s.kind) == "shelter"]

    def _step_bindae(self, dt):
        if getattr(self, "_bdd_day", None) == self.day_no:
            return
        self._bdd_day = self.day_no
        warm = self.season in ("여름", "가을")
        for s in self._bdd_houses():
            if self.gch_guard(s):   # 경칩 흙벽 (gyeongchip.py)
                continue
            lv = int(s.inv.get(KEY, 0) or 0)
            if lv > 0:
                since = int(s.inv.get("빈대날", self.day_no))
                if lv < 3 and self.day_no - since >= int(B["bdd.grow"]):
                    s.inv[KEY], s.inv["빈대날"] = lv + 1, self.day_no
                    self.structs_changed = True
                continue
            if not warm or self.day_no - int(s.inv.get(GUARD, -999)) < int(B["bdd.guard"]):
                continue
            if zlib.crc32(f"bdd:{s.id}:{self.day_no}".encode()) % 1000 / 1000.0 < B["bdd.chance"]:
                s.inv[KEY], s.inv["빈대날"] = 1, self.day_no
                self.structs_changed = True

    def bdd_rest(self, p, sh):
        """sleep: 빈대 든 방."""
        if p.bot or not sh:
            return 1.0
        lv = int(sh.inv.get(KEY, 0) or 0)
        if lv <= 0:
            return 1.0
        if getattr(p, "bdd_night", None) != self.day_no:
            p.bdd_night = self.day_no
            p.bdd_bitten = getattr(p, "bdd_bitten", 0) + 1
            p.say(("빈대가 들끓는다! 밤새 뜯겨 온몸이 벌겋다. " if lv >= 3 else "자는데 뭔가 물어 가렵다... 빈대다! ")
                  + "쑥 연기를 피우거나 볕 좋은 날 이불을 널자.", "warn")
        return max(0.2, 1.0 - B["bdd.k"] * lv)

    def _bdd_home(self, p):
        best = None
        for s in self._bdd_houses():
            if s.owner != p.id:
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["bdd.r"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _bdd_clear(self, p, s, guard):
        s.inv.pop(KEY, None)
        s.inv.pop("빈대날", None)
        if guard:
            s.inv[GUARD] = self.day_no
        self.structs_changed = True
        p.bdd_cleared = getattr(p, "bdd_cleared", 0) + 1

    def _cmd_bdd_smoke(self, p, msg):
        s = self._bdd_home(p)
        if s is None:
            return p.say("내 집 곁에서 하자.") or True
        if not p.inv.get(BUNDLE):
            return p.say("쑥 다발이 있어야 연기를 피운다. 약초와 마른풀로 묶자.") or True
        if not (p.torch > 0 or getattr(p, "lighter", 0) > 0 or p.inv.get("부싯돌")):
            return p.say("불씨가 없다.") or True
        p.take(BUNDLE)
        had = int(s.inv.get(KEY, 0) or 0)
        self._bdd_clear(p, s, True)
        p.bdd_smokes = getattr(p, "bdd_smokes", 0) + 1
        p.say(("쑥 다발에 불을 붙여 방 안을 매캐하게 그을렸다. 콜록콜록... 구석구석 숨었던 빈대가 후드득 떨어져 죽는다! "
               if had else "쑥 연기로 방을 미리 그을려 두었다. ")
              + f"{int(B['bdd.guard'])}날은 빈대가 못 든다.", "good")
        return True

    def _cmd_bdd_sun(self, p, msg):
        s = self._bdd_home(p)
        if s is None:
            return p.say("내 집 곁에서 하자.") or True
        lv = int(s.inv.get(KEY, 0) or 0)
        if lv <= 0:
            return p.say("빈대는 없다. 그래도 이불이 뽀송하니 좋다.") or True
        if self.is_night or self.weather != "clear":
            return p.say("볕 좋은 맑은 낮에 널어야 빈대가 마른다.") or True
        if getattr(p, "bdd_sun_day", None) == self.day_no:
            return p.say("오늘은 벌써 널었다. 내일 또 널자.") or True
        p.bdd_sun_day = self.day_no
        if lv <= 1:
            self._bdd_clear(p, s, False)
            p.say("이불과 거적을 볕에 널고 탁탁 털었다. 남은 빈대까지 다 말라 죽었다!", "good")
        else:
            s.inv[KEY] = lv - 1
            s.inv["빈대날"] = self.day_no
            self.structs_changed = True
            p.say("이불을 볕에 널어 탁탁 털었다. 빈대가 한결 줄었다. 하루 이틀 더 널면 되겠다.", "good")
        return True

    def _cmd_bdd_burn(self, p, msg):
        s = self._bdd_home(p)
        if s is None:
            return p.say("내 집 곁에서 하자.") or True
        if int(s.inv.get(KEY, 0) or 0) <= 0:
            return p.say("빈대도 없는데 불을 들이댈 까닭이 없다.") or True
        if p.torch <= 0:
            return p.say("불 붙은 횃불이 있어야 지진다.") or True
        self._bdd_clear(p, s, False)
        p.bdd_burns = getattr(p, "bdd_burns", 0) + 1
        if zlib.crc32(f"bddf:{s.id}:{self.day_no}:{p.bdd_burns}".encode()) % 1000 / 1000.0 < B["bdd.fire"]:
            s.inv[ROOF] = max(0.0, float(s.inv.get(ROOF, 100.0)) - B["bdd.roof"])
            p.bdd_roofs = getattr(p, "bdd_roofs", 0) + 1
            p.say("횃불로 벽 틈을 지지는데 불똥이 초가지붕에 옮아 붙었다! 허겁지겁 껐지만 지붕이 시커멓게 탔다... "
                  "빈대 잡으려다 초가삼간 태운다더니!", "warn")
            self.chr_add(f"{p.name}이(가) 빈대 잡으려다 초가지붕을 태웠다")
        else:
            p.say("횃불로 벽 틈과 자리 밑을 지지자 빈대가 타닥타닥 탄다. 휴, 지붕엔 안 옮았다.", "good")
        return True

    def bdd_view(self, p):
        """[집 x, y, 빈대 단계, 빈대막이인가, 맑은 낮인가, 오늘 널었나] — 내 집(B["bdd.show"]m 안) 가운데 가까운 것."""
        if p.bot:
            return None
        best = None
        for s in self._bdd_houses():
            if s.owner != p.id:
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["bdd.show"] and (best is None or d < best[0]):
                best = (d, s)
        if best is None:
            return None
        s = best[1]
        return [round(s.x, 1), round(s.y, 1), int(s.inv.get(KEY, 0) or 0), 1 if self.day_no - int(s.inv.get(GUARD, -999)) < int(B["bdd.guard"]) else 0,
                1 if not self.is_night and self.weather == "clear" else 0, 1 if getattr(p, "bdd_sun_day", None) == self.day_no else 0]
