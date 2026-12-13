"""곤줄박이 (육백쉰째 장 "곤줄박이").

- 가을·겨울 낮, 나무 곁(B["gjb.tree"]m 안)에서 손바닥에 잣·도토리·열매 한 알을 올려 내민다 (gjb_hold).
  B["gjb.wait"]초 동안 꼼짝 않고(B["gjb.still"]m 넘게 움직이면 날아간다) 기다리면
  등이 주황빛인 곤줄박이가 손바닥에 내려앉아 한 알을 물고 간다 (gjb_lands). 하루 B["gjb.per_day"]번.
  기쁨 B["gjb.joy"]초, 외로움 −B["gjb.ease"].
- B["gjb.know"]번 내려앉으면 곤줄박이가 나를 안다 (gjb_known, 저장): 그 뒤로는 B["gjb.wait_known"]초만 기다리면 온다.
- 나를 아는 곤줄박이는 가을·겨울 낮에 호랑이가 B["gjb.tiger"]m 안에 오면 찌찌찌 시끄럽게 울어 알려 준다
  (_step_gonjul, B["gjb.warn_gap"]초에 한 번, gjb_warns).
- 기록: gjb_lands, gjb_known, gjb_warns.
"""
from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist

SEEDS = ("잣", "도토리", "열매")


class GonjulSystem:
    COMMANDS = {"gjb_hold": ("_cmd_gjb_hold", True)}

    def gjb_season(self):
        return self.season in ("가을", "겨울") and (self.t % CYCLE) < DAY_LEN and self.dark < 0.4

    def _gjb_tree(self, x, y):
        near = self.res_near(x, y, B["gjb.tree"], kind="tree")
        return near[0][1] if near else None

    def _gjb_seed(self, p):
        for k in SEEDS:
            if p.inv.get(k):
                return k
        return None

    def _gjb_wait(self, p):
        return B["gjb.wait_known"] if getattr(p, "gjb_known", 0) else B["gjb.wait"]

    def _gjb_left(self, p):
        if getattr(p, "gjb_day", None) != self.day_no:
            return int(B["gjb.per_day"])
        return max(0, int(B["gjb.per_day"]) - getattr(p, "gjb_n", 0))

    def _cmd_gjb_hold(self, p, msg):
        if not self.gjb_season():
            return p.say("곤줄박이는 가을·겨울 낮에 먹이를 찾아 내려온다.") or True
        if getattr(p, "gjb", None):
            return p.say("손바닥을 내밀고 있다. 꼼짝 말자…") or True
        if not self._gjb_tree(p.x, p.y):
            return p.say("나무 곁으로 가서 손을 내밀자.") or True
        if self._gjb_left(p) <= 0:
            return p.say("곤줄박이들이 오늘은 배가 부르다. 내일 또 오자.") or True
        seed = self._gjb_seed(p)
        if not seed:
            return p.say("손바닥에 올릴 잣·도토리·열매가 없다.") or True
        p.gjb = {"x": p.x, "y": p.y, "t": self.t, "seed": seed}
        p.say(f"손바닥에 {seed} 한 알을 올려 가만히 내밀었다. 숨도 죽이고… 꼼짝 말자.")
        return True

    def _gjb_land(self, p):
        g = p.gjb
        p.gjb = None
        if not p.take(g["seed"], 1):
            return
        if getattr(p, "gjb_day", None) != self.day_no:
            p.gjb_day, p.gjb_n = self.day_no, 0
        p.gjb_n += 1
        p.gjb_lands = getattr(p, "gjb_lands", 0) + 1
        p.gjb_land_t = self.t
        p.joy = max(getattr(p, "joy", 0.0), B["gjb.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["gjb.ease"])
        if not getattr(p, "gjb_known", 0) and p.gjb_lands >= int(B["gjb.know"]):
            p.gjb_known = 1
            p.out.append({"k": "good", "m": f"곤줄박이가 이제 나를 안다. 손만 내밀면 바로 날아온다. 호랑이가 오면 찌찌찌 알려 줄 거다."})
            self.chr_add(f"{p.name}의 손바닥에 곤줄박이가 스스럼없이 내려앉는다")
        p.out.append({"k": "good", "m": f"폴짝! 등이 주황빛인 곤줄박이가 손가락에 내려앉았다. 발톱이 간질간질… {g['seed']}을(를) 콕 물고 포르르 날아간다."})

    def _step_gonjul(self, dt):
        self._gjb_acc = getattr(self, "_gjb_acc", 0.0) + dt
        if self._gjb_acc < 1.0:
            return
        self._gjb_acc = 0.0
        on = self.gjb_season()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            g = getattr(p, "gjb", None)
            if g:
                if not on or dist(g["x"], g["y"], p.x, p.y) > B["gjb.still"]:
                    p.gjb = None
                    p.out.append({"k": "warn", "m": "움찔하는 바람에 곤줄박이가 포르르 날아가 버렸다. 꼼짝 말아야 한다."})
                elif self.t - g["t"] >= self._gjb_wait(p):
                    self._gjb_land(p)
            if not on or not getattr(p, "gjb_known", 0):
                continue
            if self.t - getattr(p, "gjb_warn_t", -1e9) < B["gjb.warn_gap"]:
                continue
            for tg in self.tigers.values():
                if tg.state in ("home", "trapped") or dist(tg.x, tg.y, p.x, p.y) > B["gjb.tiger"]:
                    continue
                p.gjb_warn_t = self.t
                p.gjb_warns = getattr(p, "gjb_warns", 0) + 1
                p.out.append({"k": "danger", "m": "찌찌찌찌! 곤줄박이가 나뭇가지에서 요란하게 운다. 가까이 호랑이가 있다! 불가나 집 쪽으로 물러서자."})
                break

    def gjb_view(self, p):
        """[나무 곁, 기다리는 중(남은 초|-1), 오늘 남은 번, 나를 아나, 막 앉았나(5초), 나무 x, 나무 y]."""
        if p.bot or not self.gjb_season():
            return None
        tr = self._gjb_tree(p.x, p.y)
        g = getattr(p, "gjb", None)
        left = max(0.0, self._gjb_wait(p) - (self.t - g["t"])) if g else -1
        return [1 if tr else 0, round(left, 1), self._gjb_left(p), getattr(p, "gjb_known", 0),
                1 if self.t - getattr(p, "gjb_land_t", -99.0) < 5.0 else 0,
                round(tr.x, 1) if tr else None, round(tr.y, 1) if tr else None]
