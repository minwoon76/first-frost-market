"""털장갑 (백마흔넷째 장 "털장갑").

- **털장갑**(가죽 1, 깃털 2, 뼈바늘)을 끼면 겨울에 손이 곱지 않는다:
  겨울엔 채집·장작 패기·만들기가 B["glove.speed"]배 시간에 끝난다 (glove_speed), 추위도 B["glove.cold"]배 (weather_cold).
- 기록: glove_secs(장갑 덕에 줄인 초).
"""
from ..config import B

GLOVE = "털장갑"


class JanggapSystem:
    COMMANDS = {}

    def glove_speed(self, p, dur=None):
        if self.season != "겨울" or not p.has(GLOVE):
            return 1.0
        if dur:
            p.glove_secs = getattr(p, "glove_secs", 0.0) + dur * (1 - B["glove.speed"])
        return B["glove.speed"]

    def glove_cold(self, p):
        return B["glove.cold"] if p.has(GLOVE) else 1.0
