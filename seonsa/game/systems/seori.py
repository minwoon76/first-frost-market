"""첫서리 (백아흔여섯째 장 "첫서리").

- 가을 B["seori.from"]째 날부터, 해 지기 B["seori.eve"]초 전에 그날 밤 서리를 점친다 (omen_roll "seori", B["seori.chance"]).
  하늘이 흐리거나 비가 오면 구름이 이불처럼 덮어 서리가 내리지 않는다. 가을 마지막 날까지 한 번도 안 내렸으면 반드시 내린다.
  서리 점이 나면 바깥 사람에게 "밤새 서리가 내리겠다"고 알린다 (wx.seori = 1).
- 이튿날 새벽(해 뜬 뒤 B["seori.morning"] 안): 들판이 하얗다 (wx.seori = 2). 그해 처음이면 첫서리.
  - 덜 여문(자람 < 100) 밭·논 작물은 거적(덮개)이나 유리 온실이 없으면 포기의 B["seori.loss"]만큼 언다 (배추는 빼고).
  - 배추는 서리를 맞으면 단맛이 든다: 밭 inv "서리" = 1, 거둘 때 배추 B["seori.baechu"]포기 더 (seori_baechu).
  - 서리 내린 아침엔 바깥 추위가 B["seori.cold"]배 (weather_cold).
- 기록: seori_seen(서리 아침을 본 번), seori_first(첫서리를 본 해), seori_lost(언 포기), seori_saved(거적 덕에 지킨 번),
  seori_covers(서리 예보에 거적 덮은 번), seori_sweet(서리 맞은 배추 거둔 번).
"""
from ..config import B
from ..core import DAY_LEN, CYCLE

COVER_SKIP = ("배추씨", "보리")   # 배추는 서리 맞으면 달고, 보리는 서리에 끄떡없다


class SeoriSystem:
    COMMANDS = {}

    def seori_state(self):
        """0 없음, 1 오늘 밤 서리 예보, 2 서리 내린 아침."""
        if getattr(self, "_seori_hit_day", None) == self.day_no and self.tod < CYCLE * B["seori.morning"]:
            return 2
        if getattr(self, "_seori_next", None) == self.day_no + 1:
            return 1
        return 0

    def seori_cold(self, p):
        return B["seori.cold"] if self.seori_state() == 2 else 1.0

    def seori_baechu(self, s):
        return int(B["seori.baechu"]) if s.inv.get("서리") else 0

    def seori_covered(self, p, s):
        """hail.py 거적 덮기에서 부른다."""
        if self.seori_state() == 1:
            p.seori_covers = getattr(p, "seori_covers", 0) + 1

    def _seori_forecast(self):
        sd, left = self.season_day()
        if self.season != "가을" or sd < B["seori.from"]:
            return
        if getattr(self, "_seori_eve", None) == self.day_no:
            return
        self._seori_eve = self.day_no
        first = getattr(self, "_seori_year", None) != self.seol_year_no()
        if self.weather in ("rain", "storm", "cloudy", "fog"):
            return
        if not (self.omen_roll("seori", B["seori.chance"]) or (first and left <= 1)):
            return
        self._seori_next = self.day_no + 1
        for p in self.people.values():
            if p.alive and p.present and not p.bot:
                p.say("하늘이 유리처럼 맑고 바람 한 점 없다. 밤새 서리가 내리겠다. 덜 여문 밭에 거적을 덮자.", "warn")

    def seol_year_no(self):
        return (self.day_no - 1) // (int(B["time.season_days"]) * 4)

    def _seori_morning(self):
        from .farming import planted
        self._seori_hit_day = self.day_no
        yr = self.seol_year_no()
        first = getattr(self, "_seori_year", None) != yr
        self._seori_year = yr
        lost_by, saved_by = {}, {}
        for s in list(self.fields()):
            crop, n = planted(s)
            if not crop or n <= 0:
                continue
            if crop in COVER_SKIP:
                if crop == "배추씨":
                    s.inv["서리"] = 1
                    self.structs_changed = True
                continue
            if s.inv.get("자람", 0) >= 100:
                continue
            if s.inv.get("덮개") or s.inv.get("온실"):
                saved_by.setdefault(s.owner, 0)
                saved_by[s.owner] += 1
                continue
            k = max(1, round(n * B["seori.loss"]))
            left = n - k
            if left <= 0:
                self._clear_field(s)
            else:
                s.inv[crop] = left
            self.structs_changed = True
            lost_by[s.owner] = lost_by.get(s.owner, 0) + k
        for p in self.people.values():
            if not p.alive or not p.present:
                continue
            if p.id in lost_by:
                p.seori_lost = getattr(p, "seori_lost", 0) + lost_by[p.id]
            if p.id in saved_by:
                p.seori_saved = getattr(p, "seori_saved", 0) + 1
            if p.bot:
                continue
            p.seori_seen = getattr(p, "seori_seen", 0) + 1
            if first:
                p.seori_first = getattr(p, "seori_first", 0) + 1
            msg = "첫서리가 내렸다. 들판이 하얗게 반짝이고 입김이 허옇다." if first else "밤새 서리가 내렸다. 풀잎마다 하얀 서리꽃."
            if p.id in lost_by:
                msg += f" 덜 여문 밭작물 {lost_by[p.id]}포기가 얼어 버렸다..."
            elif p.id in saved_by:
                msg += " 거적 덮은 밭은 멀쩡하다."
            msg += " 서리 맞은 배추는 달다."
            p.say(msg, "warn" if p.id in lost_by else "info")

    def _step_seori(self, dt):
        self._sr_acc = getattr(self, "_sr_acc", 0.0) + dt
        if self._sr_acc < 2.0:
            return
        self._sr_acc = 0.0
        if self.tod < DAY_LEN and DAY_LEN - self.tod <= B["seori.eve"]:
            self._seori_forecast()
        if getattr(self, "_seori_next", None) == self.day_no and self.tod < CYCLE * B["seori.morning"] and getattr(self, "_seori_hit_day", None) != self.day_no:
            self._seori_morning()
