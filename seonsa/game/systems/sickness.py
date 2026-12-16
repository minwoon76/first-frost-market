"""아픔과 약초 (열아홉째 장 "약초와 아픔").

- **배탈**: 날것·상한 것을 먹다 탈이 나면 (items.json sick_chance) 한동안 배탈을 앓는다. 배가 빨리 꺼진다.
- **고뿔**: 몸이 꽁꽁 언 채(체온 < ill.cold_warmth) 비에 젖거나 겨울바람을 맞으면 고뿔에 걸린다. 몸이 빨리 식는다.
- 앓는 동안 기력이 ill.stamina_cap 위로 안 차고, 체력이 조금씩 빠진다 (ill.hp_floor 아래로는 안 빠진다:
  병만으로 죽지는 않지만 약해진 몸은 호랑이·추위에 쉽게 쓰러진다). ill.time 초가 지나면 저절로 낫는다.
  집 안이나 불가에서 쉬면 ill.rest 배 빨리 낫는다.
- 숲 그늘의 **약초**(자원 herb)를 캐어 물 토기에 달이면 **약탕**: 마시면 곧바로 낫고 체력이 돈다 (items.json food.cure).
- 이웃(주민)도 가끔 앓는다 (ill.bot_chance/분). 아픈 이웃에게 약탕을 건네면 낫고, 크게 고마워한다.
"""
from ..config import B
from ..terrain import in_wreck

ILLS = ("배탈", "고뿔")


class SicknessSystem:
    def init_sickness(self):
        self._ill_acc = 0.0

    def fall_ill(self, p, kind, secs=None):
        if not p.alive or p.downed:
            return False
        if getattr(p, "ill", ""):
            p.ill_t = max(getattr(p, "ill_t", 0.0), secs or B["ill.time"])
            return False
        if self.bureom_ward(p, kind):   # 대보름 부럼 (bureom.py)
            return False
        if self.patjuk_ward(p, kind):   # 동지 팥죽 (patjuk.py)
            return False
        if self.doraji_ward(p, kind):   # 도라지청 (doraji.py)
            return False
        if self.pen_ward(p, kind):   # 페니실린 (penicillin.py)
            return False
        if self.vax_ward(p, kind):   # 백신 (baeksin.py)
            return False
        p.ill, p.ill_t = kind, secs or B["ill.time"]
        p.ills = getattr(p, "ills", 0) + 1
        if not p.bot:
            tip = "속이 뒤틀린다. 숲 그늘의 약초를 달여 마시면 낫는다." if kind == "배탈" else \
                "기침이 멎지 않고 열이 끓는다. 곁 사람에게 옮는다. 쑥 연기 곁에서 쉬거나 약탕을 마시자." if kind == "돌림병" else \
                "모기에 물려 오한과 열이 번갈아 온다. 약탕을 마시거나 집에서 푹 쉬자." if kind == "학질" else \
                "독이 퍼져 다리가 붓고 기운이 빠진다. 약탕을 마시거나 침을 맞자." if kind == "뱀독" else \
                "머리가 핑 돌고 기운이 없다. 그늘이나 집에서 쉬며 물을 마시자." if kind == "더위먹음" else \
                "진드기에 물린 자리가 붉게 붓고 열이 끓는다. 약탕을 마시거나 침을 맞고 푹 쉬자." if kind == "진드기열" else \
                "콧물이 흐르고 으슬으슬 떨린다. 불가에서 쉬거나 약초를 달여 마시자."
            p.out.append({"k": "warn", "m": f"{kind}에 걸렸다! {tip}"})
        return True

    def cure(self, p, by=None):
        if not getattr(p, "ill", ""):
            return False
        kind = p.ill
        p.ill, p.ill_t = "", 0.0
        if kind == "돌림병":
            self.plague_cured(p, by)
        if by is not None and by is not p:
            by.ill_cures = getattr(by, "ill_cures", 0) + 1
            if p.bot:
                p.bot.helped[by.id] = p.bot.helped.get(by.id, 0) + 3
            by.out.append({"k": "good", "m": f"{self.label_for(by, p)}의 {kind}이(가) 씻은 듯 나았다. 고맙다며 손을 꼭 잡는다."})
        p.out.append({"k": "good", "m": f"{kind}이(가) 나았다. 몸이 가뿐하다."})
        return True

    def _resting(self, p):
        return bool(self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y) or self.fire_at(p.x, p.y)
                    or (p.action and p.action.get("kind") == "sleep"))

    def _step_sickness(self, dt):
        self._ill_acc += dt
        if self._ill_acc < 2.0:
            return
        step, self._ill_acc = self._ill_acc, 0.0
        mins = step / 60.0
        wet = self.weather in ("rain", "storm")
        winter = self.season == "겨울"
        for p in self.people.values():
            if not p.alive or p.downed or not p.present:
                continue
            ill = getattr(p, "ill", "")
            if not ill:
                if p.warmth < B["ill.cold_warmth"] and (wet or winter) and not self._resting(p) \
                        and self.rng.random() < B["ill.cold_chance"] * mins * self.kimchi_guard(p) * self.sso_guard(p) * self.jsb_guard(p):
                    self.fall_ill(p, "고뿔")
                elif p.bot and self.rng.random() < B["ill.bot_chance"] * mins * self.dg_belly(p):   # 뒷간 (dwitgan.py)
                    self.fall_ill(p, "고뿔" if winter or self.rng.random() < 0.5 else "배탈")
                continue
            p.ill_t = getattr(p, "ill_t", 0.0) - step * (B["ill.rest"] if self._resting(p) else 1.0) * self.clinic_k(p)   # 진료소 (uiwon.py)
            if p.ill_t <= 0:
                self.clinic_cured(p)
                self.cure(p)
                continue
            if p.stamina > B["ill.stamina_cap"]:
                p.stamina = B["ill.stamina_cap"]
            if p.hp > B["ill.hp_floor"]:
                p.hp = max(B["ill.hp_floor"], p.hp - B["ill.hp_per_min"] * mins)
            if ill == "배탈":
                p.hunger = max(0.0, p.hunger - 100.0 / B["person.hunger_drain_secs"] * step * (B["ill.hunger_mult"] - 1))
            else:
                p.warmth = max(0.0, p.warmth - B["ill.chill"] * mins)
