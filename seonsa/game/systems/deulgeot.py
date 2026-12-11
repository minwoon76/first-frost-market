"""들것 (삼백일흔한째 장 "들것").

- 레시피(after 진료소): 들것(장작 2 + 삼베 2 + 끈 2, 돌도끼): 장대 둘 사이에 삼베를 꿰맨다. 출근길 구급대원이 들던 그것.
- 들기(items._use "들것"): 곁 B["dgt.reach"]m 안 쓰러진 사람을 들것에 올린다 (p.deul_on = 그 사람).
  들려 가는 동안은 피가 덜 흘러 숨이 멎기까지 남은 때가 B["dgt.slow"]배로만 준다 (survival 쓰러짐 → deul_bleed).
  드는 사람은 B["dgt.speed"]배로 걷는다. 다시 쓰면 내려놓는다. 드는 사람이 쓰러지면 떨어뜨린다.
- 진료소(368장) 안에 쓰러진 사람은 숨이 멎지 않고, B["dgt.clinic"]초 뒤 체력 B["dgt.hp"]로 깨어난다.
  들것으로 진료소까지 옮기면 산다.
- 기록: deul_carries, deul_saved.
"""
from ..config import B
from ..terrain import dist

STRETCHER = "들것"


class DeulgeotSystem:
    COMMANDS = {}

    def deul_use(self, p):
        """items._use "들것\""""
        cur = self.people.get(getattr(p, "deul_on", None) or -1)
        if cur is not None:
            p.deul_on = None
            cur.deul_by = None
            return p.say(f"{self.label_for(p, cur)}을(를) 들것에서 살며시 내려놓았다.")
        o, bd = None, B["dgt.reach"]
        for q in self.people.values():
            if q is p or not q.downed or not q.present or getattr(q, "deul_by", None):
                continue
            d = dist(q.x, q.y, p.x, p.y)
            if d <= bd:
                o, bd = q, d
        if o is None:
            return p.say("곁에 쓰러진 사람이 없다.")
        p.deul_on = o.id
        o.deul_by = p.id
        p.deul_carries = getattr(p, "deul_carries", 0) + 1
        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 당신을 들것에 올려 옮긴다. 흔들림이 느껴진다..."})
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 쓰러진 {self.label_for(w, o)}을(를) 들것에 싣는다.", p.x, p.y, exclude=(o.id,))
        return p.say(f"{self.label_for(p, o)}을(를) 들것에 실었다. 진료소로 서두르자!", "good")

    def deul_speed(self, p):
        return B["dgt.speed"] if getattr(p, "deul_on", None) else 1.0

    def deul_bleed(self, p, dt):
        """survival: 쓰러진 사람이 숨이 멎기까지 남은 때를 얼마나 줄일지. 진료소면 0."""
        if self.clinic_at(p):
            p.deul_clinic = getattr(p, "deul_clinic", 0.0) + dt
            if p.deul_clinic >= B["dgt.clinic"]:
                p.deul_clinic = 0.0
                p.downed = False
                p.hp = max(p.hp, B["dgt.hp"])
                by = self.people.get(getattr(p, "deul_by", None) or -1)
                if by:
                    by.deul_saved = getattr(by, "deul_saved", 0) + 1
                    by.deul_on = None
                    by.say(f"진료소 짚 침상에서 {self.label_for(by, p)}이(가) 눈을 떴다. 살았다!", "good")
                p.deul_by = None
                p.out.append({"k": "good", "m": "진료소 짚 침상에서 눈을 떴다. 누군가 여기까지 옮겨 주었다. 살았다."})
            return 0.0
        return dt * (B["dgt.slow"] if getattr(p, "deul_by", None) else 1.0)

    def _step_deulgeot(self, dt):
        for p in self.people.values():
            oid = getattr(p, "deul_on", None)
            if not oid:
                continue
            o = self.people.get(oid)
            if not o or not o.downed or p.downed or not p.alive or not p.present:
                p.deul_on = None
                if o:
                    o.deul_by = None
                continue
            o.x, o.y = p.x - 0.6, p.y + 0.3
