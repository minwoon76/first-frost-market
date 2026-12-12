"""옥수수 (이백한째 장 "옥수수").

- 봄·여름 풀숲에서 풀을 베다 보면 B["oksusu.find"] 확률로 들옥수수 이삭을 찾아 **옥수수씨**(3)를 털어 낸다.
- 밭에 옥수수씨를 심는다 (farming CROPS "옥수수씨", 봄·여름에만): 키 큰 대가 서고 수염 난 이삭이 여문다.
  자람은 조의 B["oksusu.time_mult"]배. 거두면 옥수수 (땅심 따라), 씨는 반쯤 돌려받는다. 땅심을 많이 먹는다(B["oksusu.soil"]).
- 여문 옥수수밭(자람 ≥ B["oksusu.ripe"])은 밤에 **멧돼지**가 내려와 대를 쓰러뜨린다 (밤마다 B["oksusu.raid"] 확률, 포기 반).
  밭 B["oksusu.guard"]m 안에 켜진 모닥불·횃대·원두막이 있거나, 사람이 B["oksusu.watch"]m 안에 있으면 못 온다.
- 옥수수(food "oksusu"): 날로도 먹고, 불에 구우면 구운 옥수수 (배부르고 기쁨).
- 기록: oksusu_seeds, oksusu_harvests, oksusu_lost, oksusu_saved, oksusu_eaten.
"""
from ..config import B
from ..terrain import dist

SEED = "옥수수씨"
CORN = "옥수수"


class OksusuSystem:
    COMMANDS = {}

    def oksusu_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season not in ("봄", "여름") or self.rng.random() >= B["oksusu.find"]:
            return False
        if p.add(SEED, 3) <= 0:
            return False
        p.oksusu_seeds = getattr(p, "oksusu_seeds", 0) + 1
        p.out.append({"k": "got", "m": "+옥수수씨 3", "item": SEED})
        if p.oksusu_seeds <= 2:
            p.say("풀숲에 키 큰 들옥수수가 섞여 있다! 마른 이삭에서 옥수수씨를 털었다. 봄·여름 밭에 심자.", "good")
        return True

    def oksusu_guarded(self, s):
        g = B["oksusu.guard"]
        if any(f.lit and f.fuel > 0 and dist(f.x, f.y, s.x, s.y) <= g for f in self.fires.values()):
            return True
        if any(self.torchpost_lit(t) and dist(t.x, t.y, s.x, s.y) <= g for t in self.structs.values()):
            return True
        if self.hut_near(s.x, s.y, g):
            return True
        return any(p.alive and p.present and dist(p.x, p.y, s.x, s.y) <= B["oksusu.watch"] for p in self.people.values())

    def oksusu_eat(self, p):
        p.oksusu_eaten = getattr(p, "oksusu_eaten", 0) + 1

    def _step_oksusu(self, dt):
        self._oksusu_acc = getattr(self, "_oksusu_acc", 0.0) + dt
        if self._oksusu_acc < 3.0:
            return
        self._oksusu_acc = 0.0
        if self.dark < 0.6:
            return
        night = self.night_index
        for s in list(self.fields()):
            n = s.inv.get(SEED, 0)
            if not n or s.inv.get("자람", 0) < B["oksusu.ripe"] or getattr(s, "_boar_night", None) == night:
                continue
            o = self.people.get(s.owner)
            if self.oksusu_guarded(s):
                if o and getattr(s, "_corn_saved_night", None) != night:
                    s._corn_saved_night = night
                    o.oksusu_saved = getattr(o, "oksusu_saved", 0) + 1
                continue
            s._boar_night = night   # 밤마다 한 번만 굴린다
            if self.rng.random() >= B["oksusu.raid"]:
                continue
            lost = max(1, n // 2)
            s.inv[SEED] = n - lost
            self.structs_changed = True
            if o:
                o.oksusu_lost = getattr(o, "oksusu_lost", 0) + lost
            if n - lost <= 0:
                self._clear_field(s)
                if o and o.active:
                    o.out.append({"k": "warn", "m": "밤새 멧돼지가 옥수수밭을 다 쓰러뜨렸다... 여문 밭 곁엔 불을 피워 두자."})
            elif o and o.active:
                o.out.append({"k": "warn", "m": f"어둠 속 옥수수밭에서 꿀꿀, 우지끈! 멧돼지가 대 {lost}포기를 쓰러뜨렸다. 밭 곁에 모닥불이나 횃대를 켜 두자."})
