"""쑥 (이백스물두째 장 "쑥").

- 봄 풀숲에서 풀을 뜯다 보면 B["ssuk.find"] 확률로 **쑥** B["ssuk.n"]줌을 뜯는다 (들판이든 숲이든).
- 쑥떡(레시피, 쑥 2 + 쌀밥 1, 돌): 찐 밥에 쑥을 넣고 돌로 쳐서 빚는다. 상하지 않고 배가 든든하며 기운 B["ssuk.stamina"].
- 뜸쑥(레시피, 쑥 3, 돌): 쑥을 말려 비벼 솜처럼 뭉친다. 쓰면(food "ssuk_tteum") 배에 뜸을 떠 몸이 데워지고(체온 B["ssuk.warm"]),
  배탈·고뿔이면 B["ssuk.cure"] 확률로 낫는다. 앓지 않아도 체력 B["ssuk.heal"]이 돈다.
- 기록: ssuk_found, ssuk_tteok, ssuk_tteum, ssuk_cured.
"""
from ..config import B

MUG = "쑥"


class SsukSystem:
    COMMANDS = {}

    def ssuk_find(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season != "봄" or self.rng.random() >= B["ssuk.find"]:
            return False
        n = p.add(MUG, int(B["ssuk.n"]))
        if n <= 0:
            return False
        p.ssuk_found = getattr(p, "ssuk_found", 0) + 1
        p.out.append({"k": "got", "m": f"+쑥 {n}", "item": MUG})
        if p.ssuk_found <= 2:
            p.say("향긋한 쑥을 한 줌 뜯었다. 밥과 쳐서 쑥떡을 빚거나, 말려 뜸쑥을 만들면 아플 때 뜸을 뜰 수 있다.", "good")
        return True

    def ssuk_tteok_eat(self, p):
        p.ssuk_tteok = getattr(p, "ssuk_tteok", 0) + 1
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["ssuk.stamina"])

    def ssuk_tteum(self, p):
        p.ssuk_tteum = getattr(p, "ssuk_tteum", 0) + 1
        p.warmth = min(100.0, p.warmth + B["ssuk.warm"])
        ill = getattr(p, "ill", None)
        if ill in ("배탈", "고뿔") and self.rng.random() < B["ssuk.cure"]:
            p.ssuk_cured = getattr(p, "ssuk_cured", 0) + 1
            self.cure(p)
            return p.say(f"배꼽 위에 뜸쑥을 올려 불을 붙였다. 뜨끈한 기운이 속으로 스민다. {ill}이(가) 가라앉았다.", "good")
        p.hp = min(100.0, p.hp + B["ssuk.heal"])
        p.say("뜸을 떴다. 쑥 타는 냄새가 향긋하고 배가 뜨끈하다." + (f" {ill}은(는) 아직 그대로다." if ill else " 몸이 한결 가뿐하다."), "good")
