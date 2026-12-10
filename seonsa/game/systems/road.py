"""돌길 (아흔다섯째 장 "길을 닦다").

- **돌길**(Struct "돌길", place "road": 돌 2, 진흙 1, 돌괭이)은 납작한 돌을 진흙에 박아 깐 한 칸 길.
  다른 건물과 4m 규칙 없이 깐다. 돌길끼리는 B["road.gap"]m 넘게 띄우고, 다른 건물 바로 위(1.2m)에는 못 깐다.
- 돌길 B["road.radius"]m 안에선 걸음이 B["road.speed"]배 (달구지를 끌면 B["road.cart"]배 더). 사람·주민 모두.
- 비·눈에도 진창이 안 된다: 비 오는 날 돌길은 B["road.rain"]배 더 빠르다.
- 기록: road_walk(돌길 위로 걸은 m), roads(깐 칸 수, crafting에서), road_users(내 길을 걸은 이웃 수).
"""
import math

from ..config import B
from .village import struct_role

ROAD = "돌길"


class RoadSystem:
    COMMANDS = {}

    def road_check_place(self, p):
        for s in self.structs.values():
            d = math.hypot(s.x - p.x, s.y - p.y)
            if struct_role(s.kind) == "road":
                if d < B["road.gap"]:
                    return "바로 곁에 돌길이 있다. 한 걸음 더 가서 잇자."
            elif d < 1.2:
                return "지은 것 바로 위에는 길을 깔 수 없다."
        return None

    def road_at(self, x, y):
        r = B["road.radius"]
        for s in self.structs.values():
            if s.kind == ROAD and abs(s.x - x) < r and abs(s.y - y) < r and math.hypot(s.x - x, s.y - y) < r:
                return s
        return None

    def road_speed(self, p):
        s = self.road_at(p.x, p.y)
        if not s:
            return 1.0
        m = B["road.speed"]
        if self.carting(p):
            m *= B["road.cart"]
        if self.weather in ("rain", "snow", "storm"):
            m *= B["road.rain"]
        return m

    def road_walked(self, p, d):
        s = self.road_at(p.x, p.y)
        if not s:
            return
        p.road_walk = getattr(p, "road_walk", 0.0) + d
        if s.owner and s.owner != p.id:
            o = self.people.get(s.owner)
            if o is not None:
                seen = getattr(o, "road_seen", None)
                if seen is None:
                    seen = o.road_seen = set()
                if p.id not in seen:
                    seen.add(p.id)
                    o.road_users = getattr(o, "road_users", 0) + 1

    def road_built(self, p):
        p.roads = getattr(p, "roads", 0) + 1
        n = sum(1 for s in self.structs.values() if s.kind == ROAD and s.owner == p.id)
        if n in (3, 10, 30):
            p.say(f"돌길이 {n}칸 이어졌다. 그 위로는 걸음이 가볍다.", "good")
