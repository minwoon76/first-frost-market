"""노린재 (칠백열넷째 장 "노린재").

- 늦여름(여름 B["nrj.from"]일째~)·가을, 꼬투리 찬 콩밭(밭 짐 "콩", 자람 ≥ B["nrj.grown"])에 날마다 B["nrj.chance"] 확률로
  노린재가 꾄다 (밭 짐 "노린재" = 1~3). 꼬투리 즙을 빨아 거둘 때 콩이 단계마다 B["nrj.k"]씩 준다 (farming → nrj_yield).
- 털기 (nrj_shake{id}, 밭 곁 B["nrj.r"]m):
  · 아침 이슬 마를 때까지(낮 B["nrj.morning"] 안)는 굼떠서, 바가지·토기를 받치고 콩대를 툭툭 치면 물에 우수수 떨어진다 — 싹.
  · 그 밖엔 손으로 잡아야 한다: 한 단계만 줄고, 손에서 고약한 노린내가 B["nrj.stink"]초 가시지 않는다 (곁 주민이 코를 싸쥔다).
- 기록: nrj_shakes, nrj_bowl, nrj_stinks, nrj_lost.
"""
import zlib

from ..config import B
from ..terrain import DAY_LEN, dist

KEY = "노린재"
BOWLS = ("바가지", "토기")


class NoringjaeSystem:
    COMMANDS = {"nrj_shake": ("_cmd_nrj_shake", True)}

    def nrj_season(self):
        return (self.season == "여름" and self.season_day()[0] >= int(B["nrj.from"])) or self.season == "가을"

    def _nrj_fields(self):
        return [s for s in self.structs.values() if s.kind == "밭" and s.inv.get("콩")]

    def _step_noringjae(self, dt):
        if getattr(self, "_nrj_day", None) == self.day_no:
            pass
        else:
            self._nrj_day = self.day_no
            if self.nrj_season():
                for s in self._nrj_fields():
                    lv = int(s.inv.get(KEY, 0) or 0)
                    if lv >= 3 or s.inv.get("자람", 0) < B["nrj.grown"]:
                        continue
                    if zlib.crc32(f"nrj:{s.id}:{self.day_no}".encode()) % 1000 / 1000.0 < B["nrj.chance"]:
                        s.inv[KEY] = lv + 1
                        self.structs_changed = True
        for p in self.people.values():
            if p.bot or self.t >= getattr(p, "nrj_stink_until", 0.0) or getattr(p, "_nrj_nose", 0.0) > self.t:
                continue
            for o in self.people.values():
                if o.bot and o.alive and dist(o.x, o.y, p.x, p.y) <= 3.0:
                    p._nrj_nose = self.t + 60.0
                    p.say(f"{self.label_for(p, o)}이(가) 코를 싸쥔다. \"어휴, 이게 무슨 냄새야! 노린내!\"", "info")
                    break

    def nrj_yield(self, p, s, crop, n):
        """farming 거두기: 노린재가 빤 콩."""
        lv = int(s.inv.pop(KEY, 0) or 0)
        if crop != "콩" or lv <= 0:
            return n, ""
        m = max(1, round(n * (1.0 - B["nrj.k"] * lv)))
        p.nrj_lost = getattr(p, "nrj_lost", 0) + (n - m)
        return m, f" 노린재가 꼬투리를 빨아 쭉정이가 {n - m}알 섞였다."

    def _cmd_nrj_shake(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if s is None or s.kind != "밭" or dist(s.x, s.y, p.x, p.y) > B["nrj.r"]:
            return p.say("콩밭 곁으로 가자.") or True
        lv = int(s.inv.get(KEY, 0) or 0)
        if lv <= 0:
            return p.say("노린재는 안 보인다.") or True
        p.nrj_shakes = getattr(p, "nrj_shakes", 0) + 1
        morning = not self.is_night and self.tod < DAY_LEN * B["nrj.morning"]
        bowl = any(p.inv.get(b) for b in BOWLS)
        if morning and bowl:
            s.inv.pop(KEY, None)
            self.structs_changed = True
            p.nrj_bowl = getattr(p, "nrj_bowl", 0) + 1
            p.say("이슬 젖은 아침이라 노린재가 굼뜨다. 바가지를 받치고 콩대를 툭툭 치니 우수수 물에 떨어진다. 콩밭이 말끔해졌다!", "good")
            return True
        if lv <= 1:
            s.inv.pop(KEY, None)
        else:
            s.inv[KEY] = lv - 1
        self.structs_changed = True
        p.nrj_stinks = getattr(p, "nrj_stinks", 0) + 1
        p.nrj_stink_until = self.t + B["nrj.stink"]
        hint = "바가지를 받쳐 털면 될 텐데." if morning else "아침 이슬 마르기 전엔 굼떠서 바가지에 털면 그만이라던데."
        p.say(f"노린재를 손으로 잡아 몇 마리 떼어 냈다. 으윽, 손에서 고약한 노린내가 진동한다! {hint}", "warn")
        return True

    def nrj_view(self, p):
        """[[밭 id, x, y, 노린재 단계]] 내 둘레 B["nrj.show"]m 안 콩밭 (노린재 있는 것), 아침인가, 바가지 있나, 노린내 나나."""
        if p.bot:
            return None
        fs = [[s.id, round(s.x, 1), round(s.y, 1), int(s.inv.get(KEY, 0) or 0)] for s in self._nrj_fields()
              if s.inv.get(KEY) and dist(s.x, s.y, p.x, p.y) <= B["nrj.show"]]
        stink = 1 if self.t < getattr(p, "nrj_stink_until", 0.0) else 0
        if not fs and not stink:
            return None
        return [fs, 1 if not self.is_night and self.tod < DAY_LEN * B["nrj.morning"] else 0, 1 if any(p.inv.get(b) for b in BOWLS) else 0, stink]
