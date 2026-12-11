"""바람 발전기 (삼백쉰여덟째 장 "바람 발전기").

- 발명(invent): 바람 발전기(구리 3 + 쇠 2 + 대나무 4 + 장작 3 + 끈 2, 돌도끼; Struct "바람 발전기", place "windgen"):
  키 큰 장대 꼭대기에 대나무 날개 셋, 굴대에 구리 줄과 쇠 자석. 강가가 아니어도, 강이 얼어도 바람만 불면 돈다.
- 바람 세기(wg_wind): 날씨와 철에 따라 다르다. 맑으면 B["wg.clear"], 흐리면 B["wg.cloudy"], 비 B["wg.rain"], 폭풍 B["wg.storm"],
  겨울엔 B["wg.winter"]배. 바람이 B["wg.min"]보다 약하면(잔잔한 맑은 날) 멈춘다. 돌면 짐 inv "돈다" = 1.
- 도는 동안 물레 발전기처럼 전지를 채우고(바람 세기만큼 빨리, B["dyn.secs"]초 기준), 전기 길(전봇대)의 뿌리가 된다
  (baljeon.dyn_running → wg_running, dyn_take 도 된다). 물레 발전기가 얼어붙는 겨울에도 전기를 이어 준다.
- 기록: wg_built, wg_cells(꺼낸 전지는 dyn_cells에도 센다).
"""
from ..config import B

WIND = "바람 발전기"


class BaramSystem:
    def wg_built(self, p, name):
        if name != WIND:
            return
        p.wg_built = getattr(p, "wg_built", 0) + 1
        if p.wg_built <= 1 and not p.bot:
            p.say("장대 꼭대기에 대나무 날개 셋을 달았다. 바람이 불자 휘잉- 돌며 구리 줄이 운다. 강이 얼어도 바람은 분다!", "good")

    def wg_wind(self):
        """지금 바람 세기 (배율)"""
        w = {"clear": B["wg.clear"], "cloudy": B["wg.cloudy"], "rain": B["wg.rain"], "storm": B["wg.storm"]}.get(self.weather, B["wg.cloudy"])
        if self.season == "겨울":
            w *= B["wg.winter"]
        return w

    def wg_running(self, s):
        return s.kind == WIND and self.wg_wind() >= B["wg.min"]

    def wg_rate(self, s):
        """baljeon._step_baljeon: 전지 채우는 빠르기"""
        return self.wg_wind() if s.kind == WIND else 1.0

    def wg_mark(self, s, on):
        if bool(s.inv.get("돈다")) != on:
            if on:
                s.inv["돈다"] = 1
            else:
                s.inv.pop("돈다", None)
            self.structs_changed = True
