"""여우야 여우야 뭐하니 (육백일흔두째 장 "여우야 여우야").

- 곁(B["yuy.gather"]m)에 아는 이웃(봇)이 B["yuy.need"]명 넘게 모이면 놀이를 한다 (yuy_start, 하루 B["yuy.max"]판, 낮).
  내 앞 B["yuy.dist"]m 에 술래 여우(그림으로만 있는 아이)가 쪼그려 앉는다. 나와 이웃들은 아이들.
- 아이들이 "여우야 여우야 뭐하니?" 하고 물으면 여우가 대꾸한다(잠잔다·세수한다·밥 먹는다…). 두세 번 묻고 나면
  "죽었니 살았니?" —
  · "죽었다!": B["yuy.still"]초 동안 꼼짝 말아야 한다. 움직이면(B["yuy.move"]m 넘게) 여우가 "움직였다!" 하고 잡는다(짐).
    버티면 다음 판으로 (세 번째 판엔 반드시 "살았다").
  · "살았다!": 여우가 B["yuy.fox"]m/초로 쫓아온다. 걸음(3.6m/초)으론 잡힌다 — 뛰어서 B["yuy.safe"]m 넘게 달아나거나
    B["yuy.chase"]초를 버티면 이긴다. B["yuy.catch"]m 안으로 잡히면 진다.
- 이기면 기쁨, 이웃마다 정, 외로움 −B["yuy.ease"]. 져도 같이 깔깔 웃어 외로움이 조금 덜하다.
- p.yuy 는 저장하지 않는다. 기록: yuy_games, yuy_wins.
"""
import math
import zlib

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist

DOING = (("잠잔다!", "잠꾸러기!"), ("세수한다!", "멋쟁이!"), ("밥 먹는다!", "무슨 반찬? — 개구리 반찬!"),
         ("옷 입는다!", "무슨 옷? — 꼬까옷!"), ("머리 빗는다!", "멋쟁이!"))


