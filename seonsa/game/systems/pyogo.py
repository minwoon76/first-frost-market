"""표고 골목 (이백째 장 "표고 골목").

- 표고목(레시피, place "pyogo"): 참나무 장작 3에 숲에서 딴 버섯 1을 으깨 종균으로 박는다 (돌도끼). 그늘에 비스듬히 세운다.
- 세운 뒤 겨울만 빼고 B["pyogo.grow"]/초씩 균사가 퍼진다 (inv "자람", 100이면 다 퍼짐). 큰 나무 그늘(B["pyogo.shade"]m 안 나무)이면 ×B["pyogo.shade_k"].
- 다 퍼진 표고목은 비가 오는 동안과 비 그친 뒤 B["pyogo.after"]초 사이에 B["pyogo.every"]초마다 표고가 하나씩 돋는다
  (inv "표고", 최대 B["pyogo.cap"]). 겨울엔 안 돋는다. B["pyogo.need_rain"]이 0이면 비 없이도 돋는다 (시험용).
- 주인이 pyogo_take로 딴다. 표고(food "pyogo")는 숲 버섯과 달리 탈이 없다. 날로 먹어도 되고 기운 B["pyogo.stamina"].
- 표고 2와 물 받은 토기를 불에 올리면 표고국 (레시피): 속이 뜨끈하다.
- 기록: pyogo_set, pyogo_picked, pyogo_eaten.
"""
from ..config import B
from ..terrain import dist

LOG = "표고목"
CAP = "표고"


class PyogoSystem:
    COMMANDS = {
        "pyogo_take": ("_cmd_pyogo_take", True),
    }

    def pyogo_built(self, p, name):
        if name == LOG:
            p.pyogo_set = getattr(p, "pyogo_set", 0) + 1
            p.say("참나무 토막에 돌도끼로 구멍을 내고 버섯을 으깨 박았다. 그늘에 비스듬히 세웠다. 균사가 다 퍼지면 비 온 뒤에 표고가 돋는다.", "good")

    def _pyogo_shaded(self, s):
        r = B["pyogo.shade"]
        for rs in self.buckets.values():
            for t in rs:
                if t.kind == "tree" and abs(t.x - s.x) <= r and abs(t.y - s.y) <= r and dist(t.x, t.y, s.x, s.y) <= r:
                    return True
        return False

    def pyogo_wet(self):
        if not B["pyogo.need_rain"]:
            return True
        return self.weather in ("rain", "storm") or self.t - getattr(self, "_pyogo_rain_t", -1e9) <= B["pyogo.after"]

    def _cmd_pyogo_take(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != LOG or dist(p.x, p.y, s.x, s.y) > B["pyogo.reach"]:
            return p.say("표고목 곁에 서야 한다.")
        if not self.may_use(p, s):
            return p.say("남의 표고목이다.")
        n = int(s.inv.get(CAP, 0))
        if n <= 0:
            return p.say("아직 균사가 덜 퍼졌다. 겨울 지나 그늘에서 기다리자." if s.inv.get("자람", 0) < 100 else "아직 표고가 안 돋았다. 비가 오고 나면 돋는다.")
        got = p.add(CAP, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        left = n - got
        if left > 0:
            s.inv[CAP] = left
        else:
            s.inv.pop(CAP, None)
        self.structs_changed = True
        p.out.append({"k": "got", "m": f"+표고 {got}", "item": CAP})
        p.pyogo_picked = getattr(p, "pyogo_picked", 0) + got
        if p.pyogo_picked <= got * 2:
            p.say(f"갓이 거북등처럼 갈라진 표고 {got}송이를 땄다. 숲 버섯과 달리 내가 기른 것이라 탈 걱정이 없다.", "good")
        return True

    def pyogo_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name == "표고국":
            p.pyogo_guk = getattr(p, "pyogo_guk", 0) + 1

    def pyogo_eat(self, p):
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["pyogo.stamina"])
        p.pyogo_eaten = getattr(p, "pyogo_eaten", 0) + 1

    def _step_pyogo(self, dt):
        if self.weather in ("rain", "storm"):
            self._pyogo_rain_t = self.t
        self._pyogo_acc = getattr(self, "_pyogo_acc", 0.0) + dt
        if self._pyogo_acc < 5.0:
            return
        step, self._pyogo_acc = self._pyogo_acc, 0.0
        if self.season == "겨울":
            return
        wet = self.pyogo_wet()
        for s in self.structs.values():
            if s.kind != LOG:
                continue
            g = s.inv.get("자람", 0.0)
            if g < 100:
                k = B["pyogo.shade_k"] if self._pyogo_shaded(s) else 1.0
                ng = min(100.0, g + B["pyogo.grow"] * k * step)
                s.inv["자람"] = round(ng, 2)
                if int(ng) // 25 != int(g) // 25:
                    self.structs_changed = True
                if ng >= 100:
                    o = self.people.get(s.owner)
                    if o and o.active and not o.bot:
                        o.out.append({"k": "good", "m": "표고목에 하얀 균사가 다 퍼졌다. 비 온 뒤면 표고가 돋는다."})
                continue
            if not wet or s.inv.get(CAP, 0) >= B["pyogo.cap"]:
                continue
            acc = s.inv.get("돋음", 0.0) + step
            if acc >= B["pyogo.every"]:
                acc = 0.0
                s.inv[CAP] = s.inv.get(CAP, 0) + 1
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and not o.bot and s.inv[CAP] == 1:
                    o.out.append({"k": "good", "m": "비를 맞은 표고목에 갈색 표고가 봉긋 돋았다."})
            s.inv["돋음"] = round(acc, 1)
