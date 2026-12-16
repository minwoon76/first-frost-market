"""가죽 갑옷과 청동 투구 (일흔하나째 장 "갑옷과 투구").

- **가죽 갑옷**(가죽을 겹쳐 꿰맨 조끼)과 **청동 투구**를 가방에 지니면 짐승(호랑이·곰·멧돼지·구덩이 호랑이 앞발)에게
  맞을 때 다치는 정도가 준다: 갑옷 B["armor.vest"], 투구 B["armor.helm"] 만큼 (합쳐서 armor_guard 배).
- 막아 낸 만큼 갑옷이 닳는다: 맞을 때마다 "갑옷 닳음"이 B["armor.wear"] 씩 쌓여 100 이 되면 가죽 갑옷이 해져 사라진다.
- 갑옷은 무겁다: 걸음이 B["armor.slow"] 배 (survival 이 armor_speed 를 부른다).
- 기록: armor_blocked(막아 낸 체력 합), armor_worn_out.
"""
from ..config import B

VEST = "가죽 갑옷"
HELM = "청동 투구"


class ArmorSystem:
    def armor_guard(self, p):
        k = 1.0
        if p.inv.get(VEST):
            k -= B["armor.vest"]
        if p.inv.get(HELM):
            k -= B["armor.helm"]
        return max(0.1, k)

    def armor_speed(self, p):
        return B["armor.slow"] if p.inv.get(VEST) else 1.0

    def beast_hit(self, p, dmg):
        """짐승이 사람을 친다: 갑옷·투구가 막은 만큼 덜 다친다. 실제로 깎인 체력을 돌려준다."""
        dmg = self.tkg_dodge(p, dmg)   # 택견 품밟기 (taekkyeon.py)
        dmg = self.shd_block(p, dmg)   # 방패 (bangpae.py)
        k = self.armor_guard(p)
        hurt = dmg * k
        p.hp -= hurt
        self.bone_hit(p, hurt)   # 골절 (bumok.py)
        saved = dmg - hurt
        if saved > 0:
            p.armor_blocked = round(getattr(p, "armor_blocked", 0) + saved, 1)
            if p.inv.get(VEST):
                p.vest_wear = getattr(p, "vest_wear", 0.0) + B["armor.wear"]
                if p.vest_wear >= 100:
                    p.vest_wear = 0.0
                    p.take(VEST)
                    p.armor_worn_out = getattr(p, "armor_worn_out", 0) + 1
                    p.out.append({"k": "warn", "m": "가죽 갑옷이 너덜너덜 해져 떨어져 나갔다. 새로 꿰매자."})
            p.out.append({"k": "info", "m": f"갑옷이 {round(saved)}만큼 막아 냈다."})
        return hurt
