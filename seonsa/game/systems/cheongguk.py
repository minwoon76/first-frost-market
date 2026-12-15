"""청국장 (이백스물셋째 장 "청국장").

- 띄울 콩(레시피, 콩 3 + 마른풀 1, 토기·불): 콩을 푹 삶아 마른풀(짚)을 깐 토기에 담는다.
- 띄울 콩을 들고 타는 불 곁(B["cg.warm_r"]m)이나 지붕 밑에 있으면 콩이 뜬다. 따뜻하게 B["cg.time"]초를 채우면
  띄울 콩 하나가 **청국장** B["cg.yield"]덩이가 된다. 메주(장독, 몇 날)보다 훨씬 빠른 이틀 장이다.
  다 뜨는 순간 고린내가 퍼져 B["cg.smell"]m 안의 사람이 코를 쥔다.
- 청국장(food "cg"): 끈적한 실이 늘어나는 날 청국장. 먹으면 기운 B["cg.stamina"].
- 청국장찌개(레시피, 청국장 1 + 토기·불, food "cg_jjigae"): 몸이 데워지고 배가 든든하다. 겨울엔 체온 B["cg.winter"] 더.
  김치나 두부가 있으면 하나 넣어 끓여 배가 B["cg.extra"] 더 부르고 기쁨이 크다. 끓는 냄새에 곁의 사람도 군침을 흘린다.
- 기록: cg_made(띄운 콩 수), cg_done(청국장이 된 수), cg_eaten(찌개 먹은 수), cg_smelled(남의 청국장 냄새를 맡은 수).
"""
from ..config import B
from ..terrain import dist

RAW = "띄울 콩"
PASTE = "청국장"
STEW = "청국장찌개"


class CheonggukSystem:
    COMMANDS = {}

    def cg_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name != RAW:
            return
        p.cg_made = getattr(p, "cg_made", 0) + 1
        if p.cg_made <= 2:
            p.say("삶은 콩을 짚 깐 토기에 담았다. 불 곁이나 지붕 밑 따뜻한 데 두면 이틀 만에 진득하게 뜬다.", "good")

    def _cg_warm_here(self, p):
        if self.fire_at(p.x, p.y, B["cg.warm_r"]):
            return True
        return self.in_shelter(p.x, p.y)

    def _cg_smell(self, p, line):
        for o in self.people.values():
            if o is p or not o.active or o.bot or dist(o.x, o.y, p.x, p.y) > B["cg.smell"]:
                continue
            o.cg_smelled = getattr(o, "cg_smelled", 0) + 1
            o.say(line(o), "")

    def _step_cheongguk(self, dt):
        self._cg_acc = getattr(self, "_cg_acc", 0.0) + dt
        if self._cg_acc < 2.0:
            return
        step, self._cg_acc = self._cg_acc, 0.0
        for p in self.people.values():
            if not p.alive or not p.present or p.bot or not p.has(RAW):
                continue
            if not self._cg_warm_here(p):
                continue
            p.cg_warm = getattr(p, "cg_warm", 0.0) + step
            if p.cg_warm < B["cg.time"]:
                continue
            p.cg_warm = 0.0
            p.take(RAW, 1)
            n = p.add(PASTE, int(B["cg.yield"]))
            p.cg_done = getattr(p, "cg_done", 0) + 1
            p.out.append({"k": "got", "m": f"+청국장 {n}", "item": PASTE})
            p.say("토기 뚜껑을 여니 콩에 하얀 실이 끈적하게 늘어난다. 청국장이 떴다! 냄새가 고약하지만 끓이면 구수하다.", "good")
            self._cg_smell(p, lambda o: f"{self.label_for(o, p)} 쪽에서 고린내가 훅 끼친다. 콩 띄웠구나…")

    def cg_eat(self, p):
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["cg.stamina"])

    def cg_jjigae(self, p):
        p.cg_eaten = getattr(p, "cg_eaten", 0) + 1
        if self.season == "겨울":
            p.warmth = min(100.0, p.warmth + B["cg.winter"])
        side = next((k for k in ("김치", "두부") if p.has(k)), None)
        if side:
            p.take(side)
            p.hunger = min(100.0, p.hunger + B["cg.extra"])
            p.joy = max(getattr(p, "joy", 0.0), B["cg.joy"])
            p.say(f"보글보글 끓는 청국장에 {side}을(를) 썰어 넣었다. 구수하고 칼칼하다. 밥 한 그릇이 뚝딱이다.", "good")
        elif p.cg_eaten <= 1:
            p.say("청국장을 풀어 끓였다. 고린내는 어디 가고 구수한 냄새만 남았다. 속이 뜨끈하다.", "good")
        self._cg_smell(p, lambda o: f"{self.label_for(o, p)} 쪽에서 청국장 끓는 냄새가 난다. 군침이 돈다.")
