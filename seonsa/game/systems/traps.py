"""호랑이 함정 (열셋째 장 "호랑이 덫").

- 함정(Struct kind "함정", recipes.json place "trap")은 불빛에서 B["trap.light_gap"] m 넘게 떨어진 곳에만 판다
  (불빛 안으로는 호랑이가 오지 않으니까).
- 생고기를 미끼로 넣으면(trap_bait, 짐 inv "미끼") 밤에 배회하던 호랑이가 B["trap.lure_range"] 안이면 냄새를 맡고
  함정으로 간다. 닿으면 빠진다: 상태 "trapped", B["trap.hold"] 초 동안 움직이지 못한다.
- 빠진 호랑이는 바짝 붙은 사람(B["trap.swipe_range"])을 앞발로 친다. 돌창(3m)·활로 멀찍이서 잡는다.
  맞아도 도망가지 못한다. 시간이 다 되면 함정을 부수고 달아난다 (함정이 없어진다).
- 잡으면: 가죽은 마지막에 찌른 사람, 함정 주인은 trap_kills, 곁에서 거든 사람은 tiger_helps.
- 호랑이 가죽을 가진 사람이 밤 불가에서 이야기하면 호랑이 이야기가 된다 (stories.py 가 tiger_tale 을 부른다).
"""
import math

from ..config import B
from ..terrain import dist, WRECK

TRAP = "함정"


