"""살얼음 (이백서른넷째 장 "살얼음").

- 겨울 첫날과 마지막 날엔 강 얼음이 얇다 (wx.thinIce). 언 강 위를 걸으면 2초마다 B["ice.crack"] 확률로 얼음이 "쩌억" 갈라진다.
  한 번 갈라지면 B["ice.warn"]초 안에 물 밖으로 못 나가면 **풍덩** 빠진다: 체온 B["ice.cold"], 체력 B["ice.hurt"] 잃고 흠뻑 젖는다.
- 장대(레시피, 장작 1, 돌도끼): 가방에 있으면 갈라질 때 장대를 가로 걸쳐 버틴다 — 빠지지 않는다. 얼음을 두드려 보며 건너는 옛 지혜.
- 기록: ice_cracks(갈라진 수), ice_falls(빠진 수), ice_saves(장대로 버틴 수).
"""
from ..config import B
from ..terrain import WATER

POLE = "장대"


class SareoreumSystem:
    COMMANDS = {}

    def thin_ice(self):
        if self.season != "겨울":
            return False
        first, left = self.season_day()
        return first == 1 or left == 1

    def _step_sareoreum(self, dt):
        self._ice_acc = getattr(self, "_ice_acc", 0.0) + dt
        if self._ice_acc < 2.0:
            return
        step, self._ice_acc = self._ice_acc, 0.0
        thin = self.thin_ice()
        for p in self.people.values():
            if not p.alive or not p.present or p.bot:
                continue
            on_ice = thin and self.cell(p.x, p.y) == WATER and not self.on_bridge(p.x, p.y)
            crack = getattr(p, "ice_crack_t", None)
            if not on_ice:
                if crack is not None:
                    p.ice_crack_t = None
                    p.say("휴, 뭍으로 올라섰다. 등골이 서늘하다.", "info")
                continue
            if crack is not None:
                if self.t - crack < B["ice.warn"]:
                    continue
                p.ice_crack_t = None
                if p.has(POLE):
                    p.ice_saves = getattr(p, "ice_saves", 0) + 1
                    p.say("발밑 얼음이 꺼졌다! 가로 든 장대가 구멍 양쪽에 걸려 버텼다. 엉금엉금 기어 나왔다.", "good")
                    continue
                p.ice_falls = getattr(p, "ice_falls", 0) + 1
                p.warmth = max(0.0, p.warmth - B["ice.cold"])
                p.hp -= B["ice.hurt"] * self.gmj_fall(p, "풍덩")   # 박 구명조끼 (gumyeong.py)
                p.cause = "살얼음"
                p.say("풍덩! 살얼음이 꺼져 얼음물에 빠졌다! 온몸이 얼어붙는다. 어서 불가로!", "danger")
                if p.hp <= 0:
                    self._down(p, "살얼음")
                continue
            if self.rng.random() < B["ice.crack"] * step / 2.0:
                p.ice_crack_t = self.t
                p.ice_cracks = getattr(p, "ice_cracks", 0) + 1
                p.say("쩌억… 발밑 얼음이 갈라진다! 살얼음이다. 어서 물 밖으로!" + ("" if p.has(POLE) else " (장대가 있었더라면…)"), "danger")
