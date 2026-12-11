"""굴렁쇠 (이백아흔두째 장 "굴렁쇠").

- **굴렁쇠**(나뭇가지 3·끈 1): 싸리를 휘어 테를 묶고, 끝이 갈라진 굴렁대로 민다.
- 굴렁쇠를 들고 굴리기(명령 gr_roll, 다시 누르면 멈춤). 굴리는 동안 들판·자갈밭·길에서 걸음이 B["gr.speed"]배.
- 숲(나무뿌리)·물·바위·깊은 눈(B["gr.snow"] 넘게)에 들어서면 테가 걸려 넘어진다 (gr_falls). 어두워도 멈춘다.
- B["gr.joy_m"]m 굴릴 때마다 기쁘다 (B["gr.joy"]). 넘어지지 않고 굴린 가장 긴 거리 gr_best.
- 굴리며 지나가는 곁(B["gr.r"]m) 이웃은 하루 한 번 손뼉 치며 웃는다 (gr_cheers).
- 기록: gr_dist(굴린 거리), gr_best, gr_falls, gr_cheers.
"""
from ..config import B
from ..terrain import WATER, FOREST, CLIFF, ROCK, dist

HOOP = "굴렁쇠"


class GulleongSystem:
    COMMANDS = {"gr_roll": ("_cmd_gr_roll", True)}

    def gr_rolling(self, p):
        return bool(getattr(p, "gr_on", False)) and bool(p.inv.get(HOOP))

    def gr_speed(self, p):
        return B["gr.speed"] if self.gr_rolling(p) else 1.0

    def _gr_rough(self, p):
        c = self.cell(p.x, p.y)
        if c == WATER and not self.on_bridge(p.x, p.y):
            return "물"
        if c == FOREST:
            return "나무뿌리"
        if c in (ROCK, CLIFF):
            return "바위"
        if self.snow_depth() > B["gr.snow"]:
            return "깊은 눈"
        return None

    def _cmd_gr_roll(self, p, msg):
        if self.gr_rolling(p):
            p.gr_on = False
            p.gr_run = 0.0
            return p.say("굴렁쇠를 굴렁대로 탁 세웠다.", "info")
        if not p.inv.get(HOOP):
            return p.say("굴렁쇠가 없다. 나뭇가지(싸리) 셋을 휘어 끈으로 묶자.")
        if self.dark > 0.6:
            return p.say("어두워서 길이 안 보인다. 해 뜨면 굴리자.")
        why = self._gr_rough(p)
        if why:
            return p.say(f"{why} 위에선 굴렁쇠가 안 굴러간다. 들판으로 나가자.")
        p.gr_on = True
        p.gr_run = 0.0
        p.say("굴렁대로 테를 톡 밀자 굴렁쇠가 또르르 구른다. 따라 달리자!", "good")
        return True

    def gr_walked(self, p, d):
        """걸은 만큼 (survival._step_person에서 부른다)."""
        if not getattr(p, "gr_on", False) or d <= 0:
            return
        if not p.inv.get(HOOP):
            p.gr_on = False
            return
        why = self._gr_rough(p) or ("어둠" if self.dark > 0.6 else None)
        if why:
            p.gr_on = False
            p.gr_falls = getattr(p, "gr_falls", 0) + 1
            run = getattr(p, "gr_run", 0.0)
            p.gr_run = 0.0
            if not p.bot:
                p.say(f"{why}에 테가 걸려 굴렁쇠가 데구루루 넘어졌다. 이번엔 {int(run)}m. 들판에서 다시 굴리자.", "info")
            return
        p.gr_dist = getattr(p, "gr_dist", 0.0) + d
        p.gr_run = getattr(p, "gr_run", 0.0) + d
        if p.gr_run > getattr(p, "gr_best", 0.0):
            p.gr_best = p.gr_run
        p.gr_acc = getattr(p, "gr_acc", 0.0) + d
        if p.gr_acc >= B["gr.joy_m"]:
            p.gr_acc = 0.0
            p.joy = max(getattr(p, "joy", 0.0), B["gr.joy"])
        seen = getattr(p, "gr_seen", None)
        if not seen or seen.get("_day") != self.day_no:
            seen = p.gr_seen = {"_day": self.day_no}
        for o in self.people.values():
            if o is p or not o.alive or not o.present or o.downed or o.id in seen:
                continue
            if (o.action and o.action.get("kind") == "sleep") or dist(o.x, o.y, p.x, p.y) > B["gr.r"]:
                continue
            seen[o.id] = 1
            p.gr_cheers = getattr(p, "gr_cheers", 0) + 1
            o.joy = max(getattr(o, "joy", 0.0), B["gr.joy"] * 0.5)
            p.known.add(o.id)
            o.known.add(p.id)
            if not p.bot:
                p.say(f"또르르… {self.label_for(p, o)}이(가) 손뼉 치며 웃는다. \"잘 굴린다!\"", "good")
            if not o.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 굴렁쇠를 굴리며 지나간다. 절로 웃음이 난다."})
