"""야호 (이백여든한째 장 "야호").

- 두 손을 입에 모으고 "야호-!" 외친다 (명령 yaho, B["yaho.rest"]초에 한 번). 넓은 땅에서 서로를 찾는 소리다.
- B["yaho.hear"]m 안 사람은 어느 쪽 몇 m에서 들렸는지 안다 (out "yaho", 소리 자리 x·y). 주민(봇)은 곧바로 "야호-" 대답한다.
- 남의 야호를 듣고 B["yaho.answer"]초 안에 외치면 대답이 된다: 처음 외친 사람이 대답한 쪽을 알고 둘 다 기쁘다 (yaho_answers).
- 산·벼랑(지형 m·c)이 B["yaho.echo_r"]m 안에 있으면 메아리가 돌아온다: "야호- 야호- 호-" 기쁨 (yaho_echo).
- 기록: yaho_calls, yaho_replies(들은 대답), yaho_answers(내가 한 대답), yaho_echo.
"""
import math

from ..config import B
from ..terrain import dist

DIRS = ("동", "남동", "남", "남서", "서", "북서", "북", "북동")


def _side(fx, fy, tx, ty):
    a = math.degrees(math.atan2(ty - fy, tx - fx))
    return DIRS[int(((a + 22.5) % 360) // 45)]


class YahoSystem:
    COMMANDS = {"yaho": ("_cmd_yaho", True)}

    def yaho_echo_near(self, x, y):
        r = B["yaho.echo_r"]
        for k in range(16):
            a = k * math.tau / 16
            for f in (0.4, 0.7, 1.0):
                if self.cell(x + math.cos(a) * r * f, y + math.sin(a) * r * f) in ("m", "c"):
                    return True
        return False

    def _cmd_yaho(self, p, msg):
        if self.t < getattr(p, "yaho_until", 0.0):
            return p.say("목이 칼칼하다. 조금 있다가 다시 외치자.")
        p.yaho_until = self.t + B["yaho.rest"]
        p.yaho_calls = getattr(p, "yaho_calls", 0) + 1
        heard = getattr(p, "_yaho_heard", None)
        if heard and self.t - heard[1] <= B["yaho.answer"] and heard[0] in self.people and heard[0] != p.id:
            c = self.people[heard[0]]
            p._yaho_heard = None
            p.yaho_answers = getattr(p, "yaho_answers", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["yaho.joy"])
            if c.alive and c.present:
                c.yaho_replies = getattr(c, "yaho_replies", 0) + 1
                c.joy = max(getattr(c, "joy", 0.0), B["yaho.joy"])
                if not c.bot:
                    c.out.append({"k": "good", "m": f"{_side(c.x, c.y, p.x, p.y)}쪽 {round(dist(c.x, c.y, p.x, p.y), -1):.0f}m쯤에서 \"야호-!\" 대답이 왔다. {self.label_for(c, p)}이다!",
                                  "snd": "yaho", "x": p.x, "y": p.y})
        for o in self.people.values():
            if o is p or not o.alive or not o.present or o.downed:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d > B["yaho.hear"]:
                continue
            if o.bot:
                continue
            o._yaho_heard = (p.id, self.t)
            o.out.append({"k": "info", "m": f"{_side(o.x, o.y, p.x, p.y)}쪽 {round(d, -1):.0f}m쯤에서 \"야호-!\" 소리가 들린다. 대답하려면 야호를 외치자.",
                          "snd": "yaho", "x": p.x, "y": p.y})
        bots = sorted((o for o in self.people.values() if o.bot and o.alive and o.present and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["yaho.hear"]),
                      key=lambda o: dist(o.x, o.y, p.x, p.y))
        got = []
        if bots:   # 주민은 곧바로 대답한다 (가장 가까운 한 사람)
            o = bots[0]
            p.yaho_replies = getattr(p, "yaho_replies", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["yaho.joy"])
            got.append(f"{_side(p.x, p.y, o.x, o.y)}쪽 {round(dist(o.x, o.y, p.x, p.y), -1):.0f}m에서 {self.label_for(p, o)}이(가) \"야호-!\" 대답한다.")
        if self.yaho_echo_near(p.x, p.y):
            p.yaho_echo = getattr(p, "yaho_echo", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["yaho.joy"] * 0.6)
            got.append("산이 \"야호- 야호- 호-\" 메아리로 받아 준다.")
        p.say("두 손을 입에 모으고 \"야호-!\" 외쳤다. " + (" ".join(got) if got else "멀리 바람 소리만 돌아온다."), "good" if got else "info")
        return True
