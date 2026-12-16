"""자전거 (삼백스물아홉째 장 "자전거").

- 발명(invent): 자전거(쇠 2 + 장작 3 + 가죽 1 + 끈 2, 돌도끼): 통나무를 깎은 바퀴 둘에 쇠 테를 두르고,
  쇠 막대로 뼈대와 발판·사슬을 이어 가죽 안장을 얹는다. 출근길에 타던 따릉이.
- 타기(bike_ride, 다시 누르면 내림): 들판에서 걸음이 B["bike.field"]배, 돌길 위에선 B["bike.road"]배.
  페달을 밟으니 뛰는 것보다 기력이 덜 든다 (탄 동안 달리기 기력 소모 × B["bike.stamina"]).
- 숲(나무뿌리)·물(다리 빼고)·바위·깊은 눈(B["bike.snow"] 넘게)·어둠에 들어서면 내려서 끈다 (bike_stops). 넘어지진 않는다.
- B["bike.joy_m"]m 탈 때마다 바람을 가르는 기쁨. 기록: bike_dist, bike_best(한 번에 가장 멀리), bike_stops.
"""
from ..config import B
from ..terrain import WATER, FOREST, CLIFF, ROCK

BIKE = "자전거"


class JajeongeoSystem:
    COMMANDS = {"bike_ride": ("_cmd_bike_ride", True)}

    def bike_on(self, p):
        return bool(getattr(p, "bike_on_", False)) and bool(p.inv.get(BIKE))

    def bike_speed(self, p):
        if not self.bike_on(p):
            return 1.0
        return B["bike.road"] if self.road_at(p.x, p.y) else B["bike.field"]

    def bike_stamina(self, p):
        return B["bike.stamina"] if self.bike_on(p) else 1.0

    def _bike_rough(self, p):
        c = self.cell(p.x, p.y)
        if c == WATER and not self.on_bridge(p.x, p.y):
            return "물"
        if c == FOREST and not self.road_at(p.x, p.y):
            return "숲"
        if c in (ROCK, CLIFF):
            return "바위"
        if self.snow_depth() > B["bike.snow"]:
            return "깊은 눈"
        if self.dark > 0.6:
            return "어둠"
        return None

    def _cmd_bike_ride(self, p, msg):
        if self.bike_on(p):
            p.bike_on_ = False
            p.bike_run = 0.0
            return p.say("자전거에서 내려 받침대를 톡 세웠다.", "info")
        if not p.inv.get(BIKE):
            return p.say("자전거가 없다.")
        if self.riding(p):
            return p.say("말에서 먼저 내리자.")
        why = self._bike_rough(p)
        if why:
            return p.say(f"{why}에선 자전거를 탈 수 없다. 트인 들판이나 돌길로 나가자.")
        p.car_on_ = False   # 증기 자동차에선 내린다 (jadongcha.py)
        p.bike_on_ = True
        p.bike_run = 0.0
        if getattr(p, "bike_dist", 0.0) <= 0 and not p.bot:
            p.say("안장에 앉아 페달을 꾹 밟자 바퀴가 덜컹덜컹 구른다. 출근길 따릉이 생각이 난다. 바람이 시원하다!", "good")
        else:
            p.say("자전거에 올라탔다.", "info")
        return True

    def bike_walked(self, p, d):
        """걸은 만큼 (survival._step_person에서 부른다)."""
        if not getattr(p, "bike_on_", False) or d <= 0:
            return
        if not p.inv.get(BIKE) or self.riding(p):
            p.bike_on_ = False
            return
        why = self._bike_rough(p)
        if why:
            p.bike_on_ = False
            p.bike_stops = getattr(p, "bike_stops", 0) + 1
            run = getattr(p, "bike_run", 0.0)
            p.bike_run = 0.0
            if not p.bot:
                p.say(f"{why} 앞에서 자전거를 내려 끌었다 (이번 {int(run)}m). 트인 데서 다시 타자.", "info")
            return
        p.bike_dist = getattr(p, "bike_dist", 0.0) + d
        p.bike_run = getattr(p, "bike_run", 0.0) + d
        if p.bike_run > getattr(p, "bike_best", 0.0):
            p.bike_best = p.bike_run
        p.bike_acc = getattr(p, "bike_acc", 0.0) + d
        if p.bike_acc >= B["bike.joy_m"]:
            p.bike_acc = 0.0
            p.joy = max(getattr(p, "joy", 0.0), B["bike.joy"])
