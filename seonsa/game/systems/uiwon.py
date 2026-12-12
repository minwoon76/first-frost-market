"""진료소 (삼백예순여덟째 장 "진료소").

- 발명(invent): 진료소(장작 6 + 진흙 4 + 삼베 2 + 약초 2, 돌도끼; Struct "진료소", place "clinic"):
  흙벽에 삼베 휘장, 짚 침상 둘, 약초 선반. 회사 건너편 동네 의원 그 냄새.
- 진료소 B["clinic.r"]m 안에 머물면
  - 병이 B["clinic.k"]배 빨리 낫는다 (sickness: 쉬면 더 빨리 낫는 것과 곱해진다),
  - 체력이 1분에 B["clinic.heal"]씩 오른다 (앓는 동안에도 바닥 아래로 안 떨어진다).
  - 전기가 들면(전봇대·발전기 곁) 불이 밝고 깨끗해 B["clinic.lit"]배 더.
- 지은 사람은 다른 사람이 자기 진료소에서 나으면 고마움을 받는다 (clinic_patients, 기쁨).
- 기록: clinic_built, clinic_secs, clinic_healed, clinic_patients.
"""
from ..config import B
from ..terrain import dist

CLINIC = "진료소"


class UiwonSystem:
    COMMANDS = {}

    def clinic_built(self, p, name):
        if name != CLINIC:
            return
        p.clinic_built = getattr(p, "clinic_built", 0) + 1
        if p.clinic_built <= 1 and not p.bot:
            p.say("흙벽에 삼베 휘장을 치고 짚 침상 둘을 놓았다. 앓는 사람, 다친 사람 누구든 여기서 쉬어 가게 하자.", "good")

    def clinic_at(self, p):
        for s in self.structs.values():
            if s.kind == CLINIC and dist(s.x, s.y, p.x, p.y) <= B["clinic.r"]:
                return s
        return None

    def clinic_k(self, p):
        """sickness: 진료소 안이면 병이 빨리 낫는다."""
        s = self.clinic_at(p)
        if not s:
            return 1.0
        return B["clinic.k"] * (B["clinic.lit"] if self.grid_near(s.x, s.y) else 1.0)

    def clinic_cured(self, p):
        """sickness: 병이 다 나았다 (진료소 안이었으면 센다)."""
        s = self.clinic_at(p)
        if not s:
            return
        p.clinic_healed = getattr(p, "clinic_healed", 0) + 1
        o = self.people.get(s.owner)
        if o and o is not p:
            o.clinic_patients = getattr(o, "clinic_patients", 0) + 1
            o.joy = max(getattr(o, "joy", 0.0), 60.0)
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 당신 진료소에서 병이 나아 고맙다고 한다."})

    def _step_uiwon(self, dt):
        self._clinic_acc = getattr(self, "_clinic_acc", 0.0) + dt
        if self._clinic_acc < 2.0:
            return
        step, self._clinic_acc = self._clinic_acc, 0.0
        if not any(s.kind == CLINIC for s in self.structs.values()):
            return
        for p in self.people.values():
            if not p.alive or p.downed or not p.present:
                continue
            s = self.clinic_at(p)
            if not s:
                continue
            p.clinic_secs = getattr(p, "clinic_secs", 0.0) + step
            k = B["clinic.lit"] if self.grid_near(s.x, s.y) else 1.0
            if p.hp < 100.0:
                p.hp = min(100.0, p.hp + B["clinic.heal"] * k * step / 60.0)
