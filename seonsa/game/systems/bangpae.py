"""방패 (사백열아홉째 장 "방패").

- 방패(레시피, 장작 2 + 가죽 1 + 끈 2, 돌도끼): 장작을 나란히 대고 끈으로 엮은 뒤 가죽을 씌운 둥근 방패.
  어릴 적 냄비 뚜껑 들고 놀던 그 방패가 진짜가 됐다.
- 가방에 지니면 짐승(호랑이·곰·멧돼지·연어 곰·동굴 곰·덫 앞발)이 칠 때 B["shd.block"] 확률로 막아 낸다
  (armor.beast_hit 첫머리 shd_block): 다치는 것은 B["shd.k"]배로 줄고, 갑옷·투구는 그다음에 따진다.
- 호랑이 이빨을 방패로 받아 내면 호랑이가 움찔해 B["shd.flee"]초 물러난다 (tiger 물기 뒤 shd_startle).
- 막을 때마다 방패가 패인다: B["shd.uses"]번 막으면 쪼개져 사라진다 (p.shd_left, 처음 막을 때 정해진다).
- 기록: shd_made, shd_blocks, shd_saved, shd_broken, shd_tigers.
"""
from ..config import B

SHIELD = "방패"


class BangpaeSystem:
    COMMANDS = {}

    def shd_made(self, p, name):
        if name == SHIELD:
            p.shd_made = getattr(p, "shd_made", 0) + 1
            p.shd_left = int(B["shd.uses"])

    def shd_block(self, p, dmg):
        """armor.beast_hit: 방패로 막으면 줄어든 피해를 돌려준다."""
        if not p.inv.get(SHIELD) or dmg <= 0 or self.rng.random() >= B["shd.block"]:
            return dmg
        if getattr(p, "shd_left", 0) <= 0:
            p.shd_left = int(B["shd.uses"])
        p.shd_left -= 1
        hurt = dmg * B["shd.k"]
        p.shd_blocks = getattr(p, "shd_blocks", 0) + 1
        p.shd_saved = round(getattr(p, "shd_saved", 0.0) + dmg - hurt, 1)
        p._shd_t = self.t
        if p.shd_left <= 0:
            p.take(SHIELD)
            p.shd_broken = getattr(p, "shd_broken", 0) + 1
            p.out.append({"k": "warn", "m": "쾅! 막아 내긴 했지만 방패가 두 쪽으로 쪼개졌다. 새로 엮자."})
        else:
            p.out.append({"k": "good", "m": f"쾅! 방패로 받아 냈다. (방패 {p.shd_left}번 더 버틴다)"})
        return hurt

    def shd_startle(self, tg, p):
        """tiger 물기 뒤: 방금 방패로 막았으면 호랑이가 움찔해 물러난다."""
        if getattr(p, "_shd_t", None) != self.t or p.hp <= 0:
            return False
        p.shd_tigers = getattr(p, "shd_tigers", 0) + 1
        self._tiger_flee(tg, p, B["shd.flee"])
        p.out.append({"k": "good", "m": "방패에 이빨이 박힌 호랑이가 움찔하더니 뒷걸음질 친다!"})
        return True
