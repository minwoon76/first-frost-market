"""풍차 (삼백열다섯째 장 "풍차").

- 발명(invent): 출근길 강변 풍력 발전기의 하얀 날개를 떠올린다. 풍차(Struct "풍차", place "windmill"):
  장작 4 + 돌 4 + 삼베 2 + 끈 2, 돌도끼. 강도 말도 없는 곳에서 바람으로 곡식을 찧는다.
- 물레방아처럼 확에 곡식(조·쌀)을 부으면(mill_put) 가루가 된다 (mill.py MILLS). 남의 풍차면 삯.
- 바람이 불 때만 돈다: 맑은 날은 잔잔해 멈추고, 흐리거나 비·눈이면 돈다 (pc_wind).
  한 되 찧는 시간 = mill.time × B["pc.speed"], 폭풍엔 × B["pc.storm"] (더 빨리).
- 기록: pc_built (세운 풍차), pc_flour (내 풍차가 찧은 되, 주인).
"""
from ..config import B

PUNGCHA = "풍차"
WINDY = ("cloudy", "rain", "storm", "snow")


class PungchaSystem:
    COMMANDS = {}

    def pc_wind(self, s):
        """mill.mill_running: 풍차는 바람이 불 때만."""
        return self.weather in WINDY

    def pc_time(self, s):
        """mill.mill_time 배율."""
        return B["pc.speed"] * (B["pc.storm"] if self.weather == "storm" else 1.0)

    def pc_built(self, p, name):
        if name != PUNGCHA:
            return
        p.pc_built = getattr(p, "pc_built", 0) + 1
        if p.pc_built <= 1 and not p.bot:
            p.say("삼베 날개 넷이 바람을 받아 삐걱삐걱 돈다. 강변 풍력 발전기가 이랬지. 바람 부는 날이면 곡식이 저절로 가루가 된다.", "good")

    def pc_ground(self, s):
        """mill._step_mill: 한 되 찧었을 때 (주인 기록)."""
        if s.kind != PUNGCHA:
            return
        o = self.people.get(s.owner)
        if o:
            o.pc_flour = getattr(o, "pc_flour", 0) + 1
