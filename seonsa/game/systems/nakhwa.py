"""낙화놀이 (칠백열한째 장 "낙화놀이").

- 낙화봉 (레시피: 한지 1, 숯 1, 끈 1 → 4개): 한지에 숯가루를 싸서 꼬아 만든 불꽃 주머니.
- 걸기 (nkh_hang): 강가(물가 B["nkh.bank"]m 안)에서 낙화봉 B["nkh.need"]개를 긴 줄에 줄줄이 매단다 → 내 낙화 줄 (self.nkh_lines, 하룻밤 것).
  겨울엔 안 한다(강바람에 언다).
- 불 붙이기 (nkh_light): 해 질 녘~밤(어둠 ≥ B["nkh.dark"]), 횃불이나 라이터로. 비가 오면 안 붙는다.
  B["nkh.time"]초 동안 숯가루 불꽃이 꽃잎처럼 강물 위로 떨어진다 — 낙화(落火).
  · 그동안 곁(B["nkh.watch"]m)의 사람은 넋 놓고 본다: 기쁨, 외로움 덜기 (사람마다 줄마다 한 번).
  · 곁(B["nkh.call"]m)의 주민들이 구경 온다 (gather_until). 구경한 주민은 건 사람에게 마음이 오른다.
  · 끝나면 구경꾼 수 기록(nkh_best). B["nkh.crowd"]명 넘으면 이야기에 남는다.
- 기록: nkh_hangs, nkh_lights, nkh_best, nkh_seen.
"""
from ..config import B
from ..terrain import dist, river_w, river_x

STICK = "낙화봉"


