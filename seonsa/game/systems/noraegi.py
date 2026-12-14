"""노래기 (칠백스물여섯째 장 "노래기").

- 여름, 비 온 뒤 축축한 날이면 집마다 B["nrg.chance"] 확률로 노래기가 기어든다 (집 inv "노래기" = 1~3).
  비가 또 오면 한 단계씩 는다 (하루 한 번, 최대 3). 노래기 든 집은 노린내가 진동해
  그 집에서 자면 잠이 얕다 (sleep → nrg_rest: 1 − B["nrg.k"] × 단계).
- 쫓기 (nrg_ash): 내 집 곁(B["nrg.r"]m)에서 재 B["nrg.ash"]줌을 문지방·벽 밑에 뿌리면 노래기가 싹 물러간다.
- 막기 (nrg_charm): 봄 1~B["nrg.days"]일째 (음력 이월 초하루 무렵), 붓을 들고 한지 1·먹 1로
  "향랑각시 속거천리(香娘閣氏 速去千里)"를 써서 기둥에 거꾸로 붙인다 → 집 inv "향랑각시" = 그날.
  그 뒤 B["nrg.span"]일 동안 노래기가 들지 않는다. 노래기가 든 뒤에 붙여도 썩 물러간다.
- 기록: nrg_cleared(재로 쫓은 수), nrg_charms(부적 붙인 수), nrg_stunk(노린내에 잠 설친 밤).
"""
import zlib

from ..config import B
from ..terrain import CYCLE, dist

KEY, CHARM, ASH, PAPER, INK = "노래기", "향랑각시", "재", "한지", "먹"
BRUSHES = ("붓", "황모붓")


class NoraegiSystem:
    COMMANDS = {"nrg_ash": ("_cmd_nrg_ash", True), "nrg_charm": ("_cmd_nrg_charm", True)}

    def nrg_window(self):
        return self.season == "봄" and self.season_day()[0] <= int(B["nrg.days"])

    def _nrg_houses(self):
        from .village import struct_role
        return [s for s in self.structs.values() if s.owner is not None and struct_role(s.kind) == "shelter"]

    def _nrg_guarded(self, s):
        d = s.inv.get(CHARM)
        return d is not None and 0 <= self.day_no - int(d) < int(B["nrg.span"])

    def _step_noraegi(self, dt):
        if self.season != "여름":
            return
        wet = self.weather in ("rain", "storm") or self.t - getattr(self, "last_rain", -1e9) < CYCLE
        if not wet or getattr(self, "_nrg_day", None) == self.day_no:
            return
        self._nrg_day = self.day_no
        for s in self._nrg_houses():
            if self._nrg_guarded(s):
                continue
            lv = int(s.inv.get(KEY, 0) or 0)
            if lv >= 3:
                continue
            if lv > 0 or zlib.crc32(f"nrg:{s.id}:{self.day_no}".encode()) % 1000 / 1000.0 < B["nrg.chance"]:
                s.inv[KEY] = lv + 1
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o is not None and o.alive and not o.bot and lv == 0:
                    o.say("비 온 뒤 축축하더니 집 벽 밑으로 노래기가 줄줄이 기어든다. 으, 노린내! 재를 뿌려 쫓자.", "warn")

    def nrg_rest(self, p, sh):
        """sleep: 노래기 든 집."""
        if p.bot or not sh:
            return 1.0
        lv = int(sh.inv.get(KEY, 0) or 0)
        if lv <= 0:
            return 1.0
        if getattr(p, "nrg_night", None) != self.day_no:
            p.nrg_night = self.day_no
            p.nrg_stunk = getattr(p, "nrg_stunk", 0) + 1
            p.say("노래기 노린내가 코를 찔러 잠이 안 온다. 베갯머리까지 기어 다닌다... 재를 뿌려 쫓아야겠다.", "warn")
        return max(0.3, 1.0 - B["nrg.k"] * lv)

    def _nrg_home(self, p, r=None):
        r = B["nrg.r"] if r is None else r
        best = None
        for s in self._nrg_houses():
            if s.owner != p.id:
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_nrg_ash(self, p, msg):
        s = self._nrg_home(p)
        if s is None:
            return p.say("내 집 곁에서 하자.") or True
        if not s.inv.get(KEY):
            return p.say("노래기는 없다.") or True
        need = int(B["nrg.ash"])
        if p.inv.get(ASH, 0) < need:
            return p.say(f"재가 {need}줌 있어야 한다. 모닥불 자리에서 긁어 오자.") or True
        p.take(ASH, need)
        s.inv.pop(KEY, None)
        self.structs_changed = True
        p.nrg_cleared = getattr(p, "nrg_cleared", 0) + 1
        p.say("문지방과 벽 밑에 재를 훌훌 뿌렸다. 노래기가 몸을 동그랗게 말더니 슬금슬금 물러간다. 이제 좀 살겠다.", "good")
        return True

    def _cmd_nrg_charm(self, p, msg):
        s = self._nrg_home(p)
        if s is None:
            return p.say("내 집 곁에서 하자.") or True
        if not self.nrg_window():
            return p.say("향랑각시 부적은 이월 초하루 무렵(봄 첫머리)에 붙여야 효험이 있다.") or True
        if self._nrg_guarded(s):
            return p.say("올해 부적은 벌써 붙였다.") or True
        if not any(p.inv.get(b) for b in BRUSHES):
            return p.say("붓이 있어야 글씨를 쓴다.") or True
        if not p.inv.get(PAPER) or not p.inv.get(INK):
            return p.say("한지 1장과 먹 1이 있어야 한다.") or True
        p.take(PAPER)
        p.take(INK)
        had = s.inv.pop(KEY, None)
        s.inv[CHARM] = self.day_no
        self.structs_changed = True
        p.nrg_charms = getattr(p, "nrg_charms", 0) + 1
        p.say("먹을 갈아 한지에 \"香娘閣氏 速去千里\" — 향랑각시는 천 리 밖으로 썩 물러가라 — 를 써서 기둥에 거꾸로 붙였다."
              + (" 기어 다니던 노래기가 어디론가 사라졌다!" if had else f" 올여름 {int(B['nrg.span'])}날은 노래기가 얼씬 못 하겠다."), "good")
        return True

    def nrg_view(self, p):
        """[집 x, y, 노래기 단계, 부적 붙였나, 이월 초하루 무렵인가] — 노래기가 들었거나 부적 붙일 때만."""
        if p.bot:
            return None
        s = self._nrg_home(p, B["nrg.r"] * 12)
        if s is None:
            return None
        lv = int(s.inv.get(KEY, 0) or 0)
        win = self.nrg_window()
        if lv <= 0 and not win:
            return None
        return [round(s.x, 1), round(s.y, 1), lv, 1 if self._nrg_guarded(s) else 0, 1 if win else 0]
