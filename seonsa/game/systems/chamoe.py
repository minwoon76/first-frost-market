"""참외와 원두막 (백일흔한째 장 "원두막").

- 여름 풀숲을 뜯다 보면 B["chamoe.find"] 확률로 개똥참외 씨(참외씨 2)가 나온다 (melon_find).
- 밭에 참외씨를 심어(farming CROPS) 기르면 노란 참외가 열린다. 거두면 참외 = 포기 × B["chamoe.yield"] (땅심 따라), 씨는 반쯤 돌려받는다.
  참외는 달고 시원하다: 먹으면 더위가 B["chamoe.cool"] 식는다 (food "chamoe").
- 참외가 익은(자람 100) 밭엔 밤마다 너구리가 내려와 서리한다: 3초마다 B["chamoe.raid"]×분 확률로 포기 하나를 먹어 치운다.
  밭에서 B["chamoe.guard"]m 안에 **원두막**(place "wondu")이 있거나 사람이 B["chamoe.watch"]m 안에 있으면 오지 않는다.
- 원두막 위(쉼터 반경 B["chamoe.shade"]m)는 그늘이라 땡볕 더위가 B["chamoe.shade_k"]배로 쌓인다 (heat_k).
- 기록: melon_seeds, melon_harvests, melon_lost(너구리 서리), melon_saved(원두막 덕에 지킨 밤).
"""
from ..config import B
from ..terrain import dist

SEED = "참외씨"
HUT = "원두막"


class ChamoeSystem:
    COMMANDS = {}

    def init_chamoe(self):
        self._melon_acc = 0.0
        self._melon_night = None

    def melon_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season != "여름" or self.rng.random() >= B["chamoe.find"]:
            return False
        if p.add(SEED, 2) <= 0:
            return False
        p.melon_seeds = getattr(p, "melon_seeds", 0) + 1
        p.out.append({"k": "got", "m": "+참외씨", "item": SEED})
        if p.melon_seeds <= 2:
            p.say("풀숲에 노란 개똥참외가 굴러다닌다! 씨를 받았다. 밭에 심으면 참외가 열린다.", "good")
        return True

    def hut_near(self, x, y, r):
        return any(s.kind == HUT and dist(s.x, s.y, x, y) <= r for s in self.structs.values())

    def melon_shade(self, p):
        return B["chamoe.shade_k"] if self.hut_near(p.x, p.y, B["chamoe.shade"]) else 1.0

    def melon_eat(self, p):
        p.heat = max(0.0, getattr(p, "heat", 0.0) - B["chamoe.cool"])

    def _step_chamoe(self, dt):
        self._melon_acc += dt
        if self._melon_acc < 3.0:
            return
        step, self._melon_acc = self._melon_acc, 0.0
        if self.dark < 0.6:
            return
        night = self.night_index
        for s in list(self.fields()):
            n = s.inv.get(SEED, 0)
            if not n or s.inv.get("자람", 0) < 100:
                continue
            o = self.people.get(s.owner)
            if self.hut_near(s.x, s.y, B["chamoe.guard"]) or any(
                    p.alive and p.present and dist(p.x, p.y, s.x, s.y) <= B["chamoe.watch"] for p in self.people.values()):
                if o and getattr(s, "_melon_saved_night", None) != night:
                    s._melon_saved_night = night
                    o.melon_saved = getattr(o, "melon_saved", 0) + 1
                continue
            if self.rng.random() >= B["chamoe.raid"] * step / 60.0:
                continue
            s.inv[SEED] = n - 1
            self.structs_changed = True
            if o:
                o.melon_lost = getattr(o, "melon_lost", 0) + 1
            if n - 1 <= 0:
                self._clear_field(s)
                if o and o.active:
                    o.out.append({"k": "warn", "m": "밤새 너구리가 참외밭을 싹 서리해 갔다... 원두막을 짓고 지키자."})
            elif o and o.active:
                o.out.append({"k": "warn", "m": f"어둠 속 참외밭에서 아삭아삭 소리! 너구리가 참외를 먹어 치운다 (남은 포기 {n - 1}). 원두막을 짓자."})
