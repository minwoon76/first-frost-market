"""딸꾹질 (오백여덟째 장 "딸꾹질").

- 몹시 배고플 때(배 < B["hic.hungry"]) 허겁지겁 먹거나, B["hic.rush"]초 안에 잇달아 먹으면 B["hic.chance"]로 딸꾹질이 난다
  (hic_ate, items._eat). B["hic.secs"]초 동안 딸꾹거려 손일(줍기)이 B["hic.slow"]배 굼뜨다. 그러다 저절로 멎는다.
- 멎게 하는 옛 방법:
  - 숨 참기 (hic_hold): B["hic.hold"] 확률. 기력 B["hic.hold_cost"]. B["hic.hold_gap"]초에 한 번.
  - 물 마시기 (hic_drink): 물 토기를 지녔거나 강가면 B["hic.drink"] 확률. 같은 사이.
  - 이웃에게 놀래 달라기 (hic_ask{id}): 아는 주민이 몰래 다가와 "왁!" B["hic.scare"] 확률.
- 주민도 가끔 딸꾹질을 한다 (B["hic.bot_chance"]/분, 사람이 곁에 있을 때만). 곁에서 "왁!" 놀래 주면(hic_scare{id}) 멎고 정 1, 둘 다 웃는다.
- 기록: hic_n(딸꾹질 난 번), hic_cured(내 손으로 멎게 한 번), hic_scares(이웃 놀래 준 번), hic_until·hic_eat_t·hic_try_t(저장 안 함).
"""
from ..config import B
from ..terrain import dist, river_x, river_w


class TtalkkukSystem:
    COMMANDS = {"hic_hold": ("_cmd_hic_hold", True), "hic_drink": ("_cmd_hic_drink", True),
                "hic_ask": ("_cmd_hic_ask", True), "hic_scare": ("_cmd_hic_scare", True)}

    def hic_on(self, p):
        return getattr(p, "hic_until", 0.0) > self.t

    def hic_slow(self, p):
        return B["hic.slow"] if self.hic_on(p) else 1.0

    def _hic_start(self, p):
        p.hic_until = self.t + B["hic.secs"]
        if not p.bot:
            p.hic_n = getattr(p, "hic_n", 0) + 1
            p.say("딸꾹! …딸꾹! 딸꾹질이 시작됐다. 손이 자꾸 들썩인다.", "warn")

    def hic_ate(self, p, hunger_before):
        if p.bot or self.hic_on(p):
            return
        rush = self.t - getattr(p, "hic_eat_t", -1e9) < B["hic.rush"]
        p.hic_eat_t = self.t
        if (hunger_before < B["hic.hungry"] or rush) and self.rng.random() < B["hic.chance"]:
            self._hic_start(p)

    def _hic_end(self, p, how):
        p.hic_until = 0.0
        if how:
            p.hic_cured = getattr(p, "hic_cured", 0) + 1

    def hic_view(self, p):
        return max(0, int(getattr(p, "hic_until", 0.0) - self.t)) if self.hic_on(p) else 0

    def hic_water(self, p):
        return bool(p.inv.get("물 토기")) or abs(p.x - river_x(p.y)) < river_w(p.y) / 2 + 4

    def _hic_bot_near(self, p, hic, rng=None):
        best, bd = None, rng or B["hic.r"] * 3
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known or self.hic_on(o) != hic:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def hic_ask_to(self, p):
        return self._hic_bot_near(p, False) if self.hic_on(p) else None

    def hic_scare_to(self, p):
        return None if p.bot else self._hic_bot_near(p, True, 25.0)

    def _hic_try(self, p):
        if not self.hic_on(p):
            p.say("딸꾹질을 하고 있지 않다.")
            return False
        if self.t - getattr(p, "hic_try_t", -1e9) < B["hic.hold_gap"]:
            p.say("딸꾹! …숨이 아직 가쁘다. 조금 있다 다시 해 보자.")
            return False
        p.hic_try_t = self.t
        return True

    def _cmd_hic_hold(self, p, msg):
        if not self._hic_try(p):
            return None
        p.stamina = max(0.0, p.stamina - B["hic.hold_cost"])
        if self.rng.random() < B["hic.hold"]:
            self._hic_end(p, True)
            p.say("흡! 볼이 빨개지도록 숨을 참았다… 푸하! 딸꾹질이 멎었다.", "good")
        else:
            p.say("흡… 딸꾹! 숨을 참다 터지고 말았다.", "info")
        return True

    def _cmd_hic_drink(self, p, msg):
        if not self.hic_water(p):
            return p.say("마실 물이 곁에 없다. 물 토기를 들거나 강가로 가자.")
        if not self._hic_try(p):
            return None
        if self.rng.random() < B["hic.drink"]:
            self._hic_end(p, True)
            p.say("허리를 굽혀 물을 거꾸로 꼴깍꼴깍 일곱 모금… 딸꾹질이 멎었다.", "good")
        else:
            p.say("꼴깍꼴깍… 딸꾹! 물만 배부르게 먹었다.", "info")
        return True

    def _cmd_hic_ask(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["hic.r"]:
            return p.say("놀래 줄 이웃이 곁에 없다.")
        if not self._hic_try(p):
            return None
        if self.rng.random() < B["hic.scare"]:
            self._hic_end(p, True)
            p.say(f"{o.name}이(가) 딴청을 피우다 등 뒤에서 \"왁!\" 깜짝이야! …어? 딸꾹질이 멎었다. 둘이 한참 웃었다.", "good")
            p.joy = max(getattr(p, "joy", 0.0), B["hic.joy"])
        else:
            p.say(f"{o.name}: \"왁!\" …딸꾹! \"하하, 너무 대놓고 했나?\"", "info")
        return True

    def _cmd_hic_scare(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not self.hic_on(o) or dist(o.x, o.y, p.x, p.y) > B["hic.r"]:
            return p.say("딸꾹질하는 이웃이 곁에 없다.")
        self._hic_end(o, False)
        p.hic_scares = getattr(p, "hic_scares", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["hic.joy"])
        if isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.say(f"살금살금 {o.name} 뒤로 다가가 \"왁!\" {o.name}: \"으악! …어? 딸꾹질이 멎었네! 고마워, 근데 간 떨어질 뻔했어!\"", "good")
        return True

    def _step_ttalkkuk(self, dt):
        self._hic_acc = getattr(self, "_hic_acc", 0.0) + dt
        if self._hic_acc < 5.0:
            return
        step, self._hic_acc = self._hic_acc, 0.0
        humans = [q for q in self.people.values() if not q.bot and q.alive and q.present]
        if not humans:
            return
        for o in self.people.values():
            if o.bot and o.alive and o.active and not o.downed and not self.hic_on(o) \
                    and any(dist(o.x, o.y, q.x, q.y) < 30 for q in humans) and self.rng.random() < B["hic.bot_chance"] * step / 60.0:
                self._hic_start(o)
                self.broadcast(f"{o.name}: \"딸꾹! …딸꾹! 아이고, 누가 좀 놀래 줘!\"", "info", o.x, o.y, 15)
            elif not o.bot and getattr(o, "hic_until", 0.0) and not self.hic_on(o):
                o.hic_until = 0.0
                if o.alive:
                    o.say("…어? 딸꾹질이 어느새 멎었다.", "info")
