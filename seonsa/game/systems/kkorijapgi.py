"""꼬리잡기 (육백예순아홉째 장 "꼬리잡기").

- 곁(B["kkj.gather"]m)에 아는 이웃(봇)이 B["kkj.need"]명 넘게 모이면 꼬리잡기를 한다 (kkj_start, 하루 B["kkj.max"]판).
  이웃들이 내 허리를 잡고 한 줄이 되고, 나는 머리다. 맞은편 줄(마을 아이들)은 내 곁 B["kkj.r"]m 둘레를 빙빙 돈다.
- 맞은편 줄 맨 끝(꼬리, 빨간 수건)에 B["kkj.catch"]m 안으로 닿으면 잡았다(이김): 기쁨, 줄 이웃마다 정, 외로움 −B["kkj.ease"].
- 꼬리는 평소 걸음보다 느리게(B["kkj.speed"]m/초) 돌다가, 내가 B["kkj.near"]m 안으로 오면 B["kkj.dodge"]m/초로 내뺀다.
  가끔(crc32) 휙 방향을 바꾼다 → 쫓기만 하지 말고 앞질러 길목을 막아야 한다.
- 뛰면 허리 잡은 줄이 끊어진다(짐). B["kkj.secs"]초 안에 못 잡아도 진다(그래도 같이 뛰어 놀아 외로움이 조금 덜하다).
- 맞은편 줄은 그림으로만 있는 아이들이다(봇을 움직이지 않는다). p.kkj 는 저장하지 않는다.
- 기록: kkj_games, kkj_wins.
"""
import math
import zlib

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist


class KkorijapgiSystem:
    COMMANDS = {"kkj_start": ("_cmd_kkj_start", True)}

    def _kkj_mates(self, p):
        out = []
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["kkj.gather"]:
                out.append(o)
        return out

    def kkj_tail(self, g):
        a = g["a"]
        return g["cx"] + math.cos(a) * B["kkj.r"], g["cy"] + math.sin(a) * B["kkj.r"]

    def _cmd_kkj_start(self, p, msg):
        if getattr(p, "kkj", None):
            return p.say("벌써 꼬리잡기 하는 중이다! 저 빨간 수건 꼬리를 잡자.") or True
        if self.t % CYCLE >= DAY_LEN:
            return p.say("밤엔 어두워서 꼬리잡기 못 한다.") or True
        if getattr(p, "kkj_day", None) == self.day_no and getattr(p, "kkj_today", 0) >= int(B["kkj.max"]):
            return p.say("오늘은 실컷 놀았다. 다리가 후들거린다.") or True
        mates = self._kkj_mates(p)
        if len(mates) < int(B["kkj.need"]):
            return p.say(f"꼬리잡기는 여럿이 해야 한다. 아는 이웃 {int(B['kkj.need'])}명은 곁에 있어야지.") or True
        if getattr(p, "kkj_day", None) != self.day_no:
            p.kkj_day, p.kkj_today = self.day_no, 0
        p.kkj_today += 1
        p.kkj_games = getattr(p, "kkj_games", 0) + 1
        h = zlib.crc32(f"kkj:{p.id}:{p.kkj_games}".encode())
        a0 = (h % 628) / 100.0
        p.kkj = {"cx": p.x, "cy": p.y, "a": a0 + math.pi, "w": 1 if h & 1 else -1, "t0": self.t,
                 "flip": self.t + 3 + (h >> 8) % 4, "mates": [o.id for o in mates[:4]], "n": p.kkj_games}
        p.say("\"꼬리잡기 하자!\" 이웃들이 내 허리를 줄줄이 잡았다. 저쪽 줄 맨 끝 빨간 수건을 잡아라! 뛰면 줄이 끊어진다.", "good")
        for o in mates[:4]:
            o.say("좋아, 꽉 잡았어! 가자!")
        return True

    def _kkj_end(self, p, won, why):
        g = p.kkj
        p.kkj = None
        p.kkj_result = (1 if won else 0, self.t)
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["kkj.ease"] if won else B["kkj.ease"] * 0.4)
        if won:
            p.kkj_wins = getattr(p, "kkj_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["kkj.joy"])
            p.say("잡았다! 빨간 수건 꼬리를 덥석! 다들 숨을 헐떡이며 깔깔 웃는다. 어릴 적 운동장 같다.", "good")
            if p.kkj_wins == 1:
                self.chr_add(f"{p.name}이(가) 이웃들과 꼬리잡기를 해서 꼬리를 잡았다")
        else:
            p.say(why)
        for oid in g["mates"]:
            o = self.people.get(oid)
            if o and o.alive and o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (1 if won else 0)
                o.say("우리가 이겼다!" if won else "아이고, 다음엔 꼭 잡자!")

    def _step_kkori(self, dt):
        for p in self.people.values():
            g = getattr(p, "kkj", None)
            if not g:
                continue
            if not p.alive or not p.active:
                p.kkj = None
                continue
            if getattr(p, "run", False) and abs(getattr(p, "mx", 0.0)) + abs(getattr(p, "my", 0.0)) > 0.01:
                self._kkj_end(p, False, "냅다 뛰었더니 허리 잡은 손이 툭 풀려 줄이 끊어졌다! 우리 줄이 졌다. 다음엔 걸음을 맞추자.")
                continue
            tx, ty = self.kkj_tail(g)
            d = dist(tx, ty, p.x, p.y)
            if d <= B["kkj.catch"]:
                self._kkj_end(p, True, "")
                continue
            if self.t - g["t0"] > B["kkj.secs"]:
                self._kkj_end(p, False, "꼬리가 약 올리며 이리저리 달아나 끝내 못 잡았다. 그래도 실컷 뛰었다.")
                continue
            if self.t >= g["flip"]:
                h = zlib.crc32(f"kkjf:{g['n']}:{int(g['flip'] * 10)}".encode())
                g["w"] = -g["w"]
                g["flip"] = self.t + 3 + (h % 50) / 10.0
            v = B["kkj.dodge"] if d < B["kkj.near"] else B["kkj.speed"]
            g["a"] += g["w"] * v / B["kkj.r"] * dt

    def kkj_view(self, p):
        """[가운데 x, y, 꼬리 각, 돌 방향, 남은 초, 결과(-2 할 수 있음, -1 하는 중, 0 짐, 1 이김), 곁 이웃 수, 오늘 남은 판]."""
        if p.bot:
            return None
        left = int(B["kkj.max"]) - (getattr(p, "kkj_today", 0) if getattr(p, "kkj_day", None) == self.day_no else 0)
        g = getattr(p, "kkj", None)
        if g:
            return [round(g["cx"], 1), round(g["cy"], 1), round(g["a"], 3), g["w"],
                    round(max(0.0, B["kkj.secs"] - (self.t - g["t0"])), 1), -1, len(g["mates"]), left]
        res = getattr(p, "kkj_result", None)
        if res and self.t - res[1] < 4.0:
            return [None, None, 0, 0, 0, res[0], 0, left]
        n = sum(1 for o in self.people.values() if o is not p and o.bot and o.alive and o.active and o.id in p.known
                and abs(o.x - p.x) <= B["kkj.gather"] and abs(o.y - p.y) <= B["kkj.gather"])
        if n < int(B["kkj.need"]):
            return None
        return [None, None, 0, 0, 0, -2, n, left]