class NakhwaSystem:
    COMMANDS = {"nkh_hang": ("_cmd_nkh_hang", True), "nkh_light": ("_cmd_nkh_light", True)}

    def init_nakhwa(self):
        self.nkh_lines = []

    def _nkh_bank(self, x, y):
        return abs(x - river_x(y)) - river_w(y) / 2

    def _nkh_mine(self, p, r=None):
        r = B["nkh.reach"] if r is None else r
        for ln in getattr(self, "nkh_lines", []):
            if ln["owner"] == p.id and ln["day"] == self.day_no and ln["end"] is None and dist(ln["x"], ln["y"], p.x, p.y) <= r:
                return ln
        return None

    def _cmd_nkh_hang(self, p, msg):
        if self.season == "겨울":
            return p.say("강바람이 매서워 낙화 줄이 얼어붙겠다. 날 풀리면 하자.") or True
        if p.inv.get(STICK, 0) < int(B["nkh.need"]):
            return p.say(f"낙화봉이 {int(B['nkh.need'])}개는 있어야 줄 하나를 건다. 한지에 숯가루를 싸서 만들자.") or True
        bank = self._nkh_bank(p.x, p.y)
        if bank < 0 or bank > B["nkh.bank"]:
            return p.say("강가로 가자. 불꽃이 물 위로 떨어져야 낙화다.") or True
        if any(ln["owner"] == p.id and ln["day"] == self.day_no and (ln["end"] is None or ln["end"] > self.t) for ln in self.nkh_lines):
            return p.say("오늘 밤 낙화 줄은 벌써 걸었다.") or True
        n = int(B["nkh.need"])
        p.take(STICK, n)
        side = 1 if p.x > river_x(p.y) else -1
        x = river_x(p.y) + side * (river_w(p.y) / 2 + 0.5)
        self.nkh_lines.append({"owner": p.id, "x": round(x, 1), "y": round(p.y, 1), "n": n, "day": self.day_no,
                               "lit": None, "end": None, "seen": set(), "side": side})
        self.nkh_lines = [ln for ln in self.nkh_lines if ln["day"] >= self.day_no - 1][-30:]
        p.nkh_hangs = getattr(p, "nkh_hangs", 0) + 1
        p.say(f"강가 버드나무에서 말뚝까지 긴 줄을 매고 낙화봉 {n}개를 줄줄이 달았다. 어둑해지면 불을 붙이자.", "good")
        return True

    def _cmd_nkh_light(self, p, msg):
        ln = self._nkh_mine(p)
        if ln is None:
            return p.say("내 낙화 줄 곁에서 붙이자.") or True
        if self.dark < B["nkh.dark"]:
            return p.say("아직 환하다. 해가 지고 어둑해져야 불꽃이 보인다.") or True
        if self.weather in ("rain", "storm"):
            return p.say("비에 젖어 낙화봉에 불이 안 붙는다.") or True
        if not (p.torch > 0 or getattr(p, "lighter", 0) > 0):
            return p.say("불씨가 없다. 횃불이나 라이터가 있어야 한다.") or True
        ln["lit"], ln["end"] = self.t, self.t + B["nkh.time"]
        p.nkh_lights = getattr(p, "nkh_lights", 0) + 1
        p.gather_until, p.gather_at = self.t + B["nkh.time"], (ln["x"] - ln["side"] * 6.0, ln["y"] + 1.5)
        for o in self.people.values():
            if o is not p and o.bot and o.alive and getattr(o, "active", True) and dist(o.x, o.y, ln["x"], ln["y"]) <= B["nkh.call"]:
                o.bot.listen_to = p.id
        p.say("줄 끝 낙화봉에 불을 댔다. 치익— 불이 줄을 타고 번지더니, 숯가루 불꽃이 꽃잎처럼 강물 위로 후드득 떨어진다!", "good")
        self.broadcast(f"강가에 낙화가 떨어진다! {p.name}이(가) 낙화놀이를 한다.", "info", x=ln["x"], y=ln["y"])
        return True

    def _step_nakhwa(self, dt):
        lines = getattr(self, "nkh_lines", None)
        if not lines:
            return
        for ln in lines:
            if ln["lit"] is None or ln.get("done"):
                continue
            if self.t < ln["end"]:
                for o in self.people.values():
                    if not o.alive or o.id in ln["seen"] or dist(o.x, o.y, ln["x"], ln["y"]) > B["nkh.watch"]:
                        continue
                    ln["seen"].add(o.id)
                    if o.bot:
                        if o.id != ln["owner"]:
                            o.bot.helped[ln["owner"]] = o.bot.helped.get(ln["owner"], 0) + 1
                        continue
                    o.joy = max(getattr(o, "joy", 0.0), B["nkh.joy"])
                    if hasattr(self, "lonely_ease"):
                        self.lonely_ease(o, B["nkh.ease"])
                    o.nkh_seen = getattr(o, "nkh_seen", 0) + 1
                    if o.id != ln["owner"] and getattr(o, "active", False):
                        o.out.append({"k": "good", "m": "강 위로 낙화가 꽃비처럼 떨어진다. 한참을 넋 놓고 보았다."})
                continue
            ln["done"] = True
            p = self.people.get(ln["owner"])
            if p is None:
                continue
            n = len(ln["seen"] - {p.id})
            p.nkh_best = max(getattr(p, "nkh_best", 0), n)
            p.say(f"마지막 불꽃이 강물에 떨어져 치익 꺼졌다. 낙화놀이가 끝났다." + (f" 구경꾼 {n}명이 아쉬운 듯 박수를 친다." if n else ""), "good")
            if n >= int(B["nkh.crowd"]):
                self.chr_add(f"{p.name}이(가) 강가에서 낙화놀이를 벌여 {n}명이 구경했다")

    def nkh_view(self, p):
        """[[x, y, 낙화봉 수, 불꽃 남은 몫(−1 아직, 0 끝), 내 것인가]] — B["nkh.show"]m 안 오늘 밤 줄."""
        if p.bot:
            return None
        out = []
        for ln in getattr(self, "nkh_lines", []):
            if ln["day"] < self.day_no - 1 or ln.get("done") or dist(ln["x"], ln["y"], p.x, p.y) > B["nkh.show"]:
                continue
            frac = -1 if ln["lit"] is None else max(0.0, round((ln["end"] - self.t) / max(1.0, B["nkh.time"]), 2))
            out.append([ln["x"], ln["y"], ln["n"], frac, 1 if ln["owner"] == p.id else 0, ln["side"]])
        return out or None
