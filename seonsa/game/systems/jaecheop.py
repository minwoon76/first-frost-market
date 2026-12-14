"""재첩 (칠백서른아홉째 장 "재첩").

- 봄·여름·가을 낮, 강물 곁(muk_water) 얕은 모래 바닥에 들어가 발을 비빈다 (jcp_rub, B["jcp.gap"]초에 한 번, 기력 B["jcp.stamina"]).
  발바닥에 동글동글한 게 걸리면 재첩: B["jcp.find"] 확률로 1~3개.
  같은 자리(B["jcp.move"]m 안)를 거듭 비비면 모래가 일어 다 흩어진다 — 비빌수록 B["jcp.fade"]배씩 덜 나온다. 옆으로 한 걸음씩 옮겨 가며 비비자.
  물이 불었으면(muk.flood) 못 들어간다. 봄·가을 물은 차다 (체온 −B["jcp.cold"]).
- 재첩국 (레시피: 재첩 B 5 + 토기, 불): 뽀얀 국물. 마시면 취기가 싹 가신다 (술기운 tipsy_until 을 지운다, jcp_ate) — 해장국.
- 기록: jcp_rubs, jcp_got, jcp_soups, jcp_sobered.
"""
from ..config import B
from ..terrain import dist

CLAM = "재첩"


class JaecheopSystem:
    COMMANDS = {"jcp_rub": ("_cmd_jcp_rub", True)}

    def jcp_on(self):
        return self.season in ("봄", "여름", "가을") and self.dark < 0.3 and not self.river_frozen and self.flood < B["muk.flood"]

    def _cmd_jcp_rub(self, p, msg):
        if not self.jcp_on():
            return p.say("지금은 물에 들어가 재첩을 잡을 때가 아니다. 봄·여름·가을 낮, 물이 잔잔할 때 하자.") or True
        if not self.muk_water(p):
            return p.say("강가 얕은 물에 들어가서 발로 모래를 비비자.") or True
        if self.t - getattr(p, "_jcp_t", -99.0) < B["jcp.gap"]:
            return True
        p._jcp_t = self.t
        if p.stamina < B["jcp.stamina"]:
            return p.say("다리가 후들거린다. 좀 쉬었다 하자.") or True
        p.stamina -= B["jcp.stamina"]
        if self.season != "여름":
            p.warmth = max(0.0, p.warmth - B["jcp.cold"])
        p.jcp_rubs = getattr(p, "jcp_rubs", 0) + 1
        spot = getattr(p, "_jcp_spot", None)
        if spot and dist(spot[0], spot[1], p.x, p.y) < B["jcp.move"]:
            spot[2] += 1
        else:
            spot = p._jcp_spot = [p.x, p.y, 0]
        k = B["jcp.find"] * (B["jcp.fade"] ** spot[2])
        if self.rng.random() >= k:
            if spot[2] >= 2:
                return p.say("뿌연 모래만 일어난다. 여긴 벌써 다 비볐다 — 옆으로 한 걸음 옮기자.", "info") or True
            return p.say("발을 꼼지락꼼지락 비볐다… 모래만 간질간질하다.") or True
        n = 1 + int(self.rng.random() * 3)
        got = p.add(CLAM, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.jcp_got = getattr(p, "jcp_got", 0) + got
        p.say(f"발바닥에 동글동글한 게 걸린다! 발가락으로 집어 올리니 재첩 {got}개. (모두 {p.inv.get(CLAM, 0)}개 — 다섯 개면 재첩국)", "good")
        if p.jcp_got == got:
            self.chr_add(f"{p.name}이(가) 강 모래를 발로 비벼 재첩을 잡았다")
        return True

    def jcp_ate(self, p, item):
        """items 먹기: 재첩국은 해장국."""
        if item != "재첩국":
            return
        p.jcp_soups = getattr(p, "jcp_soups", 0) + 1
        if getattr(p, "tipsy_until", 0) > self.t:
            p.tipsy_until = self.t
            p.jcp_sobered = getattr(p, "jcp_sobered", 0) + 1
            p.say("뽀얀 재첩국을 후루룩 들이켜니 쓰린 속이 확 풀리고 머리가 맑아진다. 술기운이 싹 가셨다!", "good")

    def jcp_view(self, p):
        """[여기서 비빌 수 있나, 이 자리 비빈 번, 마지막 비빈 뒤 초] 또는 None."""
        if p.bot or not self.jcp_on():
            return None
        here = self.muk_water(p)
        spot = getattr(p, "_jcp_spot", None)
        n = spot[2] if spot and dist(spot[0], spot[1], p.x, p.y) < B["jcp.move"] else 0
        return [int(here), n, round(min(99.0, self.t - getattr(p, "_jcp_t", -99.0)), 1)]
