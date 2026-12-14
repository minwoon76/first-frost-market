"""강냉이 (칠백열일곱째 장 "강냉이").

- 지핀 불 곁(B["gnc.fire"]m)에서 토기에 마른 옥수수 알을 넣고 뚜껑을 덮는다 (gnc_start: 옥수수 1, 토기는 그대로).
- 귀를 기울인다: B["gnc.first"]초쯤부터 "타닥" 튀기 시작해 점점 잦아졌다가 B["gnc.ready"]초쯤 잦아든다.
  B["gnc.burn"]초를 넘기면 타는 냄새가 난다.
- 내리기 (gnc_take):
  · 한 알도 안 튀었을 때 → 옥수수를 도로 꺼낸다.
  · 튀는 중에 → 튄 만큼만 강냉이 (B["gnc.n"] × 튄 몫), 나머진 덜 튄 알 (버림).
  · 잦아든 뒤 타기 전 → 강냉이 B["gnc.n"]줌 가득. 고소한 냄새에 곁 이웃(봇)이 모여 한 줌씩 얻어 먹고 고마워한다.
  · 타기 시작한 뒤 → 반은 까맣게 탔다. B["gnc.burn"] + B["gnc.lost"]초 넘게 두면 몽땅 탄다 (_step_gangnaengi).
- 불이 꺼지거나 B["gnc.leave"]m 넘게 떠나면 솥은 그대로 식는다 (옥수수 잃음).
- 기록: gnc_made, gnc_good, gnc_burnt, gnc_shared. p.gnc_pot = [불 id, 시작 t] (저장 안 함).
"""
from ..config import B
from ..terrain import dist

CORN, POT, POP = "옥수수", "토기", "강냉이"


class GangnaengiSystem:
    COMMANDS = {"gnc_start": ("_cmd_gnc_start", True), "gnc_take": ("_cmd_gnc_take", True)}

    def _gnc_fire(self, p):
        best = None
        for f in self.fires.values():
            if f.lit and f.fuel > 0:
                d = dist(f.x, f.y, p.x, p.y)
                if d <= B["gnc.fire"] and (best is None or d < best[0]):
                    best = (d, f)
        return best[1] if best else None

    def _cmd_gnc_start(self, p, msg):
        if getattr(p, "gnc_pot", None):
            return p.say("벌써 토기에 옥수수가 들었다. 귀를 기울이자.") or True
        f = self._gnc_fire(p)
        if f is None:
            return p.say("지핀 불 곁으로 가자.") or True
        if not p.inv.get(CORN) or not p.inv.get(POT):
            return p.say("마른 옥수수와 토기가 있어야 한다.") or True
        p.take(CORN, 1)
        p.gnc_pot = [f.id, self.t]
        p.say("토기에 마른 옥수수 알을 털어 넣고 뚜껑을 덮어 불에 올렸다. 귀를 기울이자 — 타닥타닥 튀다가 잦아들면 내린다. 너무 두면 탄다!", "info")
        return True

    def _gnc_finish(self, p, e):
        p.gnc_pot = None
        first, ready, burn = B["gnc.first"], B["gnc.ready"], B["gnc.burn"]
        n = int(B["gnc.n"])
        if e < first:
            p.add(CORN, 1)
            return p.say("뚜껑을 열어 보니 아직 한 알도 안 튀었다. 옥수수를 도로 꺼냈다.") or True
        if e < ready:
            got = max(1, round(n * (e - first) / max(1.0, ready - first)))
            p.add(POP, got)
            p.gnc_made = getattr(p, "gnc_made", 0) + 1
            return p.say(f"너무 일찍 내렸다. 튄 강냉이는 {got}줌뿐, 나머진 딱딱한 생알이다. 타닥 소리가 잦아들 때까지 기다릴걸.", "warn") or True
        if e <= burn:
            got = p.add(POP, n)
            p.gnc_made = getattr(p, "gnc_made", 0) + 1
            p.gnc_good = getattr(p, "gnc_good", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["gnc.joy"])
            shared = 0
            for o in self.people.values():
                if o.bot and o.alive and o is not p and dist(o.x, o.y, p.x, p.y) <= B["gnc.share_r"] and shared < 3:
                    shared += 1
                    o.bot.on_helped_fire(p)
            p.gnc_shared = getattr(p, "gnc_shared", 0) + shared
            tail = f" 고소한 냄새에 이웃 {shared}명이 모여 한 줌씩 집어 먹었다." if shared else ""
            return p.say(f"뚜껑을 여니 하얀 강냉이가 소복이 부풀었다! 강냉이 {got}줌. 고소하다.{tail}", "good") or True
        if e <= burn + B["gnc.lost"]:
            got = p.add(POP, max(1, n // 2))
            p.gnc_made = getattr(p, "gnc_made", 0) + 1
            p.gnc_burnt = getattr(p, "gnc_burnt", 0) + 1
            return p.say(f"앗, 늦었다! 바닥 쪽이 까맣게 탔다. 성한 강냉이는 {got}줌. 소리가 잦아들면 바로 내려야 한다.", "warn") or True
        p.gnc_burnt = getattr(p, "gnc_burnt", 0) + 1
        return p.say("매캐한 연기! 토기 속 옥수수가 몽땅 까맣게 탔다. 타닥 소리가 그쳤을 때 내렸어야 했다.", "bad") or True

    def _cmd_gnc_take(self, p, msg):
        pot = getattr(p, "gnc_pot", None)
        if not pot:
            return p.say("불에 올린 토기가 없다.") or True
        f = self.fires.get(pot[0])
        if f is None or dist(f.x, f.y, p.x, p.y) > B["gnc.fire"] + 1:
            return p.say("불 곁으로 가자.") or True
        return self._gnc_finish(p, self.t - pot[1])

    def _step_gangnaengi(self, dt):
        for p in self.people.values():
            pot = getattr(p, "gnc_pot", None)
            if not pot:
                continue
            f = self.fires.get(pot[0])
            e = self.t - pot[1]
            if f is None or not f.lit or f.fuel <= 0 or dist(f.x, f.y, p.x, p.y) > B["gnc.leave"]:
                p.gnc_pot = None
                p.say("불 곁을 비운 사이 토기가 식어 버렸다. 옥수수는 눅눅해져 못 쓴다.", "warn")
                continue
            if e > B["gnc.burn"] + B["gnc.lost"]:
                self._gnc_finish(p, e)

    def gnc_view(self, p):
        """솥 올렸으면 [지난 초, first, ready, burn, 불 x, 불 y], 아니면 옥수수·토기 들고 B["gnc.show"]m 안 지핀 불이 있으면 [-1, 0, 0, 0, 불 x, 불 y]."""
        if p.bot:
            return None
        pot = getattr(p, "gnc_pot", None)
        if pot:
            f = self.fires.get(pot[0])
            if f is None:
                return None
            return [round(self.t - pot[1], 1), B["gnc.first"], B["gnc.ready"], B["gnc.burn"], round(f.x, 1), round(f.y, 1)]
        if not p.inv.get(CORN) or not p.inv.get(POT):
            return None
        best = None
        for f in self.fires.values():
            if f.lit and f.fuel > 0:
                d = dist(f.x, f.y, p.x, p.y)
                if d <= B["gnc.show"] and (best is None or d < best[0]):
                    best = (d, f)
        if best is None:
            return None
        return [-1, 0, 0, 0, round(best[1].x, 1), round(best[1].y, 1)]
