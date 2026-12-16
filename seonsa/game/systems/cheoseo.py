"""처서 (칠백스물다섯째 장 "처서").

- 가을 1~B["cso.days"]일째는 처서 무렵: "처서가 지나면 모기 입이 비뚤어진다". 그날 아침 한 번 알림.
- 포쇄(볕에 말리기): 처서 무렵 맑은 낮에 내 집 곁(B["cso.r"]m)에서 집 안 옷가지·이불·멍석을 마당에 내다 넌다
  (cso_lay, 집 inv "포쇄널" = 넌 때). B["cso.dry"]초 볕을 쬐면 바싹 마른다.
  · 다 마른 뒤 걷으면 (cso_take) 집 inv "포쇄날" = 그날. 그 뒤 B["cso.span"]일 (가을·겨울) 동안
    눅눅함이 가셔 그 집 안에선 추위가 B["cso.warm"]배 (weather_cold → cso_cold). 깃털 이불이 깔린 집이면 B["cso.ibul"]배 더.
  · 널어 둔 채 비가 오면 (처서비) 몽땅 젖는다: 다시 널어야 한다 (cso_wet).
  · 해가 져도 안 걷으면 밤이슬에 눅눅해져 헛일이 된다.
- 기록: cso_dries(포쇄 마친 수), cso_wet(비에 젖힌 수), cso_heard(처서 모기 소식 들은 해 수).
"""
from ..config import B
from ..terrain import dist

LAY, DONE = "포쇄널", "포쇄날"


class CheoseoSystem:
    COMMANDS = {"cso_lay": ("_cmd_cso_lay", True), "cso_take": ("_cmd_cso_take", True)}

    def _cso_year(self):
        return (self.day_no - 1) // 24

    def cso_window(self):
        return self.season == "가을" and self.season_day()[0] <= int(B["cso.days"])

    def _cso_rain(self):
        return self.weather in ("rain", "storm")

    def _cso_home(self, p, r=None):
        from .village import struct_role
        r = B["cso.r"] if r is None else r
        best = None
        for s in self.structs.values():
            if s.owner != p.id or struct_role(s.kind) != "shelter":
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cso_fresh(self, s):
        d = s.inv.get(DONE)
        return d is not None and 0 <= self.day_no - int(d) < int(B["cso.span"])

    def cso_cold(self, p):
        """weather_cold: 처서에 볕에 말린 집 안."""
        s = self.in_shelter(p.x, p.y)
        if s is None or not self._cso_fresh(s):
            return 1.0
        return B["cso.warm"] * (B["cso.ibul"] if s.inv.get("이불") else 1.0)

    def _step_cheoseo(self, dt):
        lit = self.dark < 0.15
        for s in self.structs.values():
            t0 = s.inv.get(LAY)
            if t0 is None:
                continue
            if self._cso_rain() or not lit:
                s.inv.pop(LAY, None)
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o is not None and o.alive:
                    if self._cso_rain():
                        o.cso_wet = getattr(o, "cso_wet", 0) + 1
                        o.say("처서비가 후드득! 마당에 널어 둔 옷가지와 이불이 몽땅 젖었다. 처서에 비가 오면 십 리에 천 석을 감한다더니... 날이 들면 다시 널자.", "warn")
                    else:
                        o.say("해가 졌는데 널어 둔 걸 안 걷었다. 밤이슬에 도로 눅눅해졌다.", "warn")
        if not self.cso_window() or not lit:
            return
        y = self._cso_year()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "_cso_heard", None) == y:
                continue
            p._cso_heard = y
            p.cso_heard = getattr(p, "cso_heard", 0) + 1
            p.say("아침저녁으로 바람이 선선하다. 처서다. 처서가 지나면 모기 입이 비뚤어진다지. 볕 좋은 날 집 안 옷가지와 이불을 마당에 내다 널어 여름 눅눅함을 말리자 (포쇄).", "info")

    def _cso_ready(self, s):
        t0 = s.inv.get(LAY)
        return t0 is not None and self.t - float(t0) >= B["cso.dry"]

    def _cmd_cso_lay(self, p, msg):
        s = self._cso_home(p)
        if s is None:
            return p.say("내 집 곁으로 가자.") or True
        if not self.cso_window():
            return p.say("포쇄는 처서 무렵 볕이 따가울 때 해야 한다.") or True
        if s.inv.get(LAY) is not None:
            return p.say("벌써 널어 두었다. 볕에 다 마르면 걷자.") or True
        if s.inv.get(DONE) is not None and self.day_no - int(s.inv[DONE]) < 12:
            return p.say("올해 포쇄는 벌써 했다. 집 안이 보송보송하다.") or True
        if self._cso_rain() or self.dark >= 0.15:
            return p.say("볕이 나야 말린다. 맑은 낮에 널자.") or True
        s.inv[LAY] = round(self.t, 1)
        self.structs_changed = True
        p.say("집 안 옷가지와 이불을 죄다 꺼내 마당 빨랫줄과 멍석에 널었다. 볕이 따갑다. 비 오기 전에, 해 지기 전에 걷어야 한다.", "info")
        return True

    def _cmd_cso_take(self, p, msg):
        s = self._cso_home(p)
        if s is None or s.inv.get(LAY) is None:
            return p.say("걷을 게 없다.") or True
        if not self._cso_ready(s):
            left = int(B["cso.dry"] - (self.t - float(s.inv[LAY])))
            return p.say(f"아직 눅눅하다. 볕을 조금 더 쬐자 (약 {max(1, left)}초).") or True
        s.inv.pop(LAY, None)
        s.inv[DONE] = self.day_no
        self.structs_changed = True
        p.cso_dries = getattr(p, "cso_dries", 0) + 1
        tail = " 깃털 이불도 부풀어 올라 폭신하다!" if s.inv.get("이불") else ""
        p.say("볕에 바싹 마른 옷가지와 이불을 걷어 들였다. 햇볕 냄새가 난다. 여름내 밴 눅눅함이 가셔 겨우내 집 안이 훨씬 덜 춥겠다." + tail, "good")
        return True

    def cso_view(self, p):
        """처서 무렵이거나 널어 둔 게 있으면 [집 x, y, 상태(0 안 넒·1 마르는 중·2 다 마름·3 올해 마침), 남은 초]."""
        if p.bot:
            return None
        s = self._cso_home(p, B["cso.r"] * 12)
        if s is None:
            return None
        if s.inv.get(LAY) is not None:
            left = max(0, int(B["cso.dry"] - (self.t - float(s.inv[LAY]))))
            return [round(s.x, 1), round(s.y, 1), 2 if left <= 0 else 1, left]
        if not self.cso_window():
            return None
        done = s.inv.get(DONE) is not None and self.day_no - int(s.inv[DONE]) < 12
        return [round(s.x, 1), round(s.y, 1), 3 if done else 0, 0]
