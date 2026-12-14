"""물방개 (육백여든넷째 장 "물방개").

- 여름 낮 물가(강 B["mbg.river"]m·논·연못·둠벙 B["mbg.pond"]m 안)에서 물방개 잡기 (mbg_catch):
  B["mbg.time"]초 동안 가만히 물속을 들여다보다 손을 쑥 — B["mbg.chance"] 확률로 "물방개". 하루 B["mbg.tries"]번.
- 물방개 놀이 (mbg_play{k}): 물방개 + 토기(또는 물 토기)가 있으면 물 담은 토기 가장자리에 칸 넷(북·동·남·서)을 나누고
  한 칸(k)에 건다. 가운데 놓은 물방개가 이리저리 헤엄치다 가장자리 칸으로 쏙 들어간다.
  톡 두드리기 (mbg_tap, 판마다 B["mbg.taps"]번): 고른 칸 맞은편 가장자리를 톡 치면 물방개가 놀라 그쪽으로 내뺀다
  (방향이 조금 흔들린다). 언제 치느냐가 솜씨. 하루 B["mbg.max"]판.
- 고른 칸에 들어가면 이긴다: 기쁨. 곁(B["mbg.near"]m)에 아는 이웃이 구경하면 손뼉 치며 정이 붙고, 하나가 엿을 하나 준다 (하루 한 번).
- 놓아주기 (mbg_free): 물가에서 물방개를 물에 놓아준다. 고향 그리움 −B["mbg.hyang"].
- p.mbg(판)·p.mbg_catching 은 저장하지 않는다. 기록: mbg_caught, mbg_games, mbg_wins, mbg_freed.
"""
import math

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist, river_x, river_w

KEY = "물방개"
PONDS = ("논", "연못", "둠벙")
SIDES = ("북", "동", "남", "서")
ANG = (-math.pi / 2, 0.0, math.pi / 2, math.pi)   # 화면 기준: 북 = 위


