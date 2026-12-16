"""참새 덫 (육백예순둘째 장 "참새 덫").

- 겨울 낮, 눈 덮인 땅에서 배고픈 참새들이 모이를 찾는다.
  소쿠리·끈이 있고 나뭇가지 1과 곡식(조·씨앗·볍씨·보리) 한 줌이 있으면, 선 자리에 소쿠리를 나뭇가지로 비스듬히 받치고
  밑에 모이를 뿌려 끈을 매어 둔다 (csd_set). 나뭇가지와 곡식은 쓴다. 한 사람에 덫 하나.
- 덫에서 B["csd.hide"]m 안에 있으면 참새가 겁내 오지 않는다. 떨어져 숨으면 B["csd.wait"]초 뒤부터 참새가
  소쿠리 밑을 드나든다: 2초마다 밑에 든 수가 바뀌고(0~5), 오래 기다릴수록 많아진다.
  B["csd.eat"]초가 지나면 모이를 다 먹고 날아가 버린다.
- 줄 당기기 (csd_pull): 끈이 닿는 B["csd.string"]m 안에서. 당긴 그 순간 밑에 든 참새만큼 잡는다 ("참새").
  아무도 없을 때 당기면 헛당김. 어느 쪽이든 덫은 거둔다(소쿠리·끈은 남는다).
- 참새구이 (레시피, 불). 기록: csd_sets, csd_caught, csd_best, csd_miss.
"""
import zlib

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist

GRAINS = ("조", "씨앗", "볍씨", "보리")
BIRD = "참새"


class ChamsaedeotSystem:
    COMMANDS = {"csd_set": ("_cmd_csd_set", True), "csd_pull": ("_cmd_csd_pull", True)}

    def csd_ok(self):
        return self.season == "겨울" and self.t % CYCLE < DAY_LEN

    def _cmd_csd_set(self, p, msg):
        if not self.csd_ok():
            return p.say("참새 덫은 먹을 것 귀한 겨울 낮에 놓는다. 눈 덮인 땅에서 참새들이 모이를 찾을 때.") or True
        if getattr(p, "csd", None):
            return p.say("벌써 덫을 놓았다. 숨어서 줄을 당길 때를 기다리자.") or True
        if not p.has("소쿠리") or not p.has("끈"):
            return p.say("소쿠리와 끈이 있어야 덫을 놓는다.") or True
        g = next((k for k in GRAINS if p.inv.get(k)), None)
        if not g or not p.has("나뭇가지"):
            return p.say("소쿠리를 받칠 나뭇가지 하나와 밑에 뿌릴 곡식 한 줌(조·씨앗·볍씨·보리)이 있어야 한다.") or True
        p.take("나뭇가지", 1)
        p.take(g, 1)
        p.csd_sets = getattr(p, "csd_sets", 0) + 1
        p.csd = {"x": p.x, "y": p.y, "t0": self.t, "seed": p.csd_sets, "calm": 0.0, "last": self.t}
        p.say(f"소쿠리를 나뭇가지로 비스듬히 받치고 밑에 {g} 한 줌을 흩었다. 가지에 끈을 매어 길게 풀었다. "
              f"이제 {int(B['csd.hide'])}m 넘게 떨어져 숨자. 참새가 소쿠리 밑에 많이 들었을 때 줄을 당긴다!", "good")
        return True

    def _csd_calm(self, p):
        """덫에서 떨어져 숨어 있던 시간을 쌓는다(가까이 오면 0으로)."""
        c = p.csd
        dt = max(0.0, self.t - c["last"])
        c["last"] = self.t
        if dist(c["x"], c["y"], p.x, p.y) < B["csd.hide"]:
            c["calm"] = 0.0
        else:
            c["calm"] += dt
        return c["calm"]

    def csd_birds(self, p):
        """지금 소쿠리 밑에 든 참새 수."""
        c = getattr(p, "csd", None)
        if not c:
            return 0
        calm = self._csd_calm(p)
        if calm < B["csd.wait"] or self.t - c["t0"] > B["csd.wait"] + B["csd.eat"]:
            return 0
        k = int(self.t // 2)
        base = min(4.0, (calm - B["csd.wait"]) / B["csd.grow"])
        h = zlib.crc32(f"csd:{p.id}:{c['seed']}:{k}".encode())
        return max(0, min(5, int(round(base + (h % 4) - 1.5))))

    def _cmd_csd_pull(self, p, msg):
        c = getattr(p, "csd", None)
        if not c:
            return p.say("놓은 덫이 없다.") or True
        if dist(c["x"], c["y"], p.x, p.y) > B["csd.string"]:
            return p.say("끈이 닿지 않는다. 덫 쪽으로 조금 가자.") or True
        n = self.csd_birds(p)
        gone = self.t - c["t0"] > B["csd.wait"] + B["csd.eat"]
        p.csd = None
        if n <= 0:
            p.csd_miss = getattr(p, "csd_miss", 0) + 1
            if gone:
                return p.say("참새들이 모이를 다 쪼아 먹고 날아가 버렸다. 너무 오래 기다렸다. 소쿠리를 거뒀다.", "warn") or True
            return p.say("탁! 소쿠리가 엎어졌는데... 밑에 아무것도 없다. 헛당겼다. 참새들이 짹짹 비웃으며 날아간다.", "warn") or True
        got = p.add(BIRD, n)
        p.csd_caught = getattr(p, "csd_caught", 0) + got
        p.csd_best = max(getattr(p, "csd_best", 0), got)
        p.joy = max(getattr(p, "joy", 0.0), B["csd.joy"])
        p.say(f"지금이다! 줄을 홱 당기자 탁, 소쿠리가 엎어졌다. 안에서 참새 {n}마리가 푸드덕푸드덕! "
              + ("한꺼번에 이만큼이라니!" if n >= 4 else "잡았다!"), "good")
        if p.csd_caught == got:
            p.say("어릴 때 할아버지가 마당에서 하시던 그대로다. 숨죽이고 기다리던 그 떨림까지.")
            self.chr_add(f"{p.name}이(가) 소쿠리 덫으로 참새를 잡았다")
        return True

    def csd_view(self, p):
        """[덫 x, y, 밑에 든 참새, 자리(0 너무 가까움·1 숨어 당길 수 있음·2 끈이 안 닿음), 날아가기까지 남은 초].
        덫이 없고 놓을 수 있으면 [None, None, 0, -1, 0], 아니면 None."""
        if p.bot:
            return None
        c = getattr(p, "csd", None)
        if not c:
            if self.csd_ok() and p.has("소쿠리") and p.has("끈"):
                return [None, None, 0, -1, 0]   # 놓을 수 있다
            return None
        d = dist(c["x"], c["y"], p.x, p.y)
        st = 0 if d < B["csd.hide"] else (1 if d <= B["csd.string"] else 2)
        left = int(c["t0"] + B["csd.wait"] + B["csd.eat"] - self.t)
        return [round(c["x"], 2), round(c["y"], 2), self.csd_birds(p), st, max(0, left)]
