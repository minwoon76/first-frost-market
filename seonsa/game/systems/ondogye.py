"""온도계 (삼백아흔여덟째 장 "온도계").

- 발명(invent): 온도계(유리 1 + 소주 1 + 대나무 1, 돌도끼; 손물건):
  가는 유리 대롱에 붉게 물들인 소주를 담고 대나무 판에 눈금을 새겼다. 사무실 벽 온도계가 이렇게 생겼었다.
- 지니고 있으면 몸이 얼마나 빨리 식는지 안다:
  B["thermo.every"]초마다 체온이 변한 빠르기를 재서, 식는 중이면 "이대로면 몇 분 뒤 얼어 쓰러진다"를 화면에 띄운다 (view thermo).
  남은 시간이 B["thermo.warn"]초 아래로 떨어지면 한 번 크게 경고한다 (다시 데워질 때까지 한 번).
- 기록: thermo_made, thermo_warns.
"""
from ..config import B

THERMO = "온도계"


class OndogyeSystem:
    COMMANDS = {}

    def thermo_made(self, p, name):
        if name != THERMO:
            return
        p.thermo_made = getattr(p, "thermo_made", 0) + 1
        if p.thermo_made <= 1 and not p.bot:
            p.say("유리 대롱에 붉게 물들인 소주를 담고 대나무 판에 눈금을 새겼다. 사무실 벽에 걸려 있던 그 온도계. 이제 몸이 얼마나 빨리 식는지 보인다.", "good")

    def thermo_left(self, p):
        """얼어 쓰러지기까지 남은 초 (식는 중이 아니면 None)"""
        rate = getattr(p, "thermo_rate", 0.0)
        if not p.inv.get(THERMO) or rate >= -1e-6:
            return None
        return max(0.0, p.warmth / -rate)

    def _step_ondogye(self, dt):
        self._thermo_acc = getattr(self, "_thermo_acc", 0.0) + dt
        if self._thermo_acc < B["thermo.every"]:
            return
        step, self._thermo_acc = self._thermo_acc, 0.0
        for p in self.people.values():
            if not p.alive or not p.present or not p.inv.get(THERMO):
                continue
            prev = getattr(p, "thermo_prev", None)
            p.thermo_prev = p.warmth
            if prev is None:
                continue
            p.thermo_rate = (p.warmth - prev) / step
            left = self.thermo_left(p)
            if left is None or p.thermo_rate >= 0:
                p.thermo_warned = False
                continue
            if left < B["thermo.warn"] and not getattr(p, "thermo_warned", False) and not p.downed:
                p.thermo_warned = True
                p.thermo_warns = getattr(p, "thermo_warns", 0) + 1
                if not p.bot:
                    p.say(f"온도계 눈금이 뚝뚝 떨어진다! 이대로면 {self.thermo_mins(left)}분 뒤 얼어 쓰러진다. 어서 불가로!", "danger")

    def thermo_mins(self, secs):
        from ..terrain import CYCLE
        return max(1, int(round(secs * 1440 / CYCLE)))

    def thermo_view(self, p):
        left = self.thermo_left(p)
        if left is None:
            if not p.inv.get(THERMO):
                return None
            return 1 if getattr(p, "thermo_rate", 0.0) > 1e-6 else 0   # 1 데워짐, 0 그대로
        return -self.thermo_mins(left)
