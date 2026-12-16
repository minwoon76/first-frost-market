"""메밀 베개 (육백열여섯째 장 "베개").

- 메밀 베개(만들기: 메밀 4 + 삼베 1): 메밀을 털어 겉껍질만 모아 삼베 자루에 채운다.
  지니고 자면 사각사각 머리 모양대로 꺼져 잠이 깊다: 잠자리 좋음 ×B["pil.rest"] (sleep, pil_rest).
  여름밤엔 메밀 껍질이 바람을 통해 시원하다: 한 번 더 ×B["pil.summer"].
- 메밀 껍질은 베고 잘수록 부서진다. B["pil.life"]밤을 베면 납작해져 덕이 없다 (pil_flat).
  베개 속 갈기(pil_fill): 메밀 B["pil.refill"]으로 새 껍질을 채우면 다시 폭신하다.
- 처음 만든 날(_step_begae가 가방을 본다) "드디어 베개를 베고 잔다" — 회사 책상에 엎드려 자던 날들과 작별.
- 기록: pil_made, pil_nights, pil_used, pil_fills, pil_night_day.
"""
from ..config import B

PILLOW = "메밀 베개"
HUSK = "메밀"


class BegaeSystem:
    COMMANDS = {"pil_fill": ("_cmd_pil_fill", True)}

    def pil_flat(self, p):
        return getattr(p, "pil_used", 0) >= B["pil.life"]

    def pil_rest(self, p):
        """sleep: 메밀 베개를 베고 잔다."""
        if p.bot or not p.has(PILLOW):
            return 1.0
        if getattr(p, "pil_night_day", None) != self.day_no:
            p.pil_night_day = self.day_no
            p.pil_nights = getattr(p, "pil_nights", 0) + 1
            if not self.pil_flat(p):
                p.pil_used = getattr(p, "pil_used", 0) + 1
                if self.pil_flat(p):
                    p.say("베개가 납작하게 꺼졌다. 메밀 껍질이 다 부서졌다. 새 메밀로 속을 갈자.", "warn")
        if self.pil_flat(p):
            return 1.0
        k = B["pil.rest"]
        if self.season == "여름":
            k *= B["pil.summer"]
        return k

    def _step_begae(self, dt):
        self._pil_acc = getattr(self, "_pil_acc", 0.0) + dt
        if self._pil_acc < 5.0:
            return
        self._pil_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or getattr(p, "pil_made", 0) or not p.has(PILLOW):
                continue
            p.pil_made = 1
            p.say("메밀 베개를 쥐어 보니 사각사각 소리가 난다. 회사 책상에 엎드려 자던 날들은 끝. 오늘 밤은 푹 자겠다.", "good")

    def _cmd_pil_fill(self, p, msg):
        if not p.has(PILLOW):
            return p.say("메밀 베개가 없다.") or True
        if getattr(p, "pil_used", 0) < B["pil.life"] * 0.5:
            return p.say("베개가 아직 폭신하다.") or True
        n = int(B["pil.refill"])
        if p.inv.get(HUSK, 0) < n:
            return p.say(f"메밀이 {n}줌 있어야 베개 속을 간다.") or True
        p.take(HUSK, n)
        p.pil_used = 0
        p.pil_fills = getattr(p, "pil_fills", 0) + 1
        p.say("부서진 껍질을 털어 내고 새 메밀 껍질을 채웠다. 사각사각, 다시 폭신하다.", "good")
        return True

    def pil_view(self, p):
        """[남은 밤, 납작함, 갈 수 있음] — 베개가 있을 때."""
        if p.bot or not p.has(PILLOW):
            return None
        used = getattr(p, "pil_used", 0)
        left = max(0, int(B["pil.life"]) - used)
        can = 1 if used >= B["pil.life"] * 0.5 and p.inv.get(HUSK, 0) >= int(B["pil.refill"]) else 0
        return [left, 1 if self.pil_flat(p) else 0, can]
