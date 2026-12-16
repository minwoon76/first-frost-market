"""녹각 (이백쉰아홉째 장 "녹각").

- 봄이면 사슴이 묵은 뿔을 떨군다. 봄 풀숲에서 풀을 뜯다 보면 B["nok.find"] 확률로 떨어진 뿔 **녹각**을 줍는다 (nok_find).
  곁(B["nok.deer_r"]m)에 사슴이 있으면 B["nok.deer_k"]배.
- **녹각탕**(레시피, 녹각 1, 토기, 불, 두 그릇): 마시면(food "nokgak") 기운이 가득 차고 체력 B["nok.heal"],
  B["nok.time"]초 동안 몸이 덜 언다 (추위 ×B["nok.cold"], nok_cold → weather).
- 녹각은 귀한 약재라 장날 보부상이 사 간다 (bobusang BUY).
- 기록: nok_found, nok_eaten.
"""
from ..config import B
from ..terrain import dist

HORN = "녹각"


class NokgakSystem:
    COMMANDS = {}

    def nok_find(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season != "봄":
            return False
        k = B["nok.find"]
        if any(a.kind == "deer" and a.hp > 0 and dist(a.x, a.y, p.x, p.y) <= B["nok.deer_r"] for a in self.animals.values()):
            k *= B["nok.deer_k"]
        if self.rng.random() >= k:
            return False
        if p.add(HORN) <= 0:
            return False
        p.nok_found = getattr(p, "nok_found", 0) + 1
        p.out.append({"k": "got", "m": "+녹각", "item": HORN})
        if p.nok_found <= 2:
            p.say("풀숲에 사슴뿔 한 짝이 떨어져 있다! 봄이면 사슴이 묵은 뿔을 떨군다. 달이면 몸을 덥히는 녹각탕이 된다.", "good")
        return True

    def nok_eat(self, p):
        p.nok_eaten = getattr(p, "nok_eaten", 0) + 1
        p.stamina = 100.0
        p.hp = min(100.0, p.hp + B["nok.heal"])
        p.nok_until = self.t + B["nok.time"]
        p.say("뿌연 녹각탕을 후후 불어 마셨다. 뱃속부터 훈훈해지고 기운이 넘친다. 한동안 추위를 덜 탄다.", "good")

    def nok_cold(self, p):
        return B["nok.cold"] if self.t < getattr(p, "nok_until", 0.0) else 1.0

    def nok_left(self, p):
        return max(0.0, getattr(p, "nok_until", 0.0) - self.t)
