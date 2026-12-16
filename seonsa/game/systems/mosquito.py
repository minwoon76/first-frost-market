"""모기와 모깃불 (백한째 장 "모기와 모깃불").

- 여름밤(어둠 B["mosq.dark"] 넘게) 강에서 B["mosq.river"]m 안에서는 모기가 문다. 분마다 B["mosq.bite"]번 물리고(mosq_bites)
  B["mosq.ill"] 확률로 **학질**에 걸린다 (sickness: 오한과 열, 약탕·쉬면 낫는다).
- 막기: 쑥 다발을 얹은 불(모깃불, plague.smudge_at) 곁이거나, **모기장**(삼베 2, 끈 1)을 가지고 잠자리(집 안·잠)에 들면 안 문다.
  바람 부는(storm) 밤과 비 오는 밤엔 모기가 적다 (B["mosq.wet"]배).
- 지켜진 여름밤마다 mosq_safe_nights 하나 (하룻밤 한 번).
- 기록: mosq_bites, mosq_safe_nights, malaria.
"""
from ..config import B
from ..terrain import river_x, river_w

ILL = "학질"


class MosquitoSystem:
    def init_mosquito(self):
        self._mosq_acc = 0.0

    def mosq_guarded(self, p):
        if self.smudge_at(p.x, p.y):
            return "쑥"
        if self.coil_guard(p):   # 모기향 (mogihyang.py)
            return "모기향"
        if self.fan_mosq(p):   # 선풍기 바람 (seonpung.py)
            return "선풍기"
        if p.inv.get("모기장") and ((p.action and p.action.get("kind") == "sleep") or self.in_shelter(p.x, p.y)):
            return "모기장"
        return None

    def mosq_zone(self, p):
        return abs(p.x - river_x(p.y)) - river_w(p.y) / 2 < B["mosq.river"]

    def _step_mosquito(self, dt):
        self._mosq_acc += dt
        if self._mosq_acc < 3.0:
            return
        step, self._mosq_acc = self._mosq_acc, 0.0
        if self.season != "여름" or self.dark < B["mosq.dark"]:
            return
        mins = step / 60.0
        wet = B["mosq.wet"] if self.weather in ("rain", "storm") else 1.0
        night = self.day_no
        for p in self.people.values():
            if not p.alive or p.downed or not p.present or p.bot or not self.mosq_zone(p):
                continue
            g = self.mosq_guarded(p)
            if g:
                if getattr(p, "mosq_safe_day", -1) != night and (p.action and p.action.get("kind") == "sleep" or self.in_shelter(p.x, p.y) or g in ("쑥", "모기향")):
                    p.mosq_safe_day = night
                    p.mosq_safe_nights = getattr(p, "mosq_safe_nights", 0) + 1
                    p.out.append({"k": "good", "m": "앵앵거리던 모기가 " + ("매캐한 쑥 연기에 다가오지 못한다." if g == "쑥" else "뱅글뱅글 모기향 연기에 다가오지 못한다." if g == "모기향" else "모기장 밖에서 맴돌 뿐이다.")})
                continue
            k = wet * self.frog_mosq(p) * self.changpo_mosq(p) * self.toad_mosq(p) * self.bung_mosq(p) * self.bh_mosq(p) * self.bat_mosq(p) * self.sgj_mosq(p) * self.sdk_mosq(p) * self.mjr_mosq(p)   # 논 개구리가 장구벌레를 먹는다 (gaeguri.py)
            bites = B["mosq.bite"] * mins * k
            p.mosq_bites = getattr(p, "mosq_bites", 0.0) + bites
            if getattr(p, "mosq_told", -1) != night:
                p.mosq_told = night
                p.out.append({"k": "warn", "m": "앵- 모기가 떼로 달려든다. 여기저기 물려 가렵다. 쑥 다발을 불에 얹거나 모기장을 치자."})
            if not getattr(p, "ill", "") and self.rng.random() < B["mosq.ill"] * mins * k:
                if self.fall_ill(p, ILL, B["mosq.ill_time"]):
                    p.malaria = getattr(p, "malaria", 0) + 1
