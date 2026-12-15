"""입추 (칠백서른다섯째 장 "입추").

- "입추 지나 김장 씨 뿌린다": 여름 B["ipc.from"]째 날부터 가을 B["ipc.till"]째 날까지가 김장 배추·무 씨 뿌릴 때.
  이때 배추씨·무씨를 뿌리면 밭 짐 "입추씨" → 거둘 때 포기가 꽉 차 B["ipc.bonus"]배 (ipc_yield).
- 그보다 이른 한여름에 뿌리면 밭 짐 "한여름씨": 땡볕·장마에 무르기 쉬워 거둘 때 B["ipc.rot"]배.
  (가을 늦게 뿌린 것은 그대로 — 첫서리 장이 따로 다룬다.)
- 입추 날(여름 B["ipc.from"]째) 아침, 배추씨·무씨를 가진 사람에게 한 번 알린다 (사람마다 그날 한 번, p._ipc_note).
- farming 씨 뿌리기 → ipc_sow, 거두기 → ipc_yield.
- 기록: ipc_sows(때맞춰 뿌린 밭), ipc_full(꽉 찬 포기로 거둔 번), ipc_rotten.
"""
from ..config import B

KIMJANG = ("배추씨", "무씨")
GOOD, EARLY = "입추씨", "한여름씨"


class IpchuSystem:
    COMMANDS = {}

    def ipc_window(self):
        d = self.season_day()[0]
        return (self.season == "여름" and d >= int(B["ipc.from"])) or (self.season == "가을" and d <= int(B["ipc.till"]))

    def ipc_early(self):
        return self.season == "여름" and self.season_day()[0] < int(B["ipc.from"])

    def ipc_sow(self, p, s, crop):
        """farming 씨 뿌리기: 덧붙일 글."""
        if crop not in KIMJANG:
            return ""
        name = "배추" if crop == "배추씨" else "무"
        if self.ipc_window():
            s.inv[GOOD] = 1
            p.ipc_sows = getattr(p, "ipc_sows", 0) + 1
            return f" 입추 무렵 때맞춰 뿌렸다 — 찬바람 맞으며 자란 김장 {name}은(는) 속이 꽉 찬다."
        if self.ipc_early():
            s.inv[EARLY] = 1
            return f" 한여름 땡볕에 뿌린 {name}은(는) 무르기 쉽다는데… 입추(여름 {int(B['ipc.from'])}째 날)까지 기다릴걸."
        return ""

    def ipc_yield(self, p, s, crop, n):
        """farming 거두기. (n, 덧붙일 글)."""
        good, early = s.inv.pop(GOOD, None), s.inv.pop(EARLY, None)
        if crop not in KIMJANG or n <= 0:
            return n, ""
        name = "배추" if crop == "배추씨" else "무"
        if good:
            m = max(n + 1, int(round(n * B["ipc.bonus"])))
            p.ipc_full = getattr(p, "ipc_full", 0) + 1
            return m, f" 입추에 뿌린 김장 {name}라 포기마다 꽉 찼다!"
        if early:
            m = max(1, int(round(n * B["ipc.rot"])))
            p.ipc_rotten = getattr(p, "ipc_rotten", 0) + (n - m)
            return m, f" 한여름에 뿌린 {name}이(가) 장마에 짓물러 {n - m}포기를 버렸다."
        return n, ""

    def _step_ipchu(self, dt):
        if self.season != "여름" or self.season_day()[0] != int(B["ipc.from"]) or self.dark >= 0.15:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "_ipc_note", None) == self.day_no:
                continue
            if not any(p.has(c) for c in KIMJANG):
                continue
            p._ipc_note = self.day_no
            p.say("오늘이 입추다. 아침저녁 바람 끝이 달라졌다. \"입추 지나 김장 씨 뿌린다\" — 이제 빈 밭에 배추씨·무씨를 뿌릴 때다.", "info")

    def ipc_view(self, p):
        """[김장 씨 뿌릴 때인가, 한여름(이른 때)인가, 때맞춰 뿌린 밭 수]."""
        if p.bot:
            return None
        return [int(self.ipc_window()), int(self.ipc_early()), getattr(p, "ipc_sows", 0)]
