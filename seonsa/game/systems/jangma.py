"""장마 (백마흔아홉째 장 "장마").

- 여름 B["jangma.start"]째 날 새벽에 장마가 든다 (jangma_until, 저장, B["jangma.days"]일).
  장마 동안엔 비가 그치지 않는다 (weather: 갤 차례에 다시 비, B["jangma.storm"] 확률로 폭우).
- 눅눅한 창고엔 곰팡이가 핀다: 장마 비가 오는 동안 B["jangma.every"]초마다 창고마다 B["jangma.mold"] 확률로
  곡식·열매(MOLDY) 가운데 가장 많은 것 하나가 곰팡이 슬어 버려진다. 가마니를 깐 창고는 B["jangma.gamani"]배.
- 창고에 **숯** 1이나 **재** B["jangma.ash"]를 넣어 두면 눅눅함을 빨아들여 곰팡이가 피지 않는다.
- 기록: jangma_seen, jangma_mold(곰팡이로 잃은 수), jangma_saved(숯·재로 지킨 장마 수).
"""
from ..config import B, ITEMS
from ..terrain import CYCLE
from .village import struct_role

MOLDY = tuple(k for k in ("조", "콩", "쌀", "볍씨", "씨앗", "가루", "도토리 가루", "도토리", "열매", "버섯", "감", "배추") if k in ITEMS)


class JangmaSystem:
    COMMANDS = {}

    def init_jangma(self):
        self.jangma_until = getattr(self, "jangma_until", 0.0)
        self._jangma_day = self.day_no
        self._jangma_acc = 0.0

    def jangma_on(self):
        return self.t < getattr(self, "jangma_until", 0.0)

    def jangma_start(self, days=None):
        self.jangma_until = self.t + (days if days is not None else B["jangma.days"]) * CYCLE
        self.weather, self.weather_until = "rain", self.t + self.rng.uniform(360, 720)
        for p in self.people.values():
            if p.alive and p.present and not p.bot:
                p.jangma_seen = getattr(p, "jangma_seen", 0) + 1
                p.say("장마가 들었다! 며칠이고 비가 그치지 않는다. 눅눅한 창고엔 곰팡이가 핀다. 창고에 숯이나 재를 넣어 두자.", "warn")

    def jangma_weather(self):
        """날씨가 갤 차례에 장마면 (날씨, 이어질 초)를, 아니면 None 을 준다."""
        if not self.jangma_on():
            return None
        return ("storm" if self.rng.random() < B["jangma.storm"] else "rain"), self.rng.uniform(360, 720)

    def jangma_dry(self, s):
        return s.inv.get("숯", 0) >= 1 or s.inv.get("재", 0) >= B["jangma.ash"]

    def _step_jangma(self, dt):
        if self._jangma_day != self.day_no:
            self._jangma_day = self.day_no
            if self.season == "여름" and self.season_day()[0] == int(B["jangma.start"]) and not self.jangma_on():
                self.jangma_start()
            elif not self.jangma_on() and getattr(self, "_jangma_was", False):
                self._jangma_was = False
                for p in self.people.values():
                    if p.alive and p.present and not p.bot:
                        p.say("길던 장마가 걷혔다. 쨍한 햇볕에 눅눅한 것들을 말리자.", "good")
        if not self.jangma_on():
            return
        self._jangma_was = True
        if self.weather not in ("rain", "storm"):
            return
        self._jangma_acc += dt
        if self._jangma_acc < B["jangma.every"]:
            return
        self._jangma_acc = 0.0
        for s in self.structs.values():
            if struct_role(s.kind) != "store" or s.owner is None:
                continue
            o = self.people.get(s.owner)
            if not o or o.bot:
                continue
            if self.jangma_dry(s):
                if getattr(s, "_jm_saved", 0.0) != self.jangma_until:
                    s._jm_saved = self.jangma_until
                    o.jangma_saved = getattr(o, "jangma_saved", 0) + 1
                    if o.active:
                        o.out.append({"k": "good", "m": "장마에도 창고 속이 보송하다. 넣어 둔 숯·재가 눅눅함을 빨아들였다."})
                continue
            have = [k for k in MOLDY if s.inv.get(k, 0) > 0]
            ch = B["jangma.mold"] * (B["jangma.gamani"] if s.inv.get("가마니") else 1.0)
            ch *= self.mung_mold(s)   # 멍석에 말린 곡식 (meongseok.py)
            if not have or self.rng.random() >= ch:
                continue
            k = max(have, key=lambda x: s.inv[x])
            s.inv[k] -= 1
            if s.inv[k] <= 0:
                del s.inv[k]
            self.structs_changed = True
            o.jangma_mold = getattr(o, "jangma_mold", 0) + 1
            if o.active:
                o.out.append({"k": "warn", "m": f"창고의 {k}에 퍼렇게 곰팡이가 슬어 하나를 버렸다. 숯 1이나 재 {int(B['jangma.ash'])}을(를) 창고에 넣어 두면 눅눅함을 막는다."})