class MulbanggaeSystem:
    COMMANDS = {"mbg_catch": ("_cmd_mbg_catch", True), "mbg_play": ("_cmd_mbg_play", True),
                "mbg_tap": ("_cmd_mbg_tap", True), "mbg_free": ("_cmd_mbg_free", True)}

    def mbg_water(self, p):
        if abs(p.x - river_x(p.y)) < river_w(p.y) / 2 + B["mbg.river"]:
            return True
        return any(s.kind in PONDS and dist(s.x, s.y, p.x, p.y) <= B["mbg.pond"] for s in self.structs.values())

    def _mbg_day(self):
        return self.season == "여름" and self.t % CYCLE < DAY_LEN

    def _mbg_left(self, p, key, cap):
        return int(B[cap]) - (getattr(p, key + "_n", 0) if getattr(p, key + "_d", None) == self.day_no else 0)

    def _mbg_use(self, p, key):
        if getattr(p, key + "_d", None) != self.day_no:
            setattr(p, key + "_d", self.day_no)
            setattr(p, key + "_n", 0)
        setattr(p, key + "_n", getattr(p, key + "_n", 0) + 1)

    def _mbg_bowl(self, p):
        return p.has("토기") or p.has("물 토기")

    def _cmd_mbg_catch(self, p, msg):
        if getattr(p, "mbg_catching", None):
            return True
        if not self._mbg_day():
            return p.say("물방개는 여름 낮에 물가에서 잡는다.") or True
        if not self.mbg_water(p):
            return p.say("물가로 가자. 논·연못·둠벙이나 강가 얕은 물.") or True
        if self._mbg_left(p, "mbg_c", "mbg.tries") <= 0:
            return p.say("오늘은 손이 다 불었다. 내일 또 하자.") or True
        p.mbg_catching = (self.t, p.x, p.y)
        p.mx = p.my = 0.0
        p.say("물가에 쪼그려 앉아 물속을 들여다본다. 반들반들한 까만 등이 쏙 올라왔다 내려간다… 꼼짝 말고.", "info")
        return True

    def _cmd_mbg_play(self, p, msg):
        if getattr(p, "mbg", None):
            return True
        if not p.has(KEY) or not self._mbg_bowl(p):
            return p.say("물방개 놀이엔 물방개와 물 담을 토기가 있어야 한다.") or True
        if self._mbg_left(p, "mbg_g", "mbg.max") <= 0:
            return p.say("물방개도 지쳤다. 오늘은 그만 놀자.") or True
        try:
            k = int(msg.get("k", 0)) % 4
        except (TypeError, ValueError):
            k = 0
        self._mbg_use(p, "mbg_g")
        p.mbg_games = getattr(p, "mbg_games", 0) + 1
        mates = [o.id for o in self.people.values() if o is not p and o.bot and o.alive and o.active and o.id in p.known
                 and dist(o.x, o.y, p.x, p.y) <= B["mbg.near"]]
        p.mbg = {"k": k, "x": 0.0, "y": 0.0, "a": self.rng.random() * 6.283, "taps": int(B["mbg.taps"]), "dash": 0.0,
                 "end": None, "res": None, "mates": mates[:3], "trail": []}
        p.say(f"토기에 물을 붓고 가장자리를 네 칸으로 나눴다. {SIDES[k]}쪽 칸에 건다! 물방개를 가운데 살짝 놓았다.", "good")
        return True

    def _cmd_mbg_tap(self, p, msg):
        g = getattr(p, "mbg", None)
        if not g or g["end"] is not None or g["taps"] <= 0:
            return True
        g["taps"] -= 1
        g["a"] = ANG[g["k"]] + (self.rng.random() - 0.5) * 2 * B["mbg.wobble"]
        g["dash"] = B["mbg.dash"]
        p.say(f"맞은편 가장자리를 톡! 물방개가 화들짝 내뺀다. (남은 톡 {g['taps']})", "info")
        return True

    def _cmd_mbg_free(self, p, msg):
        if getattr(p, "mbg", None) or not p.has(KEY):
            return True
        if not self.mbg_water(p):
            return p.say("물가에 가서 놓아주자.") or True
        p.take(KEY, 1)
        p.mbg_freed = getattr(p, "mbg_freed", 0) + 1
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["mbg.hyang"])
        p.say("손바닥을 물에 담그자 물방개가 뒷다리를 노처럼 저어 쏜살같이 물풀 사이로 사라졌다. 잘 가라.", "good")
        return True

    def _mbg_finish(self, p, g):
        win = g["res"] == g["k"]
        p.mbg_result = (1 if win else 0, self.t, g["res"], g["k"])
        p.mbg = None
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["mbg.ease"] * (1.0 if win else 0.4))
        mates = [self.people.get(i) for i in g["mates"]]
        mates = [o for o in mates if o and o.alive and o.bot]
        if not win:
            p.say(f"물방개가 {SIDES[g['res']]}쪽 칸으로 쏙 들어갔다. 아깝다! {SIDES[g['k']]}쪽이었는데.", "")
            if mates:
                mates[0].say("하하, 물방개 마음은 아무도 몰라!")
            return
        p.mbg_wins = getattr(p, "mbg_wins", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["mbg.joy"])
        p.say(f"물방개가 {SIDES[g['k']]}쪽 칸으로 쏙! 맞혔다!", "good")
        if p.mbg_wins == 1:
            self.chr_add(f"{p.name}이(가) 토기 물에 물방개를 띄워 칸 맞히기 놀이를 했다")
        for o in mates:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        if mates and getattr(p, "mbg_yeot_day", None) != self.day_no:
            p.mbg_yeot_day = self.day_no
            p.add("엿", 1)
            mates[0].say("와아, 맞혔다! 옜다, 엿 하나 먹어라.")

    def _step_mulbanggae(self, dt):
        for p in self.people.values():
            c = getattr(p, "mbg_catching", None)
            if c:
                if not p.alive or not p.active or dist(c[1], c[2], p.x, p.y) > 0.4:
                    p.mbg_catching = None
                    if p.alive and p.active:
                        p.say("움직이는 바람에 물방개가 물풀 속으로 쏙 숨었다.", "warn")
                elif self.t - c[0] >= B["mbg.time"]:
                    p.mbg_catching = None
                    self._mbg_use(p, "mbg_c")
                    if self.rng.random() < B["mbg.chance"]:
                        p.add(KEY, 1)
                        p.mbg_caught = getattr(p, "mbg_caught", 0) + 1
                        p.say("손을 쑥 — 잡았다! 반들반들 까만 등, 노란 테두리. 손바닥에서 뒷다리를 버둥버둥. 물방개다!", "good")
                    else:
                        p.say("손을 쑥 — 미끄덩, 놓쳤다. 물방개는 노 젓듯 쏜살같이 달아났다.", "")
            g = getattr(p, "mbg", None)
            if not g:
                continue
            if not p.alive or not p.active:
                p.mbg = None
                continue
            if g["end"] is not None:
                if self.t >= g["end"]:
                    self._mbg_finish(p, g)
                continue
            g["a"] += (self.rng.random() - 0.5) * 2 * B["mbg.turn"] * dt
            sp = B["mbg.speed"] * (2.2 if g["dash"] > 0 else 1.0)
            g["dash"] = max(0.0, g["dash"] - dt)
            g["x"] += math.cos(g["a"]) * sp * dt
            g["y"] += math.sin(g["a"]) * sp * dt
            r = math.hypot(g["x"], g["y"])
            if r >= 1.0:
                ang = math.atan2(g["y"], g["x"])
                g["res"] = min(range(4), key=lambda i: abs(math.atan2(math.sin(ang - ANG[i]), math.cos(ang - ANG[i]))))
                g["x"], g["y"] = g["x"] / r, g["y"] / r
                g["end"] = self.t + 1.2

    def mbg_view(self, p):
        """[잡기(0 못, 1 할 수 있음, 2 잡는 중), 잡는 중 남은 초, 물방개 수, 놀 수 있나, 판([내 칸, x, y, 남은 톡, 들어간 칸 또는 -1]) 또는 None,
        결과([맞힘 1/0, 들어간 칸, 내 칸]) 또는 None, 물가인가, 물가 자리([x, y]) 또는 None]."""
        if p.bot:
            return None
        n = p.inv.get(KEY, 0) if hasattr(p, "inv") else 0
        g = getattr(p, "mbg", None)
        res = getattr(p, "mbg_result", None)
        res = [res[0], res[2], res[3]] if res and self.t - res[1] < 4.0 else None
        day = self._mbg_day()
        if not day and not g and not res and not n:
            return None
        water = self.mbg_water(p) if day or n else False
        c = getattr(p, "mbg_catching", None)
        catch = 2 if c else (1 if day and water and self._mbg_left(p, "mbg_c", "mbg.tries") > 0 else 0)
        left = round(max(0.0, B["mbg.time"] - (self.t - c[0])), 1) if c else 0
        play = 1 if n and not g and self._mbg_bowl(p) and self._mbg_left(p, "mbg_g", "mbg.max") > 0 else 0
        gv = [g["k"], round(g["x"], 3), round(g["y"], 3), g["taps"], -1 if g["res"] is None else g["res"]] if g else None
        to = None
        if day and not water and not n and not g:
            to = self._mbg_to(p)
            if not to:
                return None
        elif not (catch or n or g or res):
            return None
        return [catch, left, n, play, gv, res, 1 if water else 0, to]

    def _mbg_to(self, p):
        """가장 가까운 물가 자리 (B["mbg.show"]m 안)."""
        best = None
        rx, rw = river_x(p.y), river_w(p.y) / 2 + B["mbg.river"] * 0.5
        for x in (rx - rw, rx + rw):
            d = abs(x - p.x)
            if d <= B["mbg.show"] and (best is None or d < best[0]):
                best = (d, [round(x, 1), round(p.y, 1)])
        for s in self.structs.values():
            if s.kind in PONDS:
                d = dist(s.x, s.y, p.x, p.y)
                if d <= B["mbg.show"] and (best is None or d < best[0]):
                    best = (d, [round(s.x, 1), round(s.y + 2.0, 1)])
        return best[1] if best else None
