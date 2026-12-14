"""얼음땡 (육백일흔여덟째 장 "얼음땡").

- 곁(B["ltt.gather"]m)에 아는 이웃(봇)이 B["ltt.need"]명 넘게 모이면 낮에 얼음땡을 한다 (ltt_start, 하루 B["ltt.max"]판).
  B["ltt.dist"]m 밖에 술래 아이(B["ltt.count"]초 동안 눈 감고 열을 센다), 곁엔 같은 편 아이 하나 (둘 다 그림으로만 있는 아이). B["ltt.len"]초를 버티면 이긴다.
- 술래는 B["ltt.speed"]m/초로 쫓아온다. 걸음으론 잡힌다. 뛰어 달아나도 되지만 숨이 찬다.
- "얼음!" (ltt_ice): 그 자리에 굳으면 술래가 못 잡는다. 판마다 B["ltt.ices"]번. B["ltt.freeze"]초 지나면 이웃이 달려와
  "땡!" 하고 풀어 준다. 얼음인데 움직이면(B["ltt.move"]m) 반칙 — 진다. 풀린 뒤 B["ltt.cool"]초는 다시 못 얼린다.
- 내가 얼음이면 술래는 같은 편 아이를 쫓아 얼려 버린다. 얼어붙은 아이 곁(B["ltt.touch"]m)에서 "땡!" (ltt_ttaeng) 하면
  풀어 준다 → 이기면 덤 기쁨·정 (ltt_saves).
- B["ltt.catch"]m 안으로 잡히면 진다 (이제 내가 술래). 져도 같이 깔깔 웃어 외로움이 조금 덜하다.
- p.ltt 는 저장하지 않는다. 기록: ltt_games, ltt_wins, ltt_saves.
"""
import math
import zlib

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist


