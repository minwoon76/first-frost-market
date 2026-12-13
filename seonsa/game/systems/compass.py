"""지남철 (백스무째 장 "지남철").

- 바위·돌을 줍다 보면 B["compass.find"] 확률로 **자철석**(쇠를 끌어당기는 검은 돌)을 얻는다 (gathering → jachul_find).
  주머니 속 라이터가 딸깍 달라붙는 걸로 알아챈다.
- **지남철**(자철석 1, 나뭇가지 1, 토기 1): 자철석에 문지른 가는 가지를 물 담은 토기에 띄우면 늘 남북을 가리킨다.
- 황사가 끼거나 겨울 눈보라(겨울 눈 오는 날)에는 앞이 안 보여 길을 잃는다: 걸음이 B["compass.lost"]배.
  지남철이 있으면 헤매지 않는다 (compass_speed). 화면에서도 지남철이 있어야 먼 불·집 쪽이 보인다 (클라이언트).
- 기록: jachul_found, compass_walk(지남철 덕에 헤매지 않고 걸은 m).
"""
from ..config import B

JACHUL = "자철석"
COMPASS = "지남철"


class CompassSystem:
    COMMANDS = {}

    def whiteout(self):
        return self.dusty() or self.foggy() or (self.season == "겨울" and getattr(self, "weather", None) in ("rain", "storm"))

    def jachul_find(self, p, r):
        if r.kind != "stone" or self.rng.random() >= B["compass.find"]:
            return
        if p.add(JACHUL, 1) > 0:
            p.jachul_found = getattr(p, "jachul_found", 0) + 1
            p.out.append({"k": "got", "m": f"+{JACHUL}", "item": JACHUL})
            if not p.bot and p.jachul_found <= 2:
                p.say("딸깍! 주머니 속 라이터가 검은 돌에 달라붙었다. 쇠를 끄는 자철석이다! 가지를 문질러 물에 띄우면 방향을 안다.", "good")

    def compass_speed(self, p):
        if not self.whiteout() or self.in_shelter(p.x, p.y):
            return 1.0
        if p.has(COMPASS) or self.nyt_dir(p) or self.fog_guided(p) or self.lhs_guide(p) or (self.foggy() and not self.dusty() and not self.fog_lost(p)):   # 안개는 집·불 곁이면 길을 안다
            return 1.0
        if not p.bot and self.t - getattr(p, "lost_said", -1e9) > 180:   # 재미 시험 95: 틱마다 0.2%라 25초에 한 번꼴로 같은 말 (5분에 25번) → 3분에 한 번
            p.lost_said = self.t
            p.say("누런 먼지(눈보라)에 앞이 안 보인다. 어디가 어딘지 헤맨다... 지남철이 있으면 좋을 텐데.", "warn")
        return B["compass.lost"]

    def compass_walked(self, p, d):
        if d > 0 and p.has(COMPASS) and self.whiteout():
            p.compass_walk = getattr(p, "compass_walk", 0.0) + d
