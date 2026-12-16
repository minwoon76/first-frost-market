"""버섯과 독버섯 (서른다섯째 장 "버섯 따기").

- 숲 나무 밑에 **버섯**(자원 "mushroom")과 빨간 갓에 흰 점이 박힌 **독버섯**(자원 "toadstool")이 섞여 난다
  (core._gen_mushroom, MUSH_ID0). 비가 오면 금세 다시 돋고(B["mush.rain"] 배), 겨울엔 거의 안 난다(B["mush.winter"] 배).
- 버섯은 날로 먹으면 가끔 배탈(items sick_chance), 구우면 **버섯 구이**, 물 토기에 끓이면 **버섯국**(토기는 돌려받는다).
- 독버섯을 먹으면 반드시 크게 탈이 난다 (items food sick_chance 1). 화면의 먹을거리 목록(view foods)엔 넣지 않는다.
- 주민은 낮에 가끔 숲에서 버섯을 따 오는데(bots.mush_maybe), 버섯과 독버섯을 가리지 못한다.
  독버섯을 든 주민은 B["mush.bot_eat_after"] 초 뒤에 그것을 먹고 앓는다 (_step_mushroom).
  그 전에 곁에서 "독버섯이라고 알려 주기"(명령 mush_warn)를 하면 버리고 고마워한다 (mush_warns).
"""
from ..config import B

TOAD = "독버섯"


class MushroomSystem:
    COMMANDS = {
        "mush_warn": ("_cmd_mush_warn", True),
    }

    def init_mushroom(self):
        self._mush_acc = 0.0

    def mush_regrow_mult(self, kind):
        if kind not in ("mushroom", "toadstool"):
            return 1.0
        if self.season == "겨울":
            return B["mush.winter"]
        if self.weather in ("rain", "storm"):
            return B["mush.rain"]
        return 1.0

    def mush_bot_pick(self, p, r):
        """주민이 버섯 자리에서 하나 딴다 (가리지 못한다)."""
        if r.amt < 1:
            return False
        item = "버섯" if r.kind == "mushroom" else TOAD
        if not p.add(item):
            return False
        r.amt -= 1
        if r.regrow_at is None:
            r.regrow_at = self.t + self.regrow_secs(r.kind)
        self.res_changed.add(r.id)
        if item == TOAD:
            p.toad_eat_at = self.t + B["mush.bot_eat_after"]
        return True

    def _cmd_mush_warn(self, p, msg):
        o = self._person_near(p, msg.get("id"), 3.5)
        if not o or not o.inv.get(TOAD):
            return p.say("독버섯을 든 사람 곁에서 알려 줄 수 있다.")
        o.take(TOAD, o.inv[TOAD])
        o.toad_eat_at = None
        p.mush_warns = getattr(p, "mush_warns", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 2
            o.bot.line("mush_thanks")
        o.out.append({"k": "warn", "m": f"{self.label_for(o, p)}이(가) 그건 독버섯이라고 알려 주었다. 빨간 갓에 흰 점... 먹을 뻔했다!"})
        p.say(f"{self.label_for(p, o)}에게 빨간 갓에 흰 점 박힌 건 독버섯이라고 알려 주었다. 냉큼 내다 버린다.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}에게 독버섯을 가려 주었다.", p.x, p.y, exclude=(o,))

    def _step_mushroom(self, dt):
        self._mush_acc += dt
        if self._mush_acc < 2.0:
            return
        self._mush_acc = 0.0
        for p in self.people.values():
            at = getattr(p, "toad_eat_at", None)
            if at is None or not p.bot or not p.alive or p.downed or self.t < at:
                continue
            p.toad_eat_at = None
            if not p.inv.get(TOAD):
                continue
            p.take(TOAD)
            p.hp = max(10.0, p.hp - B["mush.bot_damage"])
            self.fall_ill(p, "배탈", B["ill.time"])
            p.bot.line("mush_sick")
            self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 숲에서 따 온 버섯을 먹고 배를 움켜쥐었다. 독버섯이었다!", p.x, p.y)

    def mush_near(self, x, y, rng):
        return [r for _, r in self.res_near(x, y, rng) if r.kind in ("mushroom", "toadstool") and r.amt >= 1]
