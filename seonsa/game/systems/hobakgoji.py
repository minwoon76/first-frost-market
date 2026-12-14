"""추분 호박고지 (칠백서른한째 장 "추분").

- 가을 B["hgj.chubun"]째 날은 추분: 밤낮 길이가 같아진다. 그날 아침 한 번 알림 — "볕 좋을 때 호박을 썰어 말리자."
- 호박고지 널기 (hgj_lay): 가을, 내 집 곁(B["hgj.r"]m)에서 돌날로 호박 1을 얇게 돌려 깎아 마당에 넌다
  (집 inv "고지수" += 1, 최대 B["hgj.max"]덩이, "고지마름" = 0).
- 볕에 마른다: 맑은 낮에만 초마다 "고지마름"이 차오른다. 비가 오면 눅눅해져 마른 정도가 B["hgj.rain"]배로 줄어든다.
  B["hgj.dry"]초 볕을 쬐면 꼬들꼬들 다 마른다.
- 거두기 (hgj_take): 다 마르면 호박 한 덩이에 **호박고지** B["hgj.per"]줌. 가볍고 겨우내 안 상한다.
  호박고지 나물 (레시피: 호박고지 3 + 토기 + 불) — 쌀 없이도 호박을 든든히 먹는 겨울 반찬.
- 기록: hgj_laid, hgj_taken(거둔 고지 줌), hgj_wet, hgj_heard.
"""
from ..config import B
from ..terrain import dist

N, DRY = "고지수", "고지마름"
PUMPKIN, BLADE, GOJI = "호박", "돌날", "호박고지"


class HobakgojiSystem:
    COMMANDS = {"hgj_lay": ("_cmd_hgj_lay", True), "hgj_take": ("_cmd_hgj_take", True)}

    def _hgj_home(self, p, r=None):
        from .village import struct_role
        r = B["hgj.r"] if r is None else r
        best = None
        for s in self.structs.values():
            if s.owner != p.id or struct_role(s.kind) != "shelter":
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _hgj_ready(self, s):
        return int(s.inv.get(N, 0) or 0) > 0 and float(s.inv.get(DRY, 0) or 0) >= B["hgj.dry"]

    def _step_hobakgoji(self, dt):
        if self.season == "가을" and self.season_day()[0] == int(B["hgj.chubun"]) and self.dark < 0.15:
            for p in self.people.values():
                if p.bot or not p.alive or not p.active or getattr(p, "_hgj_heard", None) == self.day_no:
                    continue
                p._hgj_heard = self.day_no
                p.hgj_heard = getattr(p, "hgj_heard", 0) + 1
                p.say("오늘은 추분, 밤낮 길이가 같아졌다. 이제부턴 밤이 길어진다. 볕이 아직 좋을 때 "
                      "호박을 얇게 돌려 깎아 마당에 널어 호박고지를 말리자. 겨우내 든든한 반찬이 된다.", "info")
        rain = self.weather in ("rain", "storm")
        sun = not rain and self.dark < 0.15
        if not (rain or sun):
            return
        for s in self.structs.values():
            n = int(s.inv.get(N, 0) or 0)
            if n <= 0 or self._hgj_ready(s):
                continue
            d = float(s.inv.get(DRY, 0) or 0)
            if sun:
                s.inv[DRY] = min(B["hgj.dry"], d + dt)   # 반올림하면 작은 틱이 쌓이지 않는다
                if s.inv[DRY] >= B["hgj.dry"]:
                    self.structs_changed = True
                    o = self.people.get(s.owner)
                    if o is not None and o.alive and not o.bot:
                        o.say("마당에 넌 호박고지가 꼬들꼬들 다 말랐다. 걷어 들이자.", "good")
            elif d > 0 and not s.inv.get("고지젖음"):
                s.inv[DRY] = round(d * B["hgj.rain"], 1)
                s.inv["고지젖음"] = 1
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o is not None and o.alive and not o.bot:
                    o.hgj_wet = getattr(o, "hgj_wet", 0) + 1
                    o.say("비가 온다! 널어 둔 호박고지가 눅눅해졌다. 날이 들면 다시 말려야 한다.", "warn")
        if sun:
            for s in self.structs.values():
                if s.inv.get("고지젖음"):
                    s.inv.pop("고지젖음", None)

    def _cmd_hgj_lay(self, p, msg):
        s = self._hgj_home(p)
        if s is None:
            return p.say("내 집 곁 마당에 널자.") or True
        if self.season != "가을":
            return p.say("호박고지는 볕 좋은 가을에 말린다.") or True
        if not p.inv.get(PUMPKIN):
            return p.say("호박이 없다.") or True
        if not p.inv.get(BLADE):
            return p.say("돌날이 있어야 호박을 얇게 깎는다.") or True
        n = int(s.inv.get(N, 0) or 0)
        if self._hgj_ready(s):
            return p.say("다 마른 호박고지부터 걷자.") or True
        if n >= int(B["hgj.max"]):
            return p.say("마당이 호박고지로 꽉 찼다. 다 마르면 걷고 또 널자.") or True
        p.take(PUMPKIN)
        s.inv[N] = n + 1
        s.inv[DRY] = 0
        self.structs_changed = True
        p.hgj_laid = getattr(p, "hgj_laid", 0) + 1
        p.say("호박을 돌날로 빙빙 돌려 얇고 길게 깎아 마당 멍석에 널었다. 볕을 쬐면 꼬들꼬들 마른다. 비 오면 눅눅해지니 하늘을 보자.", "info")
        return True

    def _cmd_hgj_take(self, p, msg):
        s = self._hgj_home(p)
        if s is None or int(s.inv.get(N, 0) or 0) <= 0:
            return p.say("걷을 호박고지가 없다.") or True
        if not self._hgj_ready(s):
            pct = int(100 * float(s.inv.get(DRY, 0) or 0) / max(1.0, B["hgj.dry"]))
            return p.say(f"아직 덜 말랐다 ({pct}%).") or True
        got = p.add(GOJI, int(s.inv[N]) * int(B["hgj.per"]))
        s.inv.pop(N, None)
        s.inv.pop(DRY, None)
        s.inv.pop("고지젖음", None)
        self.structs_changed = True
        p.hgj_taken = getattr(p, "hgj_taken", 0) + got
        p.say(f"꼬들꼬들 마른 호박고지를 걷었다 ({got}줌). 가볍고 달큰한 냄새가 난다. 겨우내 두고 나물로 볶아 먹자.", "good")
        return True

    def hgj_view(self, p):
        """[집 x, y, 널린 덩이, 마른 정도 0~1] — 가을이고 호박이 있거나 널어 둔 게 있으면."""
        if p.bot:
            return None
        s = self._hgj_home(p, B["hgj.r"] * 12)
        if s is None:
            return None
        n = int(s.inv.get(N, 0) or 0)
        if n <= 0 and not (self.season == "가을" and p.inv.get(PUMPKIN)):
            return None
        return [round(s.x, 1), round(s.y, 1), n, round(min(1.0, float(s.inv.get(DRY, 0) or 0) / max(1.0, B["hgj.dry"])), 2)]
