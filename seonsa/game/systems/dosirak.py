"""도시락 (사백마흔셋째 장 "도시락").

- **도시락**(레시피: 대나무 1 + 쌀밥 1): 대나무 통을 반으로 갈라 밥을 꾹꾹 눌러 담고 뚜껑을 끈으로 묶는다.
  상하지 않아 가방에 넣어 두고 다닌다 (food "keep": 안내가 아무 때나 꺼내 먹지 않는다).
- 먹기(food "dosi"): 배 B 기본 + 가방에 김치가 있으면 하나 곁들여 B["dosi.side"] 더.
  · 집·불에서 B["dosi.far"]m 넘게 떨어진 들에서 낮에 먹으면 **들밥**: 기력이 다 차고 기쁘다(B["dosi.joy"]초) (dosi_out).
    겨울엔 품에 품고 다닌 도시락이라 아직 따뜻해 체온 +B["dosi.warm"].
  · 곁(B["dosi.r"]m) 사람과 한 술씩 나눈다: 저마다 배 +B["dosi.share"], 기쁨, 서로 이름을 안다 (dosi_shared).
- 기록: dosi_made, dosi_eaten, dosi_out, dosi_shared.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

BOX = "도시락"


class DosirakSystem:
    COMMANDS = {}

    def dosi_made(self, p, name):
        if name != BOX:
            return
        p.dosi_made = getattr(p, "dosi_made", 0) + 1
        if p.dosi_made <= 1 and not p.bot:
            p.say("대나무 통에 밥을 꾹꾹 눌러 담고 뚜껑을 끈으로 묶었다. 엄마가 싸 주던 양은 도시락이 생각난다.", "good")

    def dosi_far(self, p):
        """집·불에서 멀리 나와 있나 (들밥)."""
        far = B["dosi.far"]
        if any(struct_role(s.kind) == "shelter" and dist(s.x, s.y, p.x, p.y) < far for s in self.structs.values()):
            return False
        return not any(dist(f.x, f.y, p.x, p.y) < far for f in self.fires.values())

    def dosi_eat(self, p):
        """items._eat 가 부른다 (food "dosi")."""
        p.dosi_eaten = getattr(p, "dosi_eaten", 0) + 1
        side = ""
        if p.has("김치"):
            p.take("김치")
            p.hunger = min(100.0, p.hunger + B["dosi.side"])
            side = " 김치를 곁들이니 밥도둑이다."
        out = self.dark < 0.3 and self.dosi_far(p)
        if out:
            p.dosi_out = getattr(p, "dosi_out", 0) + 1
            p.stamina = 100.0
            p.joy = max(getattr(p, "joy", 0.0), B["dosi.joy"])
            if self.season == "겨울":
                p.warmth = min(100.0, p.warmth + B["dosi.warm"])
        n = 0
        for o in self.people.values():
            if o is p or not o.active or o.downed or dist(o.x, o.y, p.x, p.y) > B["dosi.r"]:
                continue
            o.hunger = min(100.0, o.hunger + B["dosi.share"])
            o.joy = max(getattr(o, "joy", 0.0), B["dosi.joy"] * 0.5)
            o.known.add(p.id)
            p.known.add(o.id)
            n += 1
            if not o.bot:
                o.say(f"{p.name}이(가) 도시락을 열더니 한 술 떠 준다. 꿀맛이다!", "good")
        p.dosi_shared = getattr(p, "dosi_shared", 0) + n
        if out:
            head = "들판 바위에 걸터앉아 도시락 뚜껑을 열었다. 일하다 먹는 들밥은 왜 이리 맛있을까. 힘이 불끈 솟는다."
            if self.season == "겨울":
                head += " 품에 품고 다녀 아직 따뜻하다."
        else:
            head = "도시락을 까먹었다. 멀리 일하러 나가서 먹었으면 더 꿀맛이었을 텐데."
        p.say(head + side + (f" 곁의 {n}명과 한 술씩 나눴다." if n else ""), "good")
