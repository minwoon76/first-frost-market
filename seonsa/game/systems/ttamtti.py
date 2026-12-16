"""땀띠 (팔백열일곱째 장 "땀띠").

- 여름 낮(어둠 < 0.3) 땡볕에선 땀이 찬다 (p.ttd_sweat, 0~B["ttd.max"]). 5초마다 5 × 땡볕 배율(heat.heat_k: 그늘·삿갓·부채·모시옷… 다 듣는다)
  × (일하는 중이면 B["ttd.work"]) × (불볕더위면 B["ttd.wave"]) × (두꺼운 옷 가죽옷·솜옷·곰가죽 옷을 지니면 B["ttd.thick"])
  × (씻은 몸이면 B["ttd.clean"], chambit.lice_clean). 그늘·집 안·밤엔 B["ttd.dry"]씩 마른다. 물에 들어가면 싹 씻긴다.
- 땀이 가득 차면 **땀띠**(p.ttd_on): 목덜미·겨드랑이가 오돌토돌 따끔따끔. B["ttd.itch"]초마다 "근질근질" — 긁을 때마다 고단함 +B["ttd.tire"].
- 낫는 법: 물에 들어가 씻거나(물 칸), 비누로 씻으면(clean_until 새로) 땀이 싹 가시고, 그 뒤 B["ttd.heal"]초 동안
  땀이 다시 차지 않으면 땀띠가 가라앉는다. 메밀가루를 뿌리면(ttd_powder, 메밀가루 1) 바로 보송보송 가라앉는다 (땀띠분).
- 기록: ttd_n(땀띠 난 번), ttd_cured, ttd_powder.
"""
from ..config import B
from ..terrain import WATER

THICK = ("가죽옷", "솜옷", "곰가죽 옷")
POWDER = "메밀가루"


class TtamttiSystem:
    COMMANDS = {"ttd_powder": ("_cmd_ttd_powder", True)}

    def _ttd_cure(self, p, line):
        p.ttd_on = False
        p.ttd_sweat = 0.0
        p.ttd_cured = getattr(p, "ttd_cured", 0) + 1
        p.say(line, "good")

    def _step_ttamtti(self, dt):
        acc = getattr(self, "_ttd_acc", 0.0) + dt
        if acc < 5.0:
            self._ttd_acc = acc
            return
        self._ttd_acc = 0.0
        summer = self.season == "여름" and self.dark < 0.3
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            sw = getattr(p, "ttd_sweat", 0.0)
            on = getattr(p, "ttd_on", False)
            if self.cell(p.x, p.y) == WATER:
                if sw > 0 or on:
                    p.ttd_sweat, p.ttd_clean_t = 0.0, self.t
                    if on:
                        self._ttd_cure(p, "시원한 물에 몸을 담갔다. 땀이 씻겨 나가자 따끔따끔하던 땀띠가 가라앉는다.")
                continue
            cu = getattr(p, "clean_until", 0.0)
            if cu > getattr(p, "ttd_cu", 0.0):   # 비누로 새로 씻었다 (soap)
                p.ttd_cu = cu
                if self.t < cu:
                    sw = 0.0
                    p.ttd_clean_t = self.t
            k = self.heat_k(p) if summer else 0.0
            if k > 0:
                k *= B["ttd.work"] if p.action else 1.0
                k *= B["ttd.wave"] if self.heatwave() else 1.0
                if any(p.has(c) for c in THICK):
                    k *= B["ttd.thick"]
                if self.lice_clean(p):
                    k *= B["ttd.clean"]
                sw = min(B["ttd.max"], sw + 5.0 * k)
            else:
                sw = max(0.0, sw - B["ttd.dry"] * 5.0)
            p.ttd_sweat = sw
            if not on and sw >= B["ttd.max"]:
                p.ttd_on = True
                p.ttd_n = getattr(p, "ttd_n", 0) + 1
                p.ttd_itch_t = self.t
                p.say("목덜미랑 겨드랑이가 오돌토돌 따끔따끔… 땀띠가 났다! 물에 씻거나, 메밀가루를 뿌리면 가라앉는다.", "warn")
                continue
            if on:
                if sw <= 0 and self.t - getattr(p, "ttd_clean_t", -1e9) >= B["ttd.heal"]:
                    self._ttd_cure(p, "땀을 씻고 바람을 쐬었더니 땀띠가 가라앉았다. 살갗이 보송보송하다.")
                elif self.t - getattr(p, "ttd_itch_t", 0) >= B["ttd.itch"]:
                    p.ttd_itch_t = self.t
                    self._mom_set(p, self.fatigue_of(p) + B["ttd.tire"])   # 몸살 (gwaro.py)
                    p.say("땀띠가 근질근질… 박박 긁었다. 긁을수록 더 따갑다.", "info")

    def _cmd_ttd_powder(self, p, msg):
        if not getattr(p, "ttd_on", False):
            return p.say("땀띠가 없다. 메밀가루는 아껴 두자.") or True
        if not p.take(POWDER, 1):
            return p.say("메밀가루가 없다. 맷돌에 메밀을 갈면 땀띠분이 된다.") or True
        p.ttd_powder = getattr(p, "ttd_powder", 0) + 1
        self._ttd_cure(p, "메밀가루를 땀띠 난 데에 톡톡 뿌렸다. 보송보송, 따끔거림이 싹 가신다.")
        return True

    def ttd_view(self, p):
        return [1 if getattr(p, "ttd_on", False) else 0, int(getattr(p, "ttd_sweat", 0.0) * 100 / max(1.0, B["ttd.max"])), getattr(p, "ttd_cured", 0)]
