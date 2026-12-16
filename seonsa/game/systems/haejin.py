"""해진 옷 (오백서른여덟째 장 "해진 옷").

- 가죽옷을 입고(가방에 있고) 힘든 일(채집·만들기·나르기 등, muljip.HARD)을 하면 옷이 닳는다 (p.hjn_wear 0~100, 초마다 B["hjn.work"]).
- B["hjn.torn"] 넘게 닳으면 팔꿈치·무릎이 해져 찬바람이 숭숭: 추위 × B["hjn.cold"]. 100이 되면 너덜너덜 × B["hjn.rag"].
- 바늘(뼈바늘)로 기운다 (hjn_mend): 가죽 조각을 덧대면 새것처럼(0), 실로만 꿰매면 B["hjn.thread"]만큼 덜 닳은 것으로.
  바늘은 남고 가죽·실은 하나 쓴다. 기운 옷은 정이 들어 기쁘다.
- 기록: hjn_wear (저장), hjn_mends, hjn_torn_n.
"""
from ..config import B
from .muljip import HARD

CLOTH = "가죽옷"


class HaejinSystem:
    COMMANDS = {"hjn_mend": ("_cmd_hjn_mend", True)}

    def hjn_cold(self, p):
        if p.bot or not p.has(CLOTH):
            return 1.0
        w = getattr(p, "hjn_wear", 0.0)
        if w >= 100:
            return B["hjn.rag"]
        if w >= B["hjn.torn"]:
            return B["hjn.cold"]
        return 1.0

    def hjn_patch(self, p):
        if not p.has("뼈바늘"):
            return None
        if p.has("가죽"):
            return "가죽"
        if p.has("실"):
            return "실"
        return None

    def _step_haejin(self, dt):
        self._hjn_acc = getattr(self, "_hjn_acc", 0.0) + dt
        if self._hjn_acc < 1.0:
            return
        step, self._hjn_acc = self._hjn_acc, 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or not p.has(CLOTH):
                continue
            kind = p.action.get("kind") if p.action else None
            if kind not in HARD:
                continue
            w0 = getattr(p, "hjn_wear", 0.0)
            w = min(100.0, w0 + B["hjn.work"] * step)
            p.hjn_wear = w
            if w0 < B["hjn.torn"] <= w:
                p.hjn_torn_n = getattr(p, "hjn_torn_n", 0) + 1
                p.say("어? 가죽옷 팔꿈치가 해져 구멍이 났다. 찬바람이 숭숭 들어온다. 뼈바늘로 기워 입자.", "warn")
            elif w0 < 100 <= w:
                p.say("가죽옷이 너덜너덜해졌다. 이대로면 밤추위를 못 막는다!", "danger")

    def _cmd_hjn_mend(self, p, msg):
        if not p.has(CLOTH):
            return p.say("기울 가죽옷이 없다.", "info") or True
        w = getattr(p, "hjn_wear", 0.0)
        if w < 1:
            return p.say("가죽옷은 아직 멀쩡하다.", "info") or True
        patch = self.hjn_patch(p)
        if not patch:
            return p.say("뼈바늘과, 덧댈 가죽이나 꿰맬 실이 있어야 한다.", "warn") or True
        p.take(patch)
        p.hjn_wear = 0.0 if patch == "가죽" else max(0.0, w - B["hjn.thread"])
        p.hjn_mends = getattr(p, "hjn_mends", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["hjn.joy"])
        if patch == "가죽":
            p.say("해진 팔꿈치와 무릎에 가죽 조각을 덧대 한 땀 한 땀 기웠다. 투박하지만 새 옷보다 정이 간다.", "good")
        else:
            p.say(f"실로 구멍을 촘촘히 꿰맸다. 바람은 막았지만 아직 낡았다. (닳음 {int(p.hjn_wear)})", "good")
        return True

    def hjn_view(self, p):
        if p.bot or not p.has(CLOTH):
            return None
        return [int(getattr(p, "hjn_wear", 0.0)), 1 if self.hjn_patch(p) else 0]
