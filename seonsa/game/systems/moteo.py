"""모터배 (삼백쉰다섯째 장 "모터배").

- 발명(invent): 배 모터(쇠 2 + 구리 2 + 대나무 1 + 끈 1, 돌도끼): 구리 줄 감은 전동기에 대나무 프로펠러를 물려 통나무배 꼬리에 끈으로 묶는다.
- 통나무배와 배 모터를 들고 (얼지 않은) 강물에 들어가면, 가방 전지로 모터가 돈다.
  물 위 속도가 통나무배의 B["boat.k"]배 (survival._speed → boat_speed). 노를 젓지 않아 기운도 덜 든다.
- 전지 하나가 B["boat.secs"]초 (p.boat_left). 움직이는 동안만 닳고, 다 닳으면 가방 전지를 저절로 갈아 끼운다.
- 멈춰 낚을 때는 모터가 서 있어 물고기가 놀라지 않는다 (통나무배 입질 그대로).
- 기록: boat_made, boat_walk(모터로 간 m), boat_cells, boat_best(한 번에 간 m).
"""
from ..config import B
from ..terrain import WATER

MOTOR, CANOE, CELL = "배 모터", "통나무배", "전지"


class MoteoSystem:
    def boat_made(self, p, name):
        if name != MOTOR:
            return
        p.boat_made = getattr(p, "boat_made", 0) + 1
        if p.boat_made <= 1 and not p.bot:
            p.say("전동기에 대나무 프로펠러를 물렸다. 통나무배 꼬리에 묶고 전지만 있으면 노 없이 강을 달린다.", "good")

    def boat_on(self, p):
        """통나무배 + 배 모터 + 전기가 있고 얼지 않은 물 위인가"""
        if not (p.inv.get(MOTOR) and p.inv.get(CANOE)) or self.river_frozen:
            return False
        if self.cell(p.x, p.y) != WATER or self.on_bridge(p.x, p.y):
            return False
        return getattr(p, "boat_left", 0.0) > 0 or p.has(CELL)

    def boat_speed(self, p):
        """survival._speed: 모터가 돌면 빠르다"""
        return B["boat.k"] if self.boat_on(p) else 1.0

    def boat_moved(self, p, d, dt):
        """survival 움직임: 모터로 간 거리, 전기 닳기"""
        if d <= 0 or not self.boat_on(p):
            if getattr(p, "boat_run_", 0.0) > 0:
                p.boat_best = max(getattr(p, "boat_best", 0), round(p.boat_run_))
                p.boat_run_ = 0.0
            return
        if getattr(p, "boat_left", 0.0) <= 0:
            p.take(CELL)
            p.boat_left = B["boat.secs"]
            p.boat_cells = getattr(p, "boat_cells", 0) + 1
            if p.boat_cells == 1 and not p.bot:
                p.say("털털털털-! 프로펠러가 물을 차고 배가 미끄러지듯 나간다. 노 저을 필요가 없다!", "good")
        p.boat_left = max(0.0, p.boat_left - dt)
        p.boat_walk = getattr(p, "boat_walk", 0.0) + d
        p.boat_run_ = getattr(p, "boat_run_", 0.0) + d
        if p.boat_left <= 0 and not p.has(CELL) and not p.bot:
            p.say("털털… 모터가 멎었다. 전지가 다 됐다. 이제 노를 젓자.", "warn")
