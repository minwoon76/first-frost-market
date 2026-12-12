"""붕대 (삼백서른한째 장 "붕대").

- 붕대(레시피: 삼베 1 + 약초 1 → 2): 약초를 찧어 바른 삼베를 길게 찢어 만다. 출근 가방 속 밴드가 그립다.
- 스스로 지혈: 쓰러졌을 때 가방에 붕대가 있고, B["band.wait"]초를 버티는 동안 곁 B["band.safe"]m에 호랑이·멧돼지·곰이
  없으면, 이를 악물고 상처를 동여매 일어난다 (체력 B["band.hp"], 붕대 하나). 굶주림·추위로 쓰러졌을 땐 안 된다.
- 남을 일으킬 때 붕대가 있으면 B["band.revive_k"]배 빨리 일으키고, 일어난 사람 체력이 B["band.revive_hp"] 더 많다 (붕대 하나).
- 기록: band_self(스스로 일어난 번), band_aid(붕대로 남을 일으킨 번).
"""
from ..config import B
from ..terrain import dist

BAND = "붕대"
BEASTS = ("boar", "bear")


class BungdaeSystem:
    COMMANDS = {}

    def band_threat(self, p):
        r = B["band.safe"]
        if any(dist(tg.x, tg.y, p.x, p.y) < r for tg in self.tigers.values()):
            return True
        return any(a.kind in BEASTS and dist(a.x, a.y, p.x, p.y) < r for a in self.animals.values())

    def band_self(self, p):
        """survival._step_person: 쓰러진 사람이 스스로 붕대를 감는다. 참이면 일어났다."""
        if not p.inv.get(BAND) or p.hunger <= 0 or p.warmth <= 0:
            return False
        if B["person.downed_time"] - p.downed_left < B["band.wait"] or self.band_threat(p):
            return False
        p.take(BAND)
        p.downed = False
        p.hp = B["band.hp"]
        p.band_self_n = getattr(p, "band_self_n", 0) + 1
        p.say("이를 악물고 붕대로 상처를 꽉 동여맸다. 피가 멎는다... 비틀비틀 일어섰다. 살았다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 쓰러졌다가 스스로 상처를 동여매고 일어났다.", p.x, p.y)
        return True

    def band_revive_k(self, p):
        return B["band.revive_k"] if p.inv.get(BAND) else 1.0

    def band_revived(self, p, o):
        """social._finish_revive: 붕대로 일으켰다."""
        if not p.take(BAND):
            return
        o.hp = min(100.0, o.hp + B["band.revive_hp"])
        p.band_aid = getattr(p, "band_aid", 0) + 1
        p.say(f"상처에 붕대를 감아 주었다. {self.label_for(p, o)}의 얼굴에 핏기가 돈다.", "good")
