"""꽃샘추위 (백예순다섯째 장 "꽃샘추위").

- 봄 첫 며칠(season_day ≤ B["ggot.days"]) 아침마다 B["ggot.chance"] 확률로 꽃샘추위가 온다 (ggot_until, 저장, B["ggot.secs"]초).
  첨성대에서 전날 밤 미리 읽을 수 있다 (omen_roll "ggot").
- 꽃샘추위 동안 바깥 추위가 B["ggot.cold"]배 (weather_cold).
- 갓 자란 싹(자람 < B["ggot.young"])은 서리에 얼어 분마다 B["ggot.frost"] 확률로 포기 하나가 죽는다.
  거적(우박 덮개, hail.py "덮개")이나 유리 온실을 씌운 밭은 멀쩡하다.
- 꽃샘추위가 지날 때 거적 덕에 싹을 지킨 밭 임자는 ggot_saved +1.
- 기록: ggot_seen, ggot_lost(얼어 죽은 포기), ggot_saved, ggot_covers(꽃샘추위 때 거적 덮은 번).
"""
from ..config import B

YOUNG_KEYS = ("씨앗", "콩", "볍씨", "배추씨", "목화씨")


class GgotsaemSystem:
    COMMANDS = {}

    def init_ggotsaem(self):
        self.ggot_until = getattr(self, "ggot_until", 0.0)
        self._ggot_day = None
        self._ggot_acc = 0.0
        self._ggot_on = self.t < self.ggot_until

    def ggot(self):
        return self.t < getattr(self, "ggot_until", 0.0)

    def ggot_cold(self, p):
        return B["ggot.cold"] if self.ggot() else 1.0

    def ggot_start(self, secs=None):
        self.ggot_until = self.t + (secs if secs is not None else B["ggot.secs"])
        self._ggot_on = True
        for p in self.people.values():
            if p.alive and p.present and not p.bot:
                p.ggot_seen = getattr(p, "ggot_seen", 0) + 1
                p.say("피던 꽃잎 위로 매서운 바람이 분다. 꽃샘추위다! 갓 난 싹은 얼어 죽는다. 밭에 거적을 덮고 옷을 껴입자.", "danger")

    def _ggot_young(self, s):
        from .farming import planted
        crop, n = planted(s)
        return crop and n > 0 and s.inv.get("자람", 0) < B["ggot.young"]

    def ggot_covered(self, p, s):
        """hail.py 거적 덮기에서 부른다."""
        if self.ggot() and self._ggot_young(s):
            p.ggot_covers = getattr(p, "ggot_covers", 0) + 1

    def _step_ggotsaem(self, dt):
        if self._ggot_day is None and self.t > 3600:   # 서버를 다시 켠 날(배포마다)은 굴리지 않는다 — 한낮에 새로 시작하거나 끝난 것이 다시 오지 않게 (angae 와 같음)
            self._ggot_day = self.day_no
        if self._ggot_day != self.day_no:
            self._ggot_day = self.day_no
            if self.season == "봄" and self.season_day()[0] <= B["ggot.days"] and not self.ggot() and self.omen_roll("ggot", B["ggot.chance"]):
                self.ggot_start()
        if self._ggot_on and not self.ggot():
            self._ggot_on = False
            saved = set()
            for s in self.fields():
                if s.inv.get("덮개") and self._ggot_young(s):
                    saved.add(s.owner)
            for p in self.people.values():
                if p.alive and p.present and not p.bot:
                    if p.id in saved:
                        p.ggot_saved = getattr(p, "ggot_saved", 0) + 1
                        p.say("꽃샘바람이 잦아들었다. 거적 덮은 밭의 싹은 멀쩡하다.", "good")
                    else:
                        p.say("꽃샘바람이 잦아들었다. 볕이 다시 포근하다.", "info")
            return
        if not self.ggot():
            return
        self._ggot_acc += dt
        if self._ggot_acc < 5.0:
            return
        step, self._ggot_acc = self._ggot_acc, 0.0
        from .farming import planted
        for s in list(self.fields()):
            if s.inv.get("덮개") or s.inv.get("온실") or not self._ggot_young(s):
                continue
            if self.rng.random() >= B["ggot.frost"] * step / 60.0:
                continue
            crop, n = planted(s)
            s.inv[crop] = n - 1
            self.structs_changed = True
            o = self.people.get(s.owner)
            if o:
                o.ggot_lost = getattr(o, "ggot_lost", 0) + 1
            if n - 1 <= 0:
                self._clear_field(s)
                if o and o.active:
                    o.out.append({"k": "warn", "m": "꽃샘추위에 밭의 여린 싹이 모두 얼어 죽었다..."})
            elif o and o.active:
                o.out.append({"k": "warn", "m": f"꽃샘추위에 밭의 여린 싹 하나가 얼어 시들었다 (남은 포기 {n - 1}). 거적을 덮자!"})
