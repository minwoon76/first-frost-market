"""물총새 (오백아흔두째 장 "물총새").

- 봄·여름·가을 맑은 낮, 강가 물 위로 뻗은 마른 가지에 물총새 한 마리가 앉아 있다.
  앉는 자리는 날마다 바뀐다 (불에서 강을 따라 위아래 B["ksf.span"]m 안, crc32 로 정함 — 저장 안 함).
- 처음 B["ksf.see"]m 안에 오면 알아본다. 너무 가까이(B["ksf.shy"]m 안) 다가가면 휙 날아가 그날은 오지 않는다.
- 지켜보기 (ksf_watch, B["ksf.shy"]~B["ksf.r"]m, 하루 한 번): 물총새가 쏜살같이 물에 꽂혔다가 물고기를 물고 나온다.
  그 여울에 물고기가 몰려 있다는 것을 안다 → 그날 그 자리 B["ksf.zone"]m 안에서 낚시하면 입질 ×B["ksf.bite"].
- 기록: ksf_seen, ksf_day(지켜본 날), ksf_watches, ksf_fish(물총새 여울에서 낚은 물고기), w.ksf_gone(날아가 버린 날, 저장 안 함).
"""
import zlib

from ..config import B
from ..terrain import CAMP, dist, river_w, river_x


class MulchongsaeSystem:
    COMMANDS = {"ksf_watch": ("_cmd_ksf_watch", True)}

    def ksf_spot(self, day=None):
        """(x, y, 쪽) — 오늘 물총새가 앉은 가지 끝 (물 위로 2m 뻗음). 쪽: -1 서쪽 둑, 1 동쪽 둑."""
        day = self.day_no if day is None else day
        h = zlib.crc32(f"ksf:{day}".encode())
        span = int(B["ksf.span"])
        y = CAMP[1] + (h % (2 * span + 1)) - span
        side = 1 if (h >> 12) & 1 else -1
        x = river_x(y) + side * (river_w(y) / 2 - 2)
        return round(x, 1), round(float(y), 1), side

    def ksf_here(self):
        return (self.season != "겨울" and self.dark < 0.3 and self.weather not in ("rain", "storm")
                and getattr(self, "ksf_gone", None) != self.day_no)

    def _ksf_d(self, p):
        x, y, _ = self.ksf_spot()
        return dist(x, y, p.x, p.y)

    def _cmd_ksf_watch(self, p, msg):
        if not self.ksf_here():
            return p.say("물총새가 보이지 않는다.") or True
        d = self._ksf_d(p)
        if d > B["ksf.r"]:
            return p.say("물총새가 너무 멀다. 조금만 더 다가가자. 너무 가까우면 날아간다.") or True
        if getattr(p, "ksf_day", None) == self.day_no:
            return p.say("오늘은 이미 물총새가 고기 잡는 여울을 봐 두었다.") or True
        p.ksf_day = self.day_no
        p.ksf_watches = getattr(p, "ksf_watches", 0) + 1
        x, y, _ = self.ksf_spot()
        p.out.append({"k": "fx", "fx": "bubble", "x": x, "y": y, "n": 10})
        p.say("숨죽이고 지켜보았다. 파란 물총새가 고개를 까딱하더니... 쏜살같이 물에 꽂혔다! 퐁! 은빛 물고기를 물고 가지로 돌아왔다. "
              "저 여울에 물고기가 몰려 있다. 오늘 저기서 낚시를 하자.", "good")
        return True

    def ksf_bite(self, p):
        """fishing._finish_fish: 오늘 물총새가 알려 준 여울이면 입질이 는다."""
        p.ksf_on_ = False
        if getattr(p, "ksf_day", None) != self.day_no or self.river_frozen:
            return 1.0
        x, y, _ = self.ksf_spot()
        if dist(x, y, p.x, p.y) > B["ksf.zone"]:
            return 1.0
        p.ksf_on_ = True
        return B["ksf.bite"]

    def ksf_fish(self, p):
        """fishing: 물총새 여울에서 물고기를 낚았다."""
        if not getattr(p, "ksf_on_", False):
            return
        p.ksf_fish = getattr(p, "ksf_fish", 0) + 1
        if p.ksf_fish == 1:
            p.say("물총새 말이 맞았다. 여울에 고기가 바글바글하다. 고마워, 물총새야.", "good")
            self.chr_add(f"{p.name}이(가) 물총새가 고기 잡는 여울을 보고 낚시하는 법을 익혔다")

    def _step_mulchongsae(self, dt):
        self._ksf_acc = getattr(self, "_ksf_acc", 0.0) + dt
        if self._ksf_acc < 2.0:
            return
        self._ksf_acc = 0.0
        if not self.ksf_here():
            return
        x, y, _ = self.ksf_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            d = dist(x, y, p.x, p.y)
            if d <= B["ksf.shy"] and getattr(p, "ksf_day", None) != self.day_no:
                self.ksf_gone = self.day_no
                p.ksf_scared = getattr(p, "ksf_scared", 0) + 1
                p.say("찌르르! 너무 다가갔다. 물총새가 파란 줄을 그으며 강 아래로 날아가 버렸다. 오늘은 다시 안 오겠다. 다음엔 몇 걸음 떨어져서 보자.", "warn")
                return
            if not getattr(p, "ksf_seen", None) and d <= B["ksf.see"]:
                p.ksf_seen = self.day_no
                p.say("강가 마른 가지 끝에 손바닥만 한 새가 앉아 있다. 등은 쪽빛, 배는 주황빛, 부리가 길다. 물총새다! 가만히 물속을 노려보고 있다.", "info")

    def ksf_view(self, p):
        """[x, y, 쪽, 지켜볼 수 있나, 오늘 봤나, 거리, 앉아 있나] — 보일 때만 (B["ksf.see"]×2 안), 아니면 오늘 본 여울 [x, y, 쪽, 0, 1, 거리, 0]."""
        if p.bot:
            return None
        x, y, side = self.ksf_spot()
        seen = 1 if getattr(p, "ksf_day", None) == self.day_no else 0
        d = dist(x, y, p.x, p.y)
        if self.ksf_here() and d <= B["ksf.see"] * 2:
            can = 1 if (not seen and d <= B["ksf.r"]) else 0
            return [x, y, side, can, seen, round(d, 1), 1]
        if seen and self.season != "겨울":
            return [x, y, side, 0, 1, round(d, 1), 0]
        return None