class YeouyaSystem:
    COMMANDS = {"yuy_start": ("_cmd_yuy_start", True)}

    def _yuy_mates(self, p):
        out = []
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["yuy.gather"]:
                out.append(o)
        return out

    def _yuy_h(self, g, tag):
        return zlib.crc32(f"yuy:{g['n']}:{g['round']}:{tag}".encode())

    def _yuy_left(self, p):
        return int(B["yuy.max"]) - (getattr(p, "yuy_today", 0) if getattr(p, "yuy_day", None) == self.day_no else 0)

    def _cmd_yuy_start(self, p, msg):
        if getattr(p, "yuy", None):
            return p.say("벌써 놀고 있다! 여우 말을 잘 들어라.") or True
        if self.t % CYCLE >= DAY_LEN:
            return p.say("밤엔 진짜 여우가 나온다. 낮에 놀자.") or True
        if self._yuy_left(p) <= 0:
            return p.say("오늘은 실컷 놀았다. 목이 다 쉬었다.") or True
        mates = self._yuy_mates(p)
        if len(mates) < int(B["yuy.need"]):
            return p.say(f"여우 놀이는 여럿이 해야 한다. 아는 이웃 {int(B['yuy.need'])}명은 곁에 있어야지.") or True
        if getattr(p, "yuy_day", None) != self.day_no:
            p.yuy_day, p.yuy_today = self.day_no, 0
        p.yuy_today += 1
        p.yuy_games = getattr(p, "yuy_games", 0) + 1
        a = (zlib.crc32(f"yuya:{p.id}:{p.yuy_games}".encode()) % 628) / 100.0
        d = B["yuy.dist"]
        p.yuy = {"fx": p.x + math.cos(a) * d, "fy": p.y + math.sin(a) * d, "n": p.yuy_games, "round": 1,
                 "stage": 0, "lines": 2, "next": self.t + 1.0, "until": 0.0, "px": p.x, "py": p.y,
                 "mates": [o.id for o in mates[:4]]}
        p.say("\"여우 놀이 하자!\" 여우가 저만치 쪼그려 앉았다. 여우 말을 잘 들어라. 죽었다면 꼼짝 말고, 살았다면 냅다 뛰어!", "good")
        return True

    def _yuy_mate_say(self, p, g, line):
        for oid in g["mates"][:2]:
            o = self.people.get(oid)
            if o and o.alive:
                o.say(line)

    def _yuy_end(self, p, won, why):
        g = p.yuy
        p.yuy = None
        p.yuy_result = (1 if won else 0, self.t, round(g["fx"], 1), round(g["fy"], 1))
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["yuy.ease"] if won else B["yuy.ease"] * 0.4)
        if won:
            p.yuy_wins = getattr(p, "yuy_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["yuy.joy"])
            if p.yuy_wins == 1:
                self.chr_add(f"{p.name}이(가) 이웃들과 여우 놀이를 하다 여우를 따돌렸다")
        p.say(why, "good" if won else "")
        for oid in g["mates"]:
            o = self.people.get(oid)
            if o and o.alive and o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (1 if won else 0)
        self._yuy_mate_say(p, g, "하하하, 또 하자!" if won else "깔깔깔, 잡혔다 잡혔어!")

    def _step_yeouya(self, dt):
        for p in self.people.values():
            g = getattr(p, "yuy", None)
            if not g:
                continue
            if not p.alive or not p.active:
                p.yuy = None
                continue
            st = g["stage"]
            if st == 0:   # 묻고 대꾸하기
                if self.t < g["next"]:
                    continue
                if g["lines"] > 0:
                    a, b = DOING[self._yuy_h(g, f"l{g['lines']}") % len(DOING)]
                    self._yuy_mate_say(p, g, "여우야 여우야 뭐하니?")
                    p.say(f"여우: \"{a}\" — 아이들: \"{b}\"")
                    g["lines"] -= 1
                    g["next"] = self.t + B["yuy.beat"]
                    continue
                self._yuy_mate_say(p, g, "죽었니 살았니?")
                dead = g["round"] < 3 and self._yuy_h(g, "dead") % 100 < B["yuy.dead"] * 100
                g["px"], g["py"] = p.x, p.y
                if dead:
                    g["stage"], g["until"] = 1, self.t + B["yuy.still"]
                    p.say("여우: \"죽었다!\" — 꼼짝 마! 숨도 참아!", "warn")
                else:
                    g["stage"], g["until"] = 2, self.t + B["yuy.chase"]
                    p.say("여우: \"살았다!!\" — 여우가 벌떡 일어나 쫓아온다! 뛰어!", "warn")
                continue
            if st == 1:   # 죽었다: 꼼짝 말기
                if dist(g["px"], g["py"], p.x, p.y) > B["yuy.move"]:
                    self._yuy_end(p, False, "여우: \"움직였다!\" 들켰다. 내가 다음 여우다. 하하.")
                    continue
                if self.t >= g["until"]:
                    g["round"] += 1
                    g["stage"], g["lines"], g["next"] = 0, 2 + self._yuy_h(g, "n") % 2, self.t + 1.0
                    p.say("휴, 안 들켰다. 또 묻는다…")
                continue
            # 살았다: 달아나기
            d = dist(g["fx"], g["fy"], p.x, p.y)
            if d <= B["yuy.catch"]:
                self._yuy_end(p, False, "여우가 어깨를 탁 잡았다! 걸음이 느렸다. 살았다 하면 냅다 뛰어야지.")
                continue
            if d >= B["yuy.safe"] or self.t >= g["until"]:
                self._yuy_end(p, True, "헉헉, 여우를 따돌렸다! 이웃들과 배를 잡고 웃는다. 어릴 적 골목 같다.")
                continue
            step = min(d, B["yuy.fox"] * dt)
            g["fx"] += (p.x - g["fx"]) / d * step
            g["fy"] += (p.y - g["fy"]) / d * step

    def yuy_view(self, p):
        """[여우 x, y, 단계(-2 할 수 있음, 0 묻는 중, 1 죽었다, 2 살았다, 3 끝), 남은 초, 결과(-1 하는 중, 0 짐, 1 이김), 이웃 수, 오늘 남은 판]."""
        if p.bot:
            return None
        left = self._yuy_left(p)
        g = getattr(p, "yuy", None)
        if g:
            secs = max(0.0, g["until"] - self.t) if g["stage"] else 0.0
            return [round(g["fx"], 2), round(g["fy"], 2), g["stage"], round(secs, 1), -1, len(g["mates"]), left]
        res = getattr(p, "yuy_result", None)
        if res and self.t - res[1] < 4.0:
            return [res[2], res[3], 3, 0, res[0], 0, left]
        n = sum(1 for o in self.people.values() if o is not p and o.bot and o.alive and o.active and o.id in p.known
                and abs(o.x - p.x) <= B["yuy.gather"] and abs(o.y - p.y) <= B["yuy.gather"])
        if n < int(B["yuy.need"]):
            return None
        return [None, None, -2, 0, -1, n, left]
