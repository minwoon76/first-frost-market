"""오소리 (오백아흔한째 장 "오소리").

- 숲 언저리(불에서 B["osr.near"]~B["osr.far"]m, 숲 칸) 비탈에 오소리 굴이 셋 있다 (세계마다 crc32 로 정함, 저장 안 함).
  처음 B["osr.see"]m 안에 오면 알아본다.
- 연기 피우기 (osr_smoke{id}, 굴 B["osr.r"]m 안, 봄·가을, 굴에 오소리가 있을 때):
  마른풀 B["osr.grass"]개를 굴 어귀에 쌓아 불을 지핀다 (라이터 가스나 부싯돌). 매캐한 연기에 오소리가 B["osr.window"]초 안에 뛰쳐나온다.
- 오소리 잡기 (osr_catch, 그 사이, 굴 곁): 돌창 B["osr.spear"], 활(화살 하나) B["osr.bow"] 확률.
  잡으면 생고기 B["osr.meat"]개 + **오소리 기름** (덴 데·상처에 바르면 화상이 바로 아물고 체력 +B["osr.heal"]).
  놓치면 다른 굴로 달아난다. 연기를 피운 굴은 B["osr.days"]날 동안 빈다.
- 기록: osr_seen, osr_empty{굴 번호: 다시 찰 날}(마을 것, 저장 안 함), osr_smokes, osr_catches.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, FOREST, dist

OIL = "오소리 기름"


class OsoriSystem:
    COMMANDS = {"osr_smoke": ("_cmd_osr_smoke", True), "osr_catch": ("_cmd_osr_catch", True)}

    def osr_dens(self):
        c = getattr(self, "_osr_cache", None)
        if c is not None:
            return c
        out = []
        for k in range(400):
            h = zlib.crc32(f"osr:{k}".encode())
            a = math.radians(h % 360)
            r = B["osr.near"] + (h >> 9) % max(1, int(B["osr.far"] - B["osr.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) == FOREST and all(dist(x, y, d[0], d[1]) > 40 for d in out):
                out.append((round(x, 1), round(y, 1)))
                if len(out) == 3:
                    break
        self._osr_cache = out
        return out

    def _osr_empty(self):
        e = getattr(self, "osr_empty", None)
        if e is None:
            e = self.osr_empty = {}
        return e

    def _osr_near(self, p):
        for i, (x, y) in enumerate(self.osr_dens()):
            if dist(x, y, p.x, p.y) <= B["osr.r"]:
                return i
        return None

    def _osr_home(self, i):
        return self.day_no >= self._osr_empty().get(i, 0) and self.season != "겨울"

    def _fire_tool(self, p):
        if p.has("라이터") and self.lighter_ok(p):
            return "라이터"
        return "부싯돌" if p.has("부싯돌") else None

    def _cmd_osr_smoke(self, p, msg):
        i = self._osr_near(p)
        if i is None:
            return p.say("오소리 굴 어귀로 가야 한다.") or True
        if self.season not in ("봄", "가을"):
            return p.say("여름엔 굴이 비어 있기 일쑤고, 겨울엔 깊이 잠들어 연기에도 안 나온다. 봄·가을에 하자.") or True
        if not self._osr_home(i):
            return p.say("굴 안이 조용하다. 오소리가 없다. 며칠 뒤에 다시 오자.") or True
        if p.inv.get("마른풀", 0) < int(B["osr.grass"]):
            return p.say(f"연기 피울 마른풀이 {int(B['osr.grass'])}개 있어야 한다.") or True
        tool = self._fire_tool(p)
        if not tool:
            return p.say("불 붙일 라이터나 부싯돌이 없다.") or True
        p.take("마른풀", int(B["osr.grass"]))
        if tool == "라이터":
            p.lighter -= 1
        self._osr_empty()[i] = self.day_no + int(B["osr.days"])
        p.osr_smokes = getattr(p, "osr_smokes", 0) + 1
        p.osr_out = {"i": i, "end": self.t + B["osr.window"]}
        x, y = self.osr_dens()[i]
        p.out.append({"k": "fx", "fx": "spark", "x": x, "y": y})
        p.say("굴 어귀에 마른풀을 쌓고 불을 지폈다. 매캐한 연기가 굴 속으로 빨려 들어간다... 쿨럭쿨럭! 오소리가 뛰쳐나왔다! 지금이다!", "danger")
        return True

    def _cmd_osr_catch(self, p, msg):
        o = getattr(p, "osr_out", None)
        if not o or self.t > o["end"]:
            p.osr_out = None
            return p.say("오소리는 벌써 저만치 달아났다.") or True
        x, y = self.osr_dens()[o["i"]]
        if dist(x, y, p.x, p.y) > B["osr.r"] + 2:
            return p.say("너무 멀다!") or True
        if p.has("활") and p.has("화살"):
            p.take("화살", 1)
            k, how = B["osr.bow"], "활을 당겼다"
        elif p.has("돌창"):
            k, how = B["osr.spear"], "돌창을 내리찍었다"
        else:
            return p.say("맨손으로는 못 잡는다. 돌창이나 활이 있어야 한다.") or True
        p.osr_out = None
        if self.rng.random() >= k:
            return p.say(f"{how}... 빗나갔다! 오소리가 날쌔게 덤불 속으로 사라졌다.", "warn") or True
        p.osr_catches = getattr(p, "osr_catches", 0) + 1
        got = p.add("생고기", int(B["osr.meat"]))
        oil = p.add(OIL, 1)
        if got:
            p.out.append({"k": "got", "m": f"+생고기 {got}", "item": "생고기"})
        if oil:
            p.out.append({"k": "got", "m": f"+{OIL}", "item": OIL})
        if p.osr_catches == 1:
            self.chr_add(f"{p.name}이(가) 굴에 연기를 피워 오소리를 잡았다")
        p.say(f"{how}. 잡았다! 통통한 오소리다. 비계를 녹이면 덴 데 바르는 오소리 기름이 된다.", "good")
        return True

    def osr_oil_use(self, p):
        """items._use "오소리 기름": 화상이 바로 아물고 체력이 오른다."""
        if not p.take(OIL, 1):
            return
        burned = hasattr(self, "brn_on") and self.brn_on(p)
        if burned:
            p.brn_until = self.t
            p.brn_treated = 2
            p.brn_honeyed = getattr(p, "brn_honeyed", 0) + 1
        p.hp = min(100.0, p.hp + B["osr.heal"])
        p.say("오소리 기름을 바르니 미끈하게 스며든다." + (" 덴 자리가 금세 가라앉았다." if burned else " 쓸린 데가 한결 낫다."), "good")

    def _step_osori(self, dt):
        self._osr_acc = getattr(self, "_osr_acc", 0.0) + dt
        if self._osr_acc < 5.0:
            return
        self._osr_acc = 0.0
        dens = self.osr_dens()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "osr_seen", None):
                continue
            if any(dist(x, y, p.x, p.y) <= B["osr.see"] for x, y in dens):
                p.osr_seen = self.day_no
                p.say("숲 비탈에 주먹 두 개만 한 굴이 있다. 어귀에 흙이 파헤쳐져 있고 들큼한 냄새가 난다. 오소리 굴이다.", "info")

    def osr_view(self, p):
        """{dens: [[x, y, 있나]] (260m 안), near: 굴 번호|None, out: 남은 초|None, can: 연기 피울 수 있나}."""
        if p.bot:
            return None
        dens = [[x, y, 1 if self._osr_home(i) else 0, i] for i, (x, y) in enumerate(self.osr_dens()) if dist(x, y, p.x, p.y) <= 260]
        if not dens:
            return None
        i = self._osr_near(p)
        o = getattr(p, "osr_out", None)
        left = round(o["end"] - self.t, 1) if o and self.t <= o["end"] else None
        can = (i is not None and self.season in ("봄", "가을") and self._osr_home(i)
               and p.inv.get("마른풀", 0) >= int(B["osr.grass"]) and self._fire_tool(p) is not None)
        return {"dens": dens, "near": i, "out": left, "can": 1 if can else 0}
