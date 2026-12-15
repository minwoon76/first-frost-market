"""조왕신 (칠백일흔셋째 장 "조왕신").

- 부엌 부뚜막엔 불을 지키는 조왕신이 산다고들 했다. 새벽마다 맑은 물 한 그릇(정화수, 조왕중발)을 부뚜막에 올렸다.
- 정화수 올리기 (jwg_offer): 낮, 물 토기 1을 들고 내 집 곁(B["jwg.home"]m) 내 불(B["jwg.reach"]m)에서 → 물을 올린다 (토기는 돌려받는다).
  하루 한 번. 그날(다음 새벽까지) 그 불은 장작이 B["jwg.burn"]배로 천천히 탄다 (fire_burn_rate × jwg_burn).
  날마다 이어 올리면(jwg_streak) B["jwg.streak"]일째에 "조왕님이 돌보는 집" 기쁨 B["jwg.joy"]초.
- 기록: jwg_offers, jwg_streak, jwg_best.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role


class JowangSystem:
    COMMANDS = {"jwg_offer": ("_cmd_jwg_offer", True)}

    def _jwg_days(self):
        d = getattr(self, "_jwg_fire_day", None)
        if d is None:
            d = self._jwg_fire_day = {}
        return d

    def jwg_burn(self, f):
        return B["jwg.burn"] if self._jwg_days().get(f.id) == self.day_no else 1.0

    def _jwg_hearth(self, p):
        """내 집 곁 내 불 가운데 나와 가장 가까운 것 (집 B["jwg.home"]m 안)."""
        homes = [s for s in self.structs.values() if s.owner == p.id and struct_role(s.kind) == "shelter"]
        if not homes:
            return None
        best = None
        for f in self.fires.values():
            if f.builder != p.id or not any(dist(f.x, f.y, h.x, h.y) <= B["jwg.home"] for h in homes):
                continue
            d = dist(f.x, f.y, p.x, p.y)
            if best is None or d < best[0]:
                best = (d, f)
        return best[1] if best else None

    def jwg_can(self, p):
        f = self._jwg_hearth(p)
        return bool(f and not self.is_night and p.has("물 토기") and dist(f.x, f.y, p.x, p.y) <= B["jwg.reach"]
                    and getattr(p, "jwg_day", None) != self.day_no)

    def _cmd_jwg_offer(self, p, msg):
        f = self._jwg_hearth(p)
        if f is None:
            return p.say("내 집 곁 내 불(부뚜막)에 올리자.") or True
        if dist(f.x, f.y, p.x, p.y) > B["jwg.reach"]:
            return p.say("부뚜막 곁으로 가자.") or True
        if self.is_night:
            return p.say("정화수는 날이 밝아 올린다.") or True
        if getattr(p, "jwg_day", None) == self.day_no:
            return p.say("오늘은 벌써 정화수를 올렸다.") or True
        if not p.take("물 토기"):
            return p.say("맑은 물 한 그릇(물 토기)이 있어야 한다.") or True
        p.add("토기", 1)
        last = getattr(p, "jwg_day", None)
        p.jwg_streak = getattr(p, "jwg_streak", 0) + 1 if last == self.day_no - 1 else 1
        p.jwg_best = max(getattr(p, "jwg_best", 0), p.jwg_streak)
        p.jwg_day = self.day_no
        p.jwg_offers = getattr(p, "jwg_offers", 0) + 1
        self._jwg_days()[f.id] = self.day_no
        if p.jwg_streak == int(B["jwg.streak"]):
            p.joy = max(getattr(p, "joy", 0.0), B["jwg.joy"])
            p.say(f"{p.jwg_streak}일째 빠짐없이 정화수를 올렸다. 부뚜막 불이 한결 순하게 탄다. 조왕님이 돌보는 집이다.", "good")
        else:
            p.say("부뚜막 한쪽에 맑은 물 한 그릇을 올리고 두 손을 모았다. \"조왕님, 오늘도 불 잘 지켜 주세요.\" 오늘 하루 장작이 천천히 탄다.", "good")
        return True

    def jwg_view(self, p):
        """[불 x, 불 y, 올릴 수 있나, 오늘 올렸나, 이어 올린 날] 또는 None (내 집 곁 내 불이 없으면)."""
        if p.bot:
            return None
        f = self._jwg_hearth(p)
        if f is None:
            return None
        today = 1 if getattr(p, "jwg_day", None) == self.day_no else 0
        return [round(f.x, 1), round(f.y, 1), 1 if self.jwg_can(p) else 0, today, getattr(p, "jwg_streak", 0)]
