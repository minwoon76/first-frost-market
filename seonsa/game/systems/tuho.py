"""투호 (이백쉰하나째 장 "투호").

- 투호 항아리(레시피, 토기 1 + 돌 2, place "tuho"): 목이 긴 항아리를 마당에 세운다.
- 투호 살(레시피, 대나무 1 → 4): 끝을 다듬은 가는 대살.
- 항아리에서 B["tuho.min"]~B["tuho.max"]m 떨어져 살 B["tuho.arrows"]개를 차례로 던진다 (명령 tuho_throw{id}, B["tuho.time"]초).
  해가 떠 있고 비가 오지 않아야 한다. 살은 다시 주워 오니 닳지 않는다.
- 한 살이 들어갈 확률: B["tuho.base"] + 솜씨×B["tuho.per_skill"] − (멀리 선 만큼)×B["tuho.far"] (0.05~0.9).
  멀리 서서 넣을수록 점수가 크다 (한 살 = 1점, B["tuho.min"]+2m 넘으면 2점).
- 던질 때마다 솜씨가 1 (많아야 B["tuho.skill_cap"]). 넣은 만큼 기쁨, 다 넣으면(전호) 곁(B["tuho.reach"]m) 이웃이 환호하며 같이 기뻐한다.
- 항아리엔 그날 가장 높은 점수와 그 사람 이름이 남는다 (struct inv "오늘", "최고", "최고이"). 넘으면 곁 사람들에게 알린다.
- 기록: tuho_plays, tuho_in(넣은 살), tuho_best(최고 점수), tuho_skill, tuho_jeonho(전호), tuho_tops(그날 으뜸 된 번).
"""
from ..config import B
from ..terrain import CLIFF, WATER, dist

POT = "투호 항아리"
ARROW = "투호 살"


class TuhoSystem:
    COMMANDS = {"tuho_throw": ("_cmd_tuho_throw", True)}

    def _cmd_tuho_throw(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != POT:
            return p.say("투호 항아리를 보고 던진다.")
        d = dist(s.x, s.y, p.x, p.y)
        if d < B["tuho.min"]:   # 곁에서 누르면 두어 걸음 물러서서 던진다
            ax, ay = ((p.x - s.x) / d, (p.y - s.y) / d) if d > 0.05 else (1.0, 0.0)
            nx, ny = s.x + ax * (B["tuho.min"] + 0.1), s.y + ay * (B["tuho.min"] + 0.1)
            if self.cell(nx, ny) in (WATER, CLIFF):
                return p.say(f"너무 가깝다. 항아리에서 {B['tuho.min']:.3g}m는 물러서서 던지자.")
            p.x, p.y, d = nx, ny, B["tuho.min"] + 0.1
        if d > B["tuho.max"]:
            return p.say(f"너무 멀다. 항아리에서 {B['tuho.max']:.3g}m 안에서 던지자.")
        n = int(B["tuho.arrows"])
        if p.inv.get(ARROW, 0) < n:
            return p.say(f"투호 살이 {n}개 있어야 한다. 대나무를 쪼개 다듬자.")
        if self.dark > 0.6:
            return p.say("어두워서 항아리 주둥이가 안 보인다.")
        if self.weather in ("rain", "storm"):
            return p.say("비가 와서 살이 미끄럽다. 그치면 던지자.")
        self._set_action(p, "tuho", B["tuho.time"], {"sid": s.id, "d": round(d, 2)})

    def tuho_chance(self, p, d):
        skill = min(int(B["tuho.skill_cap"]), getattr(p, "tuho_skill", 0))
        c = B["tuho.base"] + skill * B["tuho.per_skill"] - max(0.0, d - B["tuho.min"]) * B["tuho.far"]
        return max(0.05, min(0.9, c))

    def _finish_tuho(self, p, a):
        s = self.structs.get(a.get("sid"))
        if not s or p.inv.get(ARROW, 0) < int(B["tuho.arrows"]):
            return
        d = a.get("d", B["tuho.min"])
        c = self.tuho_chance(p, d)
        n = int(B["tuho.arrows"])
        hit = sum(1 for _ in range(n) if self.rng.random() < c)
        per = 2 if d >= B["tuho.min"] + 2.0 else 1
        score = hit * per
        p.tuho_plays = getattr(p, "tuho_plays", 0) + 1
        p.tuho_in = getattr(p, "tuho_in", 0) + hit
        p.tuho_skill = min(int(B["tuho.skill_cap"]), getattr(p, "tuho_skill", 0) + 1)
        best = getattr(p, "tuho_best", 0)
        if score > best:
            p.tuho_best = score
        joy = B["tuho.joy"] * hit / n * (1.5 if score > best else 1.0)
        p.joy = max(getattr(p, "joy", 0.0), joy)
        far = " 멀찍이 서서 던진 살이라 두 점씩이다." if per == 2 and hit else ""
        if hit == 0:
            msg = "살 네 개가 모두 항아리 주둥이에 맞고 튕겨 나갔다. 아깝다!"
        elif hit == n:
            msg = f"전호! 살 {n}개가 모두 쏙쏙 항아리에 들어갔다. {score}점!{far}"
        else:
            msg = f"살 {n}개 가운데 {hit}개를 넣었다. {score}점.{far}"
        if s.inv.get("오늘") != self.day_no:
            s.inv["오늘"], s.inv["최고"], s.inv["최고이"] = self.day_no, -1, ""
        top = score > s.inv.get("최고", -1)
        if top and score > 0:
            had = s.inv.get("최고이")
            s.inv["최고"], s.inv["최고이"] = score, p.name
            self.structs_changed = True
            p.tuho_tops = getattr(p, "tuho_tops", 0) + 1
            if had and had != p.name:
                msg += f" {had}의 오늘 점수를 넘었다!"
        crowd = []
        if hit == n:
            p.tuho_jeonho = getattr(p, "tuho_jeonho", 0) + 1
            crowd = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                     and dist(o.x, o.y, s.x, s.y) <= B["tuho.reach"]]
            for o in crowd:
                o.joy = max(getattr(o, "joy", 0.0), B["tuho.joy"] * 0.7)
                if o.active:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 투호에서 전호를 했다! 얼씨구, 다들 환호했다."})
            if crowd:
                msg += " 둘러선 이웃들이 얼씨구 환호했다."
        p.say(msg, "good" if hit else "info")
        if top and score > 0:
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 투호에서 {score}점을 냈다. 오늘 으뜸이다.", s.x, s.y, exclude={o.id for o in crowd})
