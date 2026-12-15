"""워낭 (칠백아흔두째 장 "워낭").

- 워낭(레시피, 구리 1 + 끈 1, 소를 들이고 나서): 소 목에 다는 놋쇠 방울. 걸을 때마다 딸랑— 한다.
- 달기 (wnn_hang): 가방의 워낭을 송아지·소 목에 단다. 한 번 달면 그만 (소가 크면 그대로).
- 소가 사는 곳(외양간, 없으면 내 집)에서 B["wnn.r"]m 안으로 호랑이가 다가오면 소가 놀라 날뛰며 워낭이 요란하게 운다:
  · 주인이 그곳에서 B["wnn.hear"]m 안에 있으면 듣는다. 자고 있었으면 깬다 (호랑이가 오는 줄 알고 불을 살피게).
  · 한 번 울면 B["wnn.gap"]초는 다시 울리지 않는다.
- 낮에 소를 데리고 일하면(쟁기질·여물) 워낭 소리가 정겨워 기쁨 B["wnn.joy"].
- 기록: wnn_hung(단 날), wnn_rings, wnn_woke.
"""
from ..config import B
from ..terrain import dist

BELL = "워낭"


class WonangBellSystem:
    COMMANDS = {"wnn_hang": ("_cmd_wnn_hang", True)}

    def wnn_on(self, p):
        return getattr(p, "wnn_hung", None) is not None and self.cow_of(p) > 0

    def wnn_spot(self, p):
        s = self.barn_of(p) or self.ng_home(p)
        return (s.x, s.y) if s else None

    def _cmd_wnn_hang(self, p, msg):
        if not self.cow_of(p):
            return p.say("워낭을 달 소가 없다.")
        if getattr(p, "wnn_hung", None) is not None:
            return p.say("소 목엔 벌써 워낭이 달려 있다.")
        if not p.take(BELL, 1):
            return p.say("달 워낭이 없다. (구리 1, 끈 1)")
        p.wnn_hung = self.day_no
        p.joy = max(getattr(p, "joy", 0.0), B["wnn.joy"])
        p.say("소 목에 워낭을 달았다. 고개를 끄덕일 때마다 딸랑, 딸랑— 맑은 소리가 난다. 호랑이가 오면 소가 먼저 알 것이다.", "good")
        return True

    def wnn_work(self, p):
        """쟁기질·여물 때: 워낭 소리 한 마디."""
        if not self.wnn_on(p):
            return ""
        p.joy = max(getattr(p, "joy", 0.0), B["wnn.joy"])
        return " 딸랑, 딸랑— 워낭 소리가 정겹다."

    def _step_wonang(self, dt):
        self._wnn_t = getattr(self, "_wnn_t", 0.0) + dt
        if self._wnn_t < 2.0:
            return
        self._wnn_t = 0.0
        tigers = [tg for tg in self.tigers.values() if tg.state not in ("home", "trapped", "dead")]
        if not tigers:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or not self.wnn_on(p):
                continue
            if self.t - getattr(p, "_wnn_last", -1e9) < B["wnn.gap"]:
                continue
            sp = self.wnn_spot(p)
            if not sp or not any(dist(tg.x, tg.y, sp[0], sp[1]) <= B["wnn.r"] for tg in tigers):
                continue
            p._wnn_last = self.t
            if dist(p.x, p.y, sp[0], sp[1]) > B["wnn.hear"]:
                continue
            p.wnn_rings = getattr(p, "wnn_rings", 0) + 1
            woke = bool(p.action and p.action.get("kind") == "sleep")
            if woke:
                p.action = None
                p.wnn_woke = getattr(p, "wnn_woke", 0) + 1
            p.say(("자다가 퍼뜩 깼다. " if woke else "") + "딸랑딸랑딸랑! 소가 놀라 날뛰며 워낭이 요란하게 운다. 음매애— 호랑이가 가까이 와 있다! 불을 살피자.", "danger")

    def wnn_view(self, p):
        if not self.cow_of(p):
            return None
        return [1 if getattr(p, "wnn_hung", None) is not None else 0, 1 if p.inv.get(BELL) else 0, getattr(p, "wnn_rings", 0)]