class EoreumttaengSystem:
    COMMANDS = {"ltt_start": ("_cmd_ltt_start", True), "ltt_ice": ("_cmd_ltt_ice", True), "ltt_ttaeng": ("_cmd_ltt_ttaeng", True)}

    def _ltt_mates(self, p):
        return [o for o in self.people.values() if o is not p and o.bot and o.alive and o.active and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["ltt.gather"]]

    def _ltt_left(self, p):
        return int(B["ltt.max"]) - (getattr(p, "ltt_today", 0) if getattr(p, "ltt_day", None) == self.day_no else 0)

    def _cmd_ltt_start(self, p, msg):
        if getattr(p, "ltt", None):
            return p.say("벌써 하고 있다! 술래를 봐라.") or True
        if self.t % CYCLE >= DAY_LEN:
            return p.say("밤엔 못 논다. 낮에 하자.") or True
        if self._ltt_left(p) <= 0:
            return p.say("오늘은 실컷 뛰었다. 다리가 후들후들하다.") or True
        mates = self._ltt_mates(p)
        if len(mates) < int(B["ltt.need"]):
            return p.say(f"얼음땡은 여럿이 해야 한다. 아는 이웃 {int(B['ltt.need'])}명은 곁에 있어야지.") or True
        if getattr(p, "ltt_day", None) != self.day_no:
            p.ltt_day, p.ltt_today = self.day_no, 0
        p.ltt_today += 1
        p.ltt_games = getattr(p, "ltt_games", 0) + 1
        a = (zlib.crc32(f"ltt:{p.id}:{p.ltt_games}".encode()) % 628) / 100.0
        d = B["ltt.dist"]
        p.ltt = {"sx": p.x + math.cos(a) * d, "sy": p.y + math.sin(a) * d, "cx": p.x, "cy": p.y, "fa": a + math.pi,
                 "fx": p.x - math.cos(a) * 4, "fy": p.y - math.sin(a) * 4, "ff": False, "ices": int(B["ltt.ices"]),
                 "frozen": 0.0, "cool": 0.0, "px": p.x, "py": p.y, "until": self.t + B["ltt.len"] + B["ltt.count"], "go": self.t + B["ltt.count"], "saved": 0,
                 "mates": [o.id for o in mates[:4]]}
        p.say(f"\"얼음땡 하자! 내가 술래!\" 술래가 열을 센다. 잡힐 것 같으면 \"얼음!\" — {int(B['ltt.len'])}초 버티면 우리 편 이긴다!", "good")
        return True

    def _cmd_ltt_ice(self, p, msg):
        g = getattr(p, "ltt", None)
        if not g:
            return True
        if self.t < g["frozen"]:
            return True
        if g["ices"] <= 0:
            return p.say("얼음은 다 썼다! 이제 뛰어!") or True
        if self.t < g["cool"]:
            return p.say("방금 풀렸다. 조금 있다 얼 수 있다 — 뛰어!") or True
        g["ices"] -= 1
        g["frozen"] = self.t + B["ltt.freeze"]
        g["px"], g["py"] = p.x, p.y
        p.mx = p.my = 0.0
        p.say(f"\"얼음!\" 두 팔을 X로 꼭 모으고 굳었다. 꼼짝 마! (남은 얼음 {g['ices']})", "warn")
        return True

    def _cmd_ltt_ttaeng(self, p, msg):
        g = getattr(p, "ltt", None)
        if not g or not g["ff"]:
            return True
        if self.t < g["frozen"]:
            return p.say("나도 얼음이라 못 움직인다.") or True
        if dist(g["fx"], g["fy"], p.x, p.y) > B["ltt.touch"]:
            return p.say("얼어붙은 친구 곁으로 가서 땡! 하자.") or True
        g["ff"] = False
        g["saved"] += 1
        p.say("\"땡!\" 친구 어깨를 탁 치자 얼음이 풀려 깔깔대며 달아난다.", "good")
        return True

    def _ltt_end(self, p, won, why):
        g = p.ltt
        p.ltt = None
        p.ltt_result = (1 if won else 0, self.t, round(g["sx"], 1), round(g["sy"], 1))
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["ltt.ease"] if won else B["ltt.ease"] * 0.4)
        bonus = 1 if won and g["saved"] else 0
        if won:
            p.ltt_wins = getattr(p, "ltt_wins", 0) + 1
            p.ltt_saves = getattr(p, "ltt_saves", 0) + g["saved"]
            p.joy = max(getattr(p, "joy", 0.0), B["ltt.joy"] * (1.5 if bonus else 1.0))
            if p.ltt_wins == 1:
                self.chr_add(f"{p.name}이(가) 이웃들과 얼음땡을 하다 술래를 따돌렸다")
        p.say(why + (" 얼어붙은 친구까지 땡! 해서 살렸다." if bonus else ""), "good" if won else "")
        for oid in g["mates"]:
            o = self.people.get(oid)
            if o and o.alive and o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (1 if won else 0) + bonus
        o = self.people.get(g["mates"][0]) if g["mates"] else None
        if o and o.alive:
            o.say("하하하, 또 하자!" if won else "깔깔, 잡혔다! 이제 네가 술래야!")

    def _step_eoreumttaeng(self, dt):
        for p in self.people.values():
            g = getattr(p, "ltt", None)
            if not g:
                continue
            if not p.alive or not p.active:
                p.ltt = None
                continue
            if self.t >= g["until"]:
                self._ltt_end(p, True, "\"그만!\" 술래가 끝내 아무도 못 잡았다. 우리 편이 이겼다! 헉헉, 어릴 적 골목 같다.")
                continue
            sp = B["ltt.speed"] * dt if self.t >= g["go"] else 0.0   # 술래가 눈 감고 열을 세는 동안은 안 쫓는다
            frozen = self.t < g["frozen"]
            if g["frozen"] and not frozen:   # 이웃이 와서 땡
                g["frozen"], g["cool"] = 0.0, self.t + B["ltt.cool"]
                o = self.people.get(g["mates"][0]) if g["mates"] else None
                p.say(f"{o.name if o else '이웃'}이(가) 달려와 \"땡!\" — 풀렸다. 뛰어!", "info")
            if not g["ff"]:   # 같은 편 아이는 둘레를 맴돈다
                g["fa"] += dt * 0.5
                g["fx"] += (g["cx"] + math.cos(g["fa"]) * 5 - g["fx"]) * min(1.0, dt * 2)
                g["fy"] += (g["cy"] + math.sin(g["fa"]) * 5 - g["fy"]) * min(1.0, dt * 2)
            if frozen:
                if dist(g["px"], g["py"], p.x, p.y) > B["ltt.move"]:
                    self._ltt_end(p, False, "얼음인데 움직였다! 반칙이다. 술래가 \"너 잡았다!\" 이제 내가 술래다.")
                    continue
                tx, ty = (g["fx"], g["fy"]) if not g["ff"] else (p.x + 2.5, p.y)
            else:
                tx, ty = p.x, p.y
            d = dist(g["sx"], g["sy"], tx, ty)
            if d > 0.01:
                k = min(d, sp) / d
                g["sx"] += (tx - g["sx"]) * k
                g["sy"] += (ty - g["sy"]) * k
            if not g["ff"] and dist(g["sx"], g["sy"], g["fx"], g["fy"]) <= B["ltt.catch"]:
                g["ff"] = True
                p.say("같은 편 아이가 술래에게 몰려 \"얼음!\" 굳어 버렸다. 곁에 가서 땡! 해 주자.", "warn")
            if not frozen and dist(g["sx"], g["sy"], p.x, p.y) <= B["ltt.catch"]:
                self._ltt_end(p, False, "술래가 등을 탁 쳤다! 잡혔다. 얼음! 을 했어야지. 이제 내가 술래다.")

    def ltt_view(self, p):
        """[단계(-2 할 수 있음, 1 하는 중, 3 끝), 술래 x, y, 친구 x, y, 친구 얼음, 내 얼음 남은 초, 남은 얼음, 남은 초, 결과(-1/0/1), 이웃 수, 오늘 남은 판]."""
        if p.bot:
            return None
        left = self._ltt_left(p)
        g = getattr(p, "ltt", None)
        if g:
            return [1, round(g["sx"], 2), round(g["sy"], 2), round(g["fx"], 2), round(g["fy"], 2), 1 if g["ff"] else 0,
                    round(max(0.0, g["frozen"] - self.t), 1), g["ices"], round(g["until"] - self.t, 1), -1, len(g["mates"]), left]
        res = getattr(p, "ltt_result", None)
        if res and self.t - res[1] < 4.0:
            return [3, res[2], res[3], None, None, 0, 0, 0, 0, res[0], 0, left]
        if self.t % CYCLE >= DAY_LEN:
            return None
        n = sum(1 for o in self.people.values() if o is not p and o.bot and o.alive and o.active and o.id in p.known
                and abs(o.x - p.x) <= B["ltt.gather"] and abs(o.y - p.y) <= B["ltt.gather"])
        if n < int(B["ltt.need"]):
            return None
        return [-2, None, None, None, None, 0, 0, 0, 0, -1, n, left]
