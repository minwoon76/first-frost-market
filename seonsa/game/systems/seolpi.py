"""설피 (이백예순째 장 "설피").

- 겨울에 눈이 오면 땅에도 눈이 쌓인다 (snow_ground 0~100, 초당 B["seolpi.rate"]). 그치면 녹는다
  (겨울 초당 B["seolpi.melt"], 다른 철은 10배). wx.snowDeep.
- 눈이 B["seolpi.deep_from"]을 넘으면 뭍에서 걸음이 무거워진다: 100이면 ×B["seolpi.deep"] (seolpi_speed → survival._speed).
  돌길 위는 쓸어 두니 괜찮다.
- **설피**(레시피, 나뭇가지 4·끈 2, 돌날): 신에 덧대는 둥근 눈신. 지니면 깊은 눈에서 빠지지 않아 느려짐이 B["seolpi.shoe"]만큼만 남는다.
- 기록: seolpi_made(만든 수, crafting), seolpi_secs(설피 신고 깊은 눈을 걸은 초), snow_deep_secs(맨발로 빠진 초).
"""
from ..config import B
from ..terrain import WATER

SHOE = "설피"


class SeolpiSystem:
    COMMANDS = {}

    def _step_seolpi(self, dt):
        acc = getattr(self, "_seolpi_acc", 0.0) + dt
        if acc < 2.0:
            self._seolpi_acc = acc
            return
        self._seolpi_acc = 0.0
        g = getattr(self, "snow_ground", 0.0)
        if self.season == "겨울" and getattr(self, "weather", None) in ("rain", "storm"):
            g = min(100.0, g + B["seolpi.rate"] * acc)
        elif g > 0:
            g = max(0.0, g - B["seolpi.melt"] * acc * (1.0 if self.season == "겨울" else 10.0))
        was_deep = getattr(self, "snow_ground", 0.0) >= B["seolpi.deep_from"]
        self.snow_ground = g
        deep = g >= B["seolpi.deep_from"]
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            if deep and not was_deep:
                p.say("눈이 발목을 넘어 무릎께까지 쌓였다. 걸음마다 푹푹 빠진다." + ("" if p.has(SHOE) else " 설피를 엮어 신으면 눈 위를 걸을 수 있다."), "warn")
            if deep and (p.mx or p.my) and self.cell(p.x, p.y) != WATER:
                if p.has(SHOE):
                    p.seolpi_secs = getattr(p, "seolpi_secs", 0.0) + acc
                else:
                    p.snow_deep_secs = getattr(p, "snow_deep_secs", 0.0) + acc

    def snow_depth(self):
        return getattr(self, "snow_ground", 0.0)

    def seolpi_speed(self, p):
        """_speed 가 부른다 (뭍에서만)."""
        g = self.snow_depth()
        lo = B["seolpi.deep_from"]
        if g < lo or self.road_at(p.x, p.y) or getattr(p, "sled_on", False) or self.stilt_on(p) or self.ski_on(p):   # 죽마 (jukma.py), 스키 (seuki.py)
            return 1.0
        k = min(1.0, (g - lo) / max(1.0, 100.0 - lo) * 0.6 + 0.4)
        slow = (1.0 - B["seolpi.deep"]) * k
        if p.has(SHOE):
            slow *= B["seolpi.shoe"]
        return 1.0 - slow

    def seolpi_built(self, p, name):
        if name == SHOE:
            p.seolpi_made = getattr(p, "seolpi_made", 0) + 1
