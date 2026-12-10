"""고사리 (이백스무째 장 "고사리").

- 봄 풀숲에서 풀을 뜯다 보면 B["gosari.find"] 확률로 **고사리** B["gosari.n"]줄기를 꺾는다. 숲(FOREST) 그늘이면 B["gosari.forest"]배 잘 보인다.
- 날고사리엔 독이 있다: 그냥 먹으면 배탈(items food sick_chance).
- 삶은 고사리(레시피, 고사리 4 + 토기, 불): 데쳐 독을 우려낸다.
- 덕장에 걸면(rack RAW "삶은 고사리" → "말린 고사리") 바람에 말라 **말린 고사리**: 상하지 않아 겨울까지 간다.
- 고사리나물(레시피, 말린 고사리 1 + 토기, 불): 불려 볶은 나물. 먹으면 배가 부르고(food), 겨울·봄에 먹으면
  기운 B["gosari.stamina"]이 솟는다 (철 지난 묵나물의 힘). 들기름이 있으면 한 숟갈 둘러 기쁨이 크다.
- 기록: gosari_found, gosari_boiled, gosari_dried, gosari_eaten.
"""
from ..config import B
from ..terrain import FOREST

FERN = "고사리"
BOILED = "삶은 고사리"
DRIED = "말린 고사리"
NAMUL = "고사리나물"


class GosariSystem:
    COMMANDS = {}

    def gosari_find(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season != "봄":
            return False
        ch = B["gosari.find"] * (B["gosari.forest"] if self.cell(r.x, r.y) == FOREST else 1.0)
        if self.rng.random() >= ch:
            return False
        n = p.add(FERN, int(B["gosari.n"]))
        if n <= 0:
            return False
        p.gosari_found = getattr(p, "gosari_found", 0) + 1
        p.out.append({"k": "got", "m": f"+고사리 {n}", "item": FERN})
        if p.gosari_found <= 2:
            p.say("돌돌 말린 고사리 순이 고개를 내밀었다. 날로는 독이 있으니 삶아서 덕장에 말려 두자.", "good")
        return True

    def gosari_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name == BOILED:
            p.gosari_boiled = getattr(p, "gosari_boiled", 0) + 1
            if p.gosari_boiled <= 2:
                p.say("고사리를 데쳐 찬물에 우렸다. 독이 빠졌다. 덕장에 걸어 바싹 말리면 겨울까지 간다.", "good")

    def gosari_rack_took(self, p, name, n):
        """rack 에서 마른 것을 거둘 때."""
        if name == DRIED and n > 0:
            p.gosari_dried = getattr(p, "gosari_dried", 0) + n

    def gosari_eat(self, p):
        p.gosari_eaten = getattr(p, "gosari_eaten", 0) + 1
        if self.season in ("겨울", "봄"):
            p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["gosari.stamina"])
        if p.has("들기름"):
            p.take("들기름")
            p.joy = max(getattr(p, "joy", 0.0), B["gosari.joy"])
            p.say("고사리나물에 들기름을 한 숟갈 둘렀다. 고소한 냄새에 입맛이 돈다.", "good")
        elif p.gosari_eaten <= 1:
            p.say("말려 둔 고사리를 불려 볶았다. 쫄깃하고 구수하다. 철 지난 묵나물이 기운을 북돋운다.", "good")
