"""증기 자동차 (삼백아흔셋째 장 "증기 자동차").

- 발명(invent): 증기 자동차(쇠 5 + 구리 2 + 장작 4 + 가죽 1 + 토기 1, 돌도끼; 손물건, 짐 한 칸):
  나무 바퀴 넷에 쇠 테, 뒤에 작은 쇠 솥과 굴뚝, 가죽 의자. 출근길 꽉 막힌 도로의 그 차들의 할아버지.
- 몰기(car_drive, 다시 누르면 내림): 들판에서 걸음이 B["car.field"]배, 돌길 위에선 B["car.road"]배. 기력이 거의 들지 않는다
  (달리기 기력 × B["car.stamina"]). 지니고 있기만 해도 짐칸에 B["car.cap"]개를 더 싣는다 (entities.inv_cap).
- 땔감: 달린 거리만큼 솥 땔감(p.car_fuel, m)을 쓴다. 떨어지면 가방에서 석탄(B["car.coal"]m)부터, 없으면 장작(B["car.wood"]m)을
  저절로 넣는다. 둘 다 없으면 멈춘다 (car_stops).
- 물(다리 빼고)·숲·바위·깊은 눈에선 몰 수 없다 (내린다). 어두워도 앞 등을 켜고 달린다. 말·자전거와 함께는 못 탄다.
- 기록: car_made, car_dist, car_best(한 번에 가장 멀리), car_stops, car_coal(쓴 석탄), car_wood(쓴 장작).
"""
from ..config import B
from ..terrain import WATER, FOREST, CLIFF, ROCK

CAR = "증기 자동차"


class JadongchaSystem:
    COMMANDS = {"car_drive": ("_cmd_car_drive", True)}

    def car_made(self, p, name):
        if name != CAR:
            return
        p.car_made = getattr(p, "car_made", 0) + 1
        if p.car_made <= 1 and not p.bot:
            p.say("나무 바퀴 넷에 쇠 테를 두르고, 뒤에 쇠 솥과 굴뚝을 얹었다. 출근길 꽉 막힌 도로의 그 차들의 할아버지다!", "good")

    def car_on(self, p):
        return bool(getattr(p, "car_on_", False)) and bool(p.inv.get(CAR))

    def car_speed(self, p):
        if not self.car_on(p):
            return 1.0
        return B["car.road"] if self.road_at(p.x, p.y) else B["car.field"]

    def car_stamina(self, p):
        return B["car.stamina"] if self.car_on(p) else 1.0

    def _car_rough(self, p):
        c = self.cell(p.x, p.y)
        if c == WATER and not self.on_bridge(p.x, p.y):
            return "물"
        if c == FOREST and not self.road_at(p.x, p.y):
            return "숲"
        if c in (ROCK, CLIFF):
            return "바위"
        if self.snow_depth() > B["car.snow"]:
            return "깊은 눈"
        return None

    def _car_refuel(self, p):
        if p.take("석탄", 1):
            p.car_fuel = getattr(p, "car_fuel", 0.0) + B["car.coal"]
            p.car_coal = getattr(p, "car_coal", 0) + 1
            return "석탄"
        if p.take("장작", 1):
            p.car_fuel = getattr(p, "car_fuel", 0.0) + B["car.wood"]
            p.car_wood = getattr(p, "car_wood", 0) + 1
            return "장작"
        return None

    def _cmd_car_drive(self, p, msg):
        if self.car_on(p):
            p.car_on_ = False
            p.car_run = 0.0
            return p.say("증기 자동차를 세우고 내렸다. 굴뚝에서 김이 피식 빠진다.", "info")
        if not p.inv.get(CAR):
            return p.say("증기 자동차가 없다.")
        if self.riding(p):
            return p.say("말에서 먼저 내리자.")
        why = self._car_rough(p)
        if why:
            return p.say(f"{why}에선 차를 몰 수 없다. 트인 들판이나 돌길로 나가자.")
        if getattr(p, "car_fuel", 0.0) <= 0 and not self._car_refuel(p):
            return p.say("솥에 넣을 석탄이나 장작이 없다.")
        p.bike_on_ = False   # 자전거에선 내린다 (jajeongeo.py)
        p.car_on_ = True
        p.car_run = 0.0
        if getattr(p, "car_dist", 0.0) <= 0 and not p.bot:
            p.say("솥이 끓자 피스톤이 칙칙 바퀴를 민다. 덜컹덜컹, 걷는 것보다 두 배는 빠르다! 짐칸도 넉넉하다.", "good")
        else:
            p.say("증기 자동차에 올라 솥을 데웠다. 칙칙폭폭.", "info")
        return True

    def car_walked(self, p, d):
        """걸은 만큼 (survival._step_person)."""
        if not getattr(p, "car_on_", False) or d <= 0:
            return
        if not p.inv.get(CAR) or self.riding(p):
            p.car_on_ = False
            return
        why = self._car_rough(p)
        if why:
            p.car_on_ = False
            p.car_stops = getattr(p, "car_stops", 0) + 1
            if not p.bot:
                p.say(f"{why} 앞에서 차를 세웠다 (이번 {int(getattr(p, 'car_run', 0.0))}m). 트인 데서 다시 몰자.", "info")
            p.car_run = 0.0
            return
        p.car_fuel = getattr(p, "car_fuel", 0.0) - d
        if p.car_fuel <= 0:
            put = self._car_refuel(p)
            if not put:
                p.car_fuel = 0.0
                p.car_on_ = False
                p.car_stops = getattr(p, "car_stops", 0) + 1
                if not p.bot:
                    p.say("솥의 불이 사그라들어 차가 멈췄다. 석탄이나 장작을 챙기자.", "warn")
                return
        p.car_dist = getattr(p, "car_dist", 0.0) + d
        p.car_run = getattr(p, "car_run", 0.0) + d
        if p.car_run > getattr(p, "car_best", 0.0):
            p.car_best = p.car_run
