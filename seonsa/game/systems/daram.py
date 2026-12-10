"""다람쥐 (백쉰째 장 "다람쥐").

- 가을이면 참나무 밑(도토리 자리) 곁에 다람쥐가 바지런히 도토리를 물어 나른다.
  도토리 곁(B["daram.reach"]m)에서 다람쥐 지켜보기(daram_watch): B["daram.see"] 확률로 다람쥐가 도토리를 묻는 자리를 봐 둔다
  (나무에서 B["daram.near"]~B["daram.far"]m, 사람 저장 daram_caches, 많아야 B["daram.max"]곳). 한 번 보면 B["daram.rest"]초 쉰다.
- 겨울에 봐 둔 자리를 파면(daram_dig{i}, B["daram.dig"]m 안) 도토리 B["daram.yield"]을 얻는다. 가을엔 아직 덜 모아 1.
  돌괭이가 없으면 언 땅이라 하나 덜 나온다.
- 기록: daram_watch(본 횟수), daram_dug(판 자리), daram_acorns(얻은 도토리).
"""
import math

from ..config import B
from ..terrain import dist, river_w, river_x


class DaramSystem:
    COMMANDS = {
        "daram_watch": ("_cmd_daram_watch", True),
        "daram_dig": ("_cmd_daram_dig", True),
    }

    def daram_view(self, vx, vy):
        """가을 낮 도토리 자리 곁 다람쥐 (그림용)"""
        if self.season != "가을" or self.dark > 0.5:
            return []
        out = []
        for _, r in self.res_near(vx, vy, 60, kind="acorn"):
            out.append([r.id, round(r.x, 1), round(r.y, 1)])
            if len(out) >= 6:
                break
        return out

    def _cmd_daram_watch(self, p, msg):
        if self.season != "가을":
            return p.say("다람쥐는 가을에 도토리를 묻는다. 가을을 기다리자.")
        near = self.res_near(p.x, p.y, B["daram.reach"], kind="acorn", need_amt=False)
        if not near:
            return p.say("참나무 밑 도토리 자리 곁으로 가자. 다람쥐가 거기 산다.")
        if self.t < getattr(p, "daram_rest", 0.0):
            return p.say("다람쥐가 경계한다. 조금 있다 다시 지켜보자.")
        caches = list(getattr(p, "daram_caches", None) or [])
        if len(caches) >= B["daram.max"]:
            return p.say("봐 둔 다람쥐 굴이 넉넉하다. 겨울에 파 보자.")
        p.daram_rest = self.t + B["daram.rest"]
        p.daram_watch = getattr(p, "daram_watch", 0) + 1
        if self.rng.random() >= B["daram.see"]:
            return p.say("다람쥐가 볼이 불룩해서 달아나더니 덤불 속으로 사라졌다. 놓쳤다.")
        r = near[0][1]
        a, d = self.rng.uniform(0, math.tau), self.rng.uniform(B["daram.near"], B["daram.far"])
        x, y = r.x + math.cos(a) * d, r.y + math.sin(a) * d
        if abs(x - river_x(y)) < river_w(y) / 2 + 2:   # 강 쪽이면 나무 반대편에
            x, y = r.x - math.cos(a) * d, r.y - math.sin(a) * d
        caches.append([round(x, 1), round(y, 1)])
        p.daram_caches = caches
        p.say("볼이 불룩한 다람쥐가 낙엽을 헤치고 도토리를 묻는 걸 봤다! 자리를 기억해 두자. 겨울에 파 보면 한 줌 나온다.", "good")

    def _cmd_daram_dig(self, p, msg):
        caches = list(getattr(p, "daram_caches", None) or [])
        i = msg.get("i")
        if not isinstance(i, int) or not (0 <= i < len(caches)) or dist(p.x, p.y, caches[i][0], caches[i][1]) > B["daram.dig"]:
            return p.say("봐 둔 다람쥐 굴 곁에서 파자.")
        n = int(B["daram.yield"]) if self.season == "겨울" else 1
        if self.season == "겨울" and not p.has("돌괭이"):
            n -= 1
        caches.pop(i)
        p.daram_caches = caches
        p.daram_dug = getattr(p, "daram_dug", 0) + 1
        got = sum(1 for _ in range(max(1, n)) if p.add("도토리"))
        p.daram_acorns = getattr(p, "daram_acorns", 0) + got
        if got:
            p.out.append({"k": "got", "m": f"+도토리 {got}", "item": "도토리"})
        p.say(f"낙엽 밑을 파헤치니 다람쥐가 묻어 둔 도토리가 {got}알 나왔다." + (" 다람쥐야 미안, 고맙다." if self.season == "겨울" else " 아직 덜 모았나 보다. 겨울에 팔 걸."), "good")