class TrapSystem:
    COMMANDS = {
        "trap_bait": ("_cmd_trap_bait", True),
    }

    def traps(self):
        return [s for s in self.structs.values() if s.kind == TRAP]

    def trap_check_place(self, p):
        if dist(p.x, p.y, *WRECK) < B["trap.light_gap"] + 6:
            return "열차 칸 곁은 호랑이가 돌아 다니지 않는다. 숲 쪽 길목에 파자."
        for f in self.fires.values():
            if dist(f.x, f.y, p.x, p.y) < B["trap.light_gap"]:
                return f"함정은 불에서 {int(B['trap.light_gap'])}m 넘게 떨어진, 호랑이가 다니는 곳에 파야 한다."
        return None

    def _cmd_trap_bait(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != TRAP:
            return p.say("함정 곁에서 미끼를 놓을 수 있다.")
        if s.inv.get("미끼", 0) >= 1:
            return p.say("미끼가 이미 놓여 있다.")
        if not p.take("생고기"):
            return p.say("미끼로 쓸 생고기가 없다.")
        s.inv["미끼"] = 1
        self.structs_changed = True
        p.baits = getattr(p, "baits", 0) + 1
        p.say("함정 위에 생고기를 얹었다. 밤이 되면 냄새가 퍼진다.", "good")
        return True

    # ── 호랑이 쪽 (tiger.py 가 부른다) ──
    def tiger_lure(self, tg):
        """배회하는 호랑이가 미끼 냄새를 맡는다: 가장 가까운 미끼 함정"""
        best, bd = None, B["trap.lure_range"]
        for s in self.traps():
            if s.inv.get("미끼", 0) < 1 or getattr(s, "tiger", None) or getattr(tg, "lure_skip", {}).get(s.id, 0) > self.t:
                continue
            d = dist(s.x, s.y, tg.x, tg.y)
            if d < bd:
                best, bd = s, d
        return best

    def step_tiger_lured(self, tg, dt):
        s = self.structs.get(getattr(tg, "lure", None))
        if not s or s.inv.get("미끼", 0) < 1:
            tg.state, tg.lure = "prowl", None
            return
        d = self._tiger_move(tg, s.x, s.y, B["tiger.approach_speed"], dt)
        best = getattr(tg, "lure_best", None)
        if best is None or d < best[0] - 0.5:
            tg.lure_best = (d, self.t)
        elif self.t - best[1] > 12:   # 불빛·열차 칸에 막혀 못 다가간다: 미끼를 포기하고 다시 배회 (한동안 이 함정은 안 본다)
            tg.state, tg.lure, tg.lure_best = "prowl", None, None
            tg.lure_skip = {**getattr(tg, "lure_skip", {}), s.id: self.t + 300}
            return
        if d is not None and d < B["trap.catch_dist"]:
            s.inv["미끼"] = 0
            s.tiger = tg.id
            tg.state, tg.trap, tg.lure_best = "trapped", s.id, None
            tg.x, tg.y = s.x, s.y
            tg.state_t = self.t + B["trap.hold"]
            self.structs_changed = True
            owner = self.people.get(s.owner)
            if owner:
                owner.trap_catches = getattr(owner, "trap_catches", 0) + 1
                if owner.action and owner.action.get("kind") == "sleep":   # 울부짖음에 잠이 깬다
                    owner.action = None
                if owner.active:
                    owner.out.append({"k": "danger", "m": "함정에 호랑이가 빠졌다! 오래 못 버틴다. 창이나 활을 들고 가자 (바짝 붙지 말 것)",
                                      "snd": "roar", "x": s.x, "y": s.y})
            self.broadcast("어둠 속에서 호랑이가 구덩이에 빠져 울부짖는다!", "sound", s.x, s.y, B["trap.call_range"], snd="roar")

    def step_tiger_trapped(self, tg, dt):
        s = self.structs.get(getattr(tg, "trap", None))
        if not s:
            tg.state, tg.trap = "prowl", None
            return
        tg.x, tg.y = s.x, s.y
        near, nd = None, B["trap.swipe_range"]
        for p in self.people.values():
            if p.active and not p.downed:
                d = dist(p.x, p.y, tg.x, tg.y)
                if d < nd:
                    near, nd = p, d
        if near:
            tg.facing = math.atan2(near.y - tg.y, near.x - tg.x)
            if self.t >= tg.cool:
                tg.cool = self.t + B["tiger.bite_cooldown"]
                self.beast_hit(near, B["trap.swipe_damage"])
                near.action = None
                near.out.append({"k": "hurt", "m": "구덩이 속 호랑이의 앞발에 맞았다! 한 걸음 물러서서 찌르자.", "snd": "hit"})
                if near.hp <= 0:
                    self._down(near, "호랑이")
        if self.t >= tg.state_t:   # 함정을 부수고 달아난다
            self.structs.pop(s.id, None)
            self.structs_changed = True
            tg.trap = None
            tg.state, tg.state_t = "flee", self.t + 10
            tg.flee_from = (s.x, s.y)
            self.broadcast("호랑이가 함정을 부수고 달아났다...", "sound", s.x, s.y, B["trap.call_range"], snd="roar")

    def tiger_killed_in_trap(self, killer, tg):
        s = self.structs.get(getattr(tg, "trap", None))
        if not s:
            return
        s.tiger = None
        self.structs_changed = True
        owner = self.people.get(s.owner)
        if owner:
            owner.trap_kills = getattr(owner, "trap_kills", 0) + 1
        for p in self.people.values():
            if p is not killer and p.active and dist(p.x, p.y, s.x, s.y) < B["trap.help_range"]:
                p.tiger_helps = getattr(p, "tiger_helps", 0) + 1
                p.out.append({"k": "good", "m": f"함께 호랑이를 잡았다! {self.label_for(p, killer)}이(가) 마지막 창을 찔렀다."})
                if p.bot:
                    p.bot.helped[killer.id] = p.bot.helped.get(killer.id, 0) + 2

    def tiger_tale(self, p, listeners):
        """호랑이 가죽을 가진 사람의 불가 이야기: 듣는 이들이 이름을 기억하고, 마을 없는 주민은 따라 살고 싶어 한다"""
        if not p.has("호랑이 가죽") and not getattr(p, "kills", 0):   # 가죽을 잃었어도 잡은 사람은 이야기할 수 있다
            return False
        p.tiger_tales = getattr(p, "tiger_tales", 0) + 1
        v = self.villages.get(getattr(p, "village", None))
        joined = []
        for o in listeners:
            o.known.add(p.id)
            if v and o.bot and not getattr(o, "village", None) and o.id not in v["banned"] and self.rng.random() < B["trap.tale_join"]:
                v["members"].add(o.id)
                o.village = v["id"]
                joined.append(o)
                self.structs_changed = True
        more = f" {', '.join(self.label_for(p, o) for o in joined)}이(가) '{v['name']}'에 살겠다고 한다!" if joined else ""
        p.say(f"호랑이를 잡은 밤 이야기를 들려주었다. 다들 숨을 죽이고 들었다.{more}", "good")
        return True
