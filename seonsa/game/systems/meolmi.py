"""멀미 (팔백열아홉째 장 "멀미").

- 탈것을 타고 움직이면 속이 울렁거린다: 5초마다 움직인 거리 × 탈것 배율만큼 p.mlm 이 찬다 (_step_meolmi).
  자동차 B["mlm.car"], 소달구지 B["mlm.cart"] (덜컹덜컹), 통나무배(물 위) B["mlm.boat"], 말 B["mlm.horse"], 소 등 B["mlm.ox"].
  자꾸 타면 는다: 멀미를 겪을 때마다 견딤(p.mlm_tough)이 B["mlm.adapt"]씩 늘어 (많아야 ×B["mlm.adapt_max"]) 덜 찬다.
- p.mlm 이 B["mlm.max"](견딤 곱)에 닿으면 **멀미**(p.mlm_sick): 어질어질 웩— 배가 B["mlm.vomit"] 꺼지고,
  B["mlm.gap"]초마다 또 울렁거린다(기운 -B["mlm.stam"]).
- 가라앉히기: 탈것에서 내려 쉬면 초마다 B["mlm.rest"]씩 가라앉아 반 아래로 내려가면 낫는다.
  매실청을 마시면 바로 가라앉는다 (maesil.msil_drink → mlm_cure).
- 기록: mlm_n, mlm_cured, mlm_tough.
"""
from ..config import B
from ..terrain import WATER, dist


class MeolmiSystem:
    COMMANDS = {}

    def mlm_ride_k(self, p):
        """지금 탄 것의 멀미 배율 (안 탔으면 0)."""
        if self.car_on(p):
            return B["mlm.car"]
        if self.sdj_on(p):
            return B["mlm.cart"]
        if p.inv.get("통나무배") and self.cell(p.x, p.y) == WATER:
            return B["mlm.boat"]
        if self.srd_on(p):
            return B["mlm.ox"]
        if self.riding(p):
            return B["mlm.horse"]
        return 0.0

    def _mlm_cap(self, p):
        return B["mlm.max"] * min(B["mlm.adapt_max"], 1.0 + getattr(p, "mlm_tough", 0) * B["mlm.adapt"])

    def mlm_cure(self, p, line=None):
        if not getattr(p, "mlm_sick", False) and getattr(p, "mlm", 0.0) <= 0:
            return False
        was = getattr(p, "mlm_sick", False)
        p.mlm_sick = False
        p.mlm = 0.0
        if was:
            p.mlm_cured = getattr(p, "mlm_cured", 0) + 1
            p.say(line or "울렁이던 속이 가라앉았다. 휴, 살 것 같다.", "good")
        return was

    def _step_meolmi(self, dt):
        acc = getattr(self, "_mlm_acc", 0.0) + dt
        if acc < 5.0:
            self._mlm_acc = acc
            return
        self._mlm_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            last = getattr(p, "_mlm_xy", None)
            p._mlm_xy = (p.x, p.y)
            moved = dist(p.x, p.y, last[0], last[1]) if last else 0.0
            if moved > 60:   # 순간 이동(되살아남 등)
                moved = 0.0
            k = self.mlm_ride_k(p)
            m = getattr(p, "mlm", 0.0)
            if k > 0 and moved > 0.5:
                m += moved * k
            else:
                m = max(0.0, m - B["mlm.rest"] * acc)
            p.mlm = m
            cap = self._mlm_cap(p)
            sick = getattr(p, "mlm_sick", False)
            if not sick and m >= cap:
                p.mlm_sick = True
                p.mlm_n = getattr(p, "mlm_n", 0) + 1
                p.mlm_tough = getattr(p, "mlm_tough", 0) + 1
                p.mlm_t = self.t
                p.hunger = max(0.0, p.hunger - B["mlm.vomit"])
                p.say("하늘이 빙글빙글… 속이 뒤집힌다. 웩— 멀미다! 내려서 좀 쉬자. 매실청이 있으면 한 모금.", "warn")
            elif sick and m < cap * 0.5:
                self.mlm_cure(p, "땅에 발을 딛고 바람을 쐬니 울렁거림이 가라앉았다. 몇 번 타다 보면 멀미도 는다.")
            elif sick and k > 0 and self.t - getattr(p, "mlm_t", 0) >= B["mlm.gap"]:
                p.mlm_t = self.t
                p.stamina = max(0.0, p.stamina - B["mlm.stam"])
                p.say("또 울렁… 눈앞이 핑 돈다. 내리고 싶다.", "info")

    def mlm_view(self, p):
        cap = self._mlm_cap(p)
        return [1 if getattr(p, "mlm_sick", False) else 0, int(min(100, getattr(p, "mlm", 0.0) * 100 / max(1.0, cap))), getattr(p, "mlm_tough", 0)]
