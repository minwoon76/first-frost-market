"""건빵 (사백여덟째 장 "건빵").

- 건빵(레시피, 가루 2 + 소금 1, 불 곁 → B 없이 6개): 반죽을 얇게 밀어 네모로 잘라 바싹 굽는다. 군대 건빵, 별사탕은 없다.
  먹으면(food "geonppang") 배가 조금 차고, 썩지 않는다.
- 비상식량: 배가 B["gp.auto"] 아래로 떨어졌는데(잠든 사이에도) 가방에 건빵이 있으면 저절로 하나 꺼내 씹는다
  (_step_geonppang, B["gp.every"]초마다 살핀다). 굶어 쓰러지기 전에 버틸 틈을 준다.
- 기록: gp_made, gp_eaten, gp_auto(저절로 꺼내 먹은 수).
"""
from ..config import B, ITEMS

GP = "건빵"


class GeonppangSystem:
    COMMANDS = {}

    def gp_made(self, p, name):
        if name != GP:
            return
        p.gp_made = getattr(p, "gp_made", 0) + 1
        if p.gp_made <= 1 and not p.bot:
            p.say("반죽을 얇게 밀어 네모로 잘라 바싹 구웠다. 군대에서 먹던 건빵이다. 별사탕은 없지만 썩지 않으니 주머니에 넣어 두면 굶을 일은 덜겠다.", "good")

    def gp_eat(self, p):
        """items._eat: food "geonppang"."""
        p.gp_eaten = getattr(p, "gp_eaten", 0) + 1

    def _step_geonppang(self, dt):
        self._gp_acc = getattr(self, "_gp_acc", 0.0) + dt
        if self._gp_acc < B["gp.every"]:
            return
        self._gp_acc = 0.0
        food = (ITEMS.get(GP) or {}).get("food")
        if not food:
            return
        for p in self.people.values():
            if not p.alive or not p.present or p.downed or p.hunger > B["gp.auto"] or not p.has(GP):
                continue
            self._eat(p, GP, food)
            p.gp_auto = getattr(p, "gp_auto", 0) + 1
            if not p.bot:
                p.say("뱃속이 쓰려 주머니 속 건빵을 꺼내 와작와작 씹었다. 조금 살 것 같다." + f" (남은 건빵 {p.inv.get(GP, 0)}개)", "info")
