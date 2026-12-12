"""참빗과 이 (사백예순일곱째 장 "참빗").

- **이**(p.lice 0~100): 씻지 않은 몸(비누 clean_until·빨래 fresh_until 모두 지남)으로 잠이 들면 그날 밤
  B["lice.base"] 확률로 이가 옮아 붙는다 (lice B["lice.start"]). 이가 있는 사람 곁(B["lice.r"]m)에서 자면 B["lice.spread"] 확률로 옮는다.
- 이는 잘 때 초마다 B["lice.grow"]씩 불어난다. B["lice.itch"] 넘으면 가려워 잠을 설친다 (잠 회복 ×B["lice.rest"]),
  깨어 있을 땐 가끔 머리를 긁적인다.
- 씻은 몸(clean_until·fresh_until 안)이면 초마다 B["lice.wash"]씩 줄어든다.
- **참빗**(레시피: 대나무 1, 돌날): 촘촘한 대나무 빗. 쓰면(_use) 머리를 빗어 이를 B["lice.cut"] 잡는다 (닳지 않음, B["lice.gap"]초에 한 번).
  곁(B["lice.r"]m) 사람의 머리를 빗겨 주면(lice_comb{id}) 그 사람 이를 잡아 주고 둘 다 기쁘고 서로 이름을 안다.
- 기록: lice_got, lice_combs, lice_picked, lice_others, lice_itchy_nights.
"""
from ..config import B
from ..terrain import dist

COMB = "참빗"


class ChambitSystem:
    COMMANDS = {"lice_comb": ("_cmd_lice_comb", True)}

    def lice_of(self, p):
        return getattr(p, "lice", 0.0)

    def lice_itchy(self, p):
        return self.lice_of(p) >= B["lice.itch"]

    def lice_clean(self, p):
        return self.t < getattr(p, "clean_until", 0.0) or self.t < getattr(p, "fresh_until", 0.0)

    def lice_can_fix(self, p):
        """참빗을 들었거나 만들 줄 알거나, 씻을 줄(비누) 알면 이를 털어 낼 수 있다."""
        kn = getattr(p, "knows", set()) or set()
        return p.has(COMB) or COMB in kn or "비누" in kn

    def lice_rest(self, p):
        """sleep: 이가 들끓으면 가려워 잠을 설친다."""
        return B["lice.rest"] if self.lice_itchy(p) else 1.0

    def lice_made(self, p, name):
        if name == COMB and not p.bot and not getattr(p, "lice_comb_made", 0):
            p.lice_comb_made = 1
            p.say("대나무를 가늘게 쪼개 촘촘한 참빗을 엮었다. 할머니가 무릎에 눕혀 머리를 빗겨 주던 그 빗.", "good")

    def _lice_pick(self, o, by):
        if getattr(by, "_lice_gap", -1e9) > self.t - B["lice.gap"]:
            by.say("방금 빗었다. 조금 있다 다시 빗자.")
            return None
        by._lice_gap = self.t
        n = min(self.lice_of(o), B["lice.cut"])
        o.lice = max(0.0, self.lice_of(o) - B["lice.cut"])
        return n

    def lice_use(self, p):
        n = self._lice_pick(p, p)
        if n is None:
            return
        if n <= 0:
            p.say("참빗으로 머리를 곱게 빗었다. 이는 없다. 개운하다.", "info")
            return True
        p.lice_combs = getattr(p, "lice_combs", 0) + 1
        p.lice_picked = getattr(p, "lice_picked", 0) + int(n)
        return p.say("참빗으로 머리를 빗어 이를 잡았다. " + ("이제 하나도 안 가렵다." if p.lice <= 0 else f"아직 남았다 (이 {int(p.lice)})."), "good")

    def _cmd_lice_comb(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not p.has(COMB):
            return p.say("참빗이 있어야 머리를 빗겨 줄 수 있다.")
        if not o or o is p or not o.alive or not o.present or dist(o.x, o.y, p.x, p.y) > B["lice.r"]:
            return p.say("빗겨 줄 사람이 곁에 있어야 한다.")
        before = self.lice_of(o)
        n = self._lice_pick(o, p)
        if n is None:
            return
        p.lice_others = getattr(p, "lice_others", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["lice.joy"])
        o.joy = max(getattr(o, "joy", 0.0), B["lice.joy"])
        p.known.add(o.id)
        o.known.add(p.id)
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            o.bot.chat_maybe("lice", 20)
        else:
            o.say(f"{p.name}이(가) 참빗으로 머리를 빗겨 주었다." + (" 이가 쏙 빠졌다." if before > 0 else " 시원하다."), "good")
        return p.say(f"{o.name}의 머리를 참빗으로 빗겨 주었다." + (f" 이를 {int(n)}만큼 잡았다." if n else " 이는 없었다."), "good")

    def _step_chambit(self, dt):
        self._lice_acc = getattr(self, "_lice_acc", 0.0) + dt
        if self._lice_acc < 1.0:
            return
        step, self._lice_acc = self._lice_acc, 0.0
        sleepers = [o for o in self.people.values() if o.alive and o.present and o.action and o.action.get("kind") == "sleep"]
        for o in self.people.values():
            if not o.alive or not o.present:
                continue
            lice = self.lice_of(o)
            clean = self.lice_clean(o)
            if clean and lice > 0:
                o.lice = lice = max(0.0, lice - B["lice.wash"] * step)
            if o not in sleepers:
                if lice >= B["lice.itch"] and not o.bot:
                    # 재미 시험 84: 참빗을 모르는 14장 사람에게 4분마다 "참빗으로 빗어 내자" — 할 수 없는 일을 되풀이해 조름 → 모르면 하루 한 번 가볍게
                    if self.lice_can_fix(o):
                        if self.rng.random() < step / 240.0:
                            o.say("머리가 근질근질하다. 이가 들끓나 보다. 참빗으로 빗어 내자.", "warn")
                    elif getattr(o, "_lice_nag_day", None) != self.night_index and self.rng.random() < step / 240.0:
                        o._lice_nag_day = self.night_index
                        o.say("머리가 근질근질하다. 이가 붙었나 보다… 촘촘한 빗이나 씻을 거리가 있으면 좋으련만.", "info")
                continue
            if lice > 0 and not clean:
                o.lice = min(100.0, lice + B["lice.grow"] * step)
            if getattr(o, "_lice_night", None) == self.night_index:
                continue
            o._lice_night = self.night_index
            if lice >= B["lice.itch"] and not o.bot:
                o.lice_itchy_nights = getattr(o, "lice_itchy_nights", 0) + 1
            if lice > 0 or clean:
                continue
            got = self.rng.random() < B["lice.base"]
            if not got:
                for q in sleepers:
                    if q is not o and self.lice_itchy(q) and dist(q.x, q.y, o.x, o.y) <= B["lice.r"] and self.rng.random() < B["lice.spread"]:
                        got = True
                        break
            if got:
                o.lice = B["lice.start"]
                if not o.bot:
                    o.lice_got = getattr(o, "lice_got", 0) + 1
