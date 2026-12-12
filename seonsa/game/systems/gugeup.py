"""구급상자 (삼백일흔일곱째 장 "구급상자").

- 발명(invent): 구급상자(가죽 1 + 붕대 2 + 약초 2 + 소주 1, 돌도끼; 손에 드는 물건):
  가죽 상자에 붕대와 찧은 약초, 소독할 소주. 회사 탕비실 벽에 걸려 있던 하얀 상자에 빨간 십자 그것.
  만들 때 B["kit.uses"]번 쓸 만큼 찬다. 다 쓰면 붕대 B["kit.refill_band"] + 약초 B["kit.refill_herb"]로 다시 채운다.
- 쓰기(use "구급상자"): 곁(B["kit.reach"]m) 다친 사람(체력 B["kit.hurt"] 밑, 쓰러지지 않은)을 먼저, 없으면 나를.
  체력 B["kit.hp"]를 채우고, B["kit.secs"]초 동안 상처가 덧나지 않아 체력이 B["kit.regen"]배로 돈다.
- 기록: kit_made, kit_uses_n, kit_others, kit_refills, kit_left.
"""
from ..config import B
from ..terrain import dist

KIT = "구급상자"


class GugeupSystem:
    COMMANDS = {}

    def kit_made(self, p, name):
        if name != KIT:
            return
        p.kit_made = getattr(p, "kit_made", 0) + 1
        p.kit_left = max(getattr(p, "kit_left", 0), int(B["kit.uses"]))
        if p.kit_made <= 1 and not p.bot:
            p.say("가죽 상자에 붕대와 찧은 약초, 소독할 소주를 챙겨 넣고 뚜껑에 붉은 십자를 그렸다. 탕비실 벽의 그 하얀 상자.", "good")

    def kit_regen(self, p):
        """survival: 체력 도는 배수."""
        return B["kit.regen"] if getattr(p, "kit_until", 0.0) > self.t else 1.0

    def kit_use(self, p):
        if not p.inv.get(KIT):
            return False
        hurt = [o for o in self.people.values() if o is not p and o.active and not o.downed and o.hp < B["kit.hurt"]
                and dist(o.x, o.y, p.x, p.y) <= B["kit.reach"] + 1.5]   # 곁 사람은 걸으니 조금 넉넉히
        o = min(hurt, key=lambda o: o.hp) if hurt else p
        if o is p and p.hp >= 100:
            return p.say("다친 데가 없다. 구급상자는 아껴 두자.")
        if getattr(p, "kit_left", 0) <= 0:
            nb, nh = int(B["kit.refill_band"]), int(B["kit.refill_herb"])
            if p.inv.get("붕대", 0) < nb or p.inv.get("약초", 0) < nh:
                return p.say(f"구급상자가 비었다. 붕대 {nb}개와 약초 {nh}개로 다시 채우자.")
            p.take("붕대", nb)
            p.take("약초", nh)
            p.kit_left = int(B["kit.uses"])
            p.kit_refills = getattr(p, "kit_refills", 0) + 1
        p.kit_left -= 1
        o.hp = min(100.0, o.hp + B["kit.hp"])
        o.kit_until = self.t + B["kit.secs"]
        p.kit_uses_n = getattr(p, "kit_uses_n", 0) + 1
        if o is p:
            p.say(f"소주로 상처를 닦고 약초를 바른 뒤 붕대를 감았다. 욱신거림이 가라앉는다. (구급상자 {p.kit_left}번 남음)", "good")
        else:
            p.kit_others = getattr(p, "kit_others", 0) + 1
            p.say(f"{self.label_for(p, o)}의 상처를 소주로 닦고 붕대를 감아 주었다. (구급상자 {p.kit_left}번 남음)", "good")
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 상처를 싸매 주었다. 따끔하더니 한결 낫다."})
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 2
            self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}의 상처를 싸매 주었다.", p.x, p.y)
        return True
