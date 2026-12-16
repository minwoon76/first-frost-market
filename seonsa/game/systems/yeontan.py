"""연탄 (사백열다섯째 장 "연탄").

- 연탄(레시피, 석탄 1 + 진흙 1 → 3장, 발명): 석탄 가루에 진흙을 개어 구멍 숭숭 뚫린 틀에 찍어 낸다.
  달동네 골목 연탄 배달 리어카의 그 검은 원통.
- 불에 넣으면(손으로든 장작더미에서든) 한 장이 장작 둘 반 몫(items fuel) 오래 탄다. 석탄 덩이와 달리
  구멍으로 불길이 고르게 올라 매캐한 검은 연기는 없다.
- 다만 연탄가스는 그대로: 연탄이 타는 불(B["ytn.burn"]초 동안 한 장씩)을 지붕 아래 두고 자면 석탄불처럼 머리가 깨진다
  (seoktan.coal_gas 에 ytn_hot).
- 다 탄 연탄은 하얀 **연탄재**가 된다. 불에 새 연탄을 넣을 때 다 탄 것을 집게로 꺼내 가방에 담는다(연탄 갈기),
  또는 "연탄재 꺼내기"(ytn_ash{id}).
- 연탄재를 쓰면(items._use) 얼어붙은 길에 부숴 뿌린다: 반지름 B["ytn.grit_r"]m 가
  B["ytn.grit_secs"]초 동안 빙판이어도 미끄러지지 않는다(binpan.binpan_walked 에 ytn_gritted). 골목 언덕길의 그 연탄재.
- 기록: ytn_made, ytn_burned, ytn_changes, ytn_ash, ytn_grits, ytn_saves.
"""
from ..config import B
from ..terrain import dist

YTN = "연탄"
ASH = "연탄재"


class YeontanSystem:
    COMMANDS = {
        "ytn_ash": ("_cmd_ytn_ash", True),
    }

    def ytn_made(self, p, name):
        """crafting: 연탄을 찍었다."""
        if name == YTN:
            p.ytn_made = getattr(p, "ytn_made", 0) + 1

    def _ytn_grits(self):
        g = getattr(self, "ytn_grit", None)
        if g is None:
            g = self.ytn_grit = []
        return g

    def ytn_fed(self, p, f, item):
        """fire: 불에 연탄이 들어갔다. 다 탄 것이 있으면 꺼내 준다 (연탄 갈기)."""
        if item != YTN:
            return
        if not getattr(f, "ytn_in", 0):
            f.ytn_t = 0.0
        f.ytn_in = getattr(f, "ytn_in", 0) + 1
        if not p:
            return
        p.ytn_burned = getattr(p, "ytn_burned", 0) + 1
        spent = getattr(f, "ytn_spent", 0)
        if spent > 0:
            got = p.add(ASH, spent)
            f.ytn_spent = spent - got
            if got:
                p.ytn_changes = getattr(p, "ytn_changes", 0) + 1
                p.ytn_ash = getattr(p, "ytn_ash", 0) + got
                p.say(f"집게로 다 탄 연탄{'재' if got == 1 else f'재 {got}장'}을 꺼내고 새 연탄을 구멍 맞춰 올렸다. 연탄 갈기다.", "good")
                return
        if p.ytn_burned == 1:
            p.say("구멍 숭숭 뚫린 연탄이 빨갛게 달아오른다. 연기도 없이 은근하게 오래 탄다. 다만 지붕 아래선 연탄가스를 조심하자.", "good")

    def _cmd_ytn_ash(self, p, msg):
        f = self.fires.get(msg.get("id"))
        if not f or dist(f.x, f.y, p.x, p.y) > B["ytn.reach"]:
            return p.say("너무 멀다.")
        spent = getattr(f, "ytn_spent", 0)
        if spent <= 0:
            return p.say("다 탄 연탄이 없다.")
        got = p.add(ASH, spent)
        if not got:
            return p.say("더 들 수 없다.")
        f.ytn_spent = spent - got
        p.ytn_ash = getattr(p, "ytn_ash", 0) + got
        p.say(f"하얗게 다 탄 연탄재 {got}장을 집게로 꺼냈다. 언 길에 부숴 뿌리면 덜 미끄럽다.", "good")

    def ytn_hot(self, x, y):
        """seoktan.coal_gas: 연탄이 타는 불 곁인가."""
        for f in self.fires.values():
            if f.lit and f.fuel > 0 and getattr(f, "ytn_in", 0) > 0 and dist(x, y, f.x, f.y) <= B["coal.smoke_r"]:
                return f
        return None

    def ytn_spread(self, p):
        """items._use "연탄재": 언 길에 부숴 뿌린다."""
        if not p.take(ASH):
            return
        self._ytn_grits().append({"x": p.x, "y": p.y, "until": self.t + B["ytn.grit_secs"]})
        p.ytn_grits = getattr(p, "ytn_grits", 0) + 1
        if self.icy():
            p.say("연탄재를 발로 꾹꾹 부숴 언 길에 뿌렸다. 이제 여기선 미끄러지지 않는다.", "good")
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 언 길에 연탄재를 뿌렸다.", p.x, p.y)
        else:
            p.say("연탄재를 부숴 땅에 뿌렸다. 얼음이 얼면 미끄럼을 막아 줄 것이다.")

    def ytn_gritted(self, p):
        """binpan.binpan_walked: 연탄재 뿌린 길이면 미끄러지지 않는다."""
        for g in self._ytn_grits():
            if self.t < g["until"] and dist(p.x, p.y, g["x"], g["y"]) <= B["ytn.grit_r"]:
                p.ytn_saves = getattr(p, "ytn_saves", 0) + 1
                return True
        return False

    def _step_yeontan(self, dt):
        burn = max(1.0, B["ytn.burn"])
        for f in self.fires.values():
            n = getattr(f, "ytn_in", 0)
            if n <= 0 or not f.lit:
                continue
            f.ytn_t = getattr(f, "ytn_t", 0.0) + dt
            while f.ytn_t >= burn and f.ytn_in > 0:
                f.ytn_t -= burn
                f.ytn_in -= 1
                f.ytn_spent = min(int(B["ytn.max_spent"]), getattr(f, "ytn_spent", 0) + 1)
        g = getattr(self, "ytn_grit", None)
        if g:
            self.ytn_grit = [x for x in g if x["until"] > self.t]

    def ytn_view(self, viewer):
        """가까운 불의 다 탄 연탄 수, 곁의 연탄재 뿌린 자리."""
        near = None
        for f in self.fires.values():
            if getattr(f, "ytn_spent", 0) > 0 and dist(f.x, f.y, viewer.x, viewer.y) <= B["ytn.reach"]:
                near = [f.id, f.ytn_spent]
                break
        grit = [[round(g["x"], 1), round(g["y"], 1)] for g in self._ytn_grits() if self.t < g["until"] and dist(g["x"], g["y"], viewer.x, viewer.y) < 60]
        return near, grit
