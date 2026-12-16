"""연못과 연꽃 (이백열두째 장 "연꽃").

- 여름·가을 강가 풀숲(강물에서 B["yeon.near"]m 안, yeon_bank)을 베다 보면 B["yeon.find"] 확률로 **연근** 1을 캔다.
- 연못(레시피, place "pond"): 돌괭이로 땅을 파고 돌 4로 둘레를 두른다. 빗물이 고인다.
- 연 심기(yeon_plant{id}): 내 연못에 연근 1을 묻는다 (inv "연", "자람"). 겨울만 빼고 B["yeon.grow"]/초씩 자란다.
  다 자란 연못엔 여름 내내 분홍 연꽃이 핀다 (그림·wx 아님: inv 자람 100 + 여름).
- 연 거두기(yeon_take{id}, 주인): 여름엔 넓은 **연잎** 1 (하루 한 번), 가을엔 진흙에서 **연근** B["yeon.roots"] (해마다 한 번).
- 연잎밥(레시피, 쌀 2 + 연잎 1, 토기, 불, 2덩이): 연잎에 싸서 찐 밥. 향긋하고 든든하다.
- 연꽃 구경: 여름 낮에 꽃 핀 연못 곁(B["yeon.view"]m)에 서 있으면 하루 한 번 마음이 맑아진다 (기쁨, yeon_views).
- 기록: yeon_found, yeon_planted, yeon_leaves, yeon_roots, yeon_views.
"""
from ..config import B
import math

from ..terrain import WATER, dist

POND = "연못"
ROOT = "연근"
LEAF = "연잎"


def pond_bloom(s, season):
    return s.kind == POND and s.inv.get("연") and s.inv.get("자람", 0) >= 100 and season == "여름"


class YeonmotSystem:
    COMMANDS = {
        "yeon_plant": ("_cmd_yeon_plant", True),
        "yeon_take": ("_cmd_yeon_take", True),
    }

    def yeon_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season not in ("여름", "가을") or not self.yeon_bank(r.x, r.y) \
                or self.rng.random() >= B["yeon.find"]:
            return False
        if p.add(ROOT, 1) <= 0:
            return False
        p.yeon_found = getattr(p, "yeon_found", 0) + 1
        p.out.append({"k": "got", "m": "+연근", "item": ROOT})
        if p.yeon_found <= 2:
            p.say("물가 진흙 속에서 구멍 숭숭 뚫린 연근 마디를 캤다. 연못을 파서 묻으면 연꽃이 피겠다.", "good")
        return True

    def yeon_bank(self, x, y):
        """강물에서 B["yeon.near"]m 안의 물가 풀숲인가 (여덟 방향으로 2m씩 살핀다)."""
        n = B["yeon.near"]
        for k in range(8):
            a = k * math.pi / 4
            d = 0.0
            while d <= n:
                if self.cell(x + math.cos(a) * d, y + math.sin(a) * d) == WATER:
                    return True
                d += 2.0
        return False

    def yeon_built(self, p, name):
        if name == POND:
            p.say("돌괭이로 땅을 우묵하게 파고 돌을 둘렀다. 빗물이 고여 작은 연못이 되었다. 연근을 묻어 보자.", "good")

    def _pond(self, p, msg, owner=True):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != POND or dist(p.x, p.y, s.x, s.y) > B["yeon.reach"]:
            p.say("연못 곁에 서야 한다.")
            return None
        if owner and s.owner != p.id:
            p.say("남의 연못이다.")
            return None
        return s

    def _cmd_yeon_plant(self, p, msg):
        s = self._pond(p, msg)
        if not s:
            return
        if s.inv.get("연"):
            return p.say("이 연못엔 벌써 연이 산다.")
        if p.inv.get(ROOT, 0) < 1:
            return p.say("묻을 연근이 없다. 여름·가을 강가 풀숲 진흙에서 캐자.")
        if self.season == "겨울":
            return p.say("연못이 꽁꽁 얼었다. 봄에 묻자.")
        p.take(ROOT, 1)
        s.inv["연"] = 1
        s.inv["자람"] = 0.0
        self.structs_changed = True
        p.yeon_planted = getattr(p, "yeon_planted", 0) + 1
        p.say("연못 바닥 진흙에 연근 마디를 꾹 눌러 묻었다. 둥근 잎이 물 위로 떠오르면 머잖아 연꽃이 핀다.", "good")

    def _cmd_yeon_take(self, p, msg):
        s = self._pond(p, msg)
        if not s:
            return
        if not s.inv.get("연") or s.inv.get("자람", 0) < 100:
            return p.say("연이 아직 덜 자랐다.")
        if self.season == "여름":
            if s.inv.get("잎날") == self.day_no:
                return p.say("오늘은 연잎을 벌써 땄다. 내일 또 따자.")
            if p.add(LEAF, 1) <= 0:
                return p.say("가방이 꽉 찼다.")
            s.inv["잎날"] = self.day_no
            self.structs_changed = True
            p.yeon_leaves = getattr(p, "yeon_leaves", 0) + 1
            p.out.append({"k": "got", "m": "+연잎", "item": LEAF})
            return p.say("우산만 한 연잎을 하나 꺾었다. 쌀을 싸서 찌면 향긋한 연잎밥이 된다.", "good")
        if self.season == "가을":
            if s.inv.get("근해") == self.seol_year():
                return p.say("올해 연근은 벌써 캤다.")
            n = int(B["yeon.roots"])
            got = p.add(ROOT, n)
            if got <= 0:
                return p.say("가방이 꽉 찼다.")
            s.inv["근해"] = self.seol_year()
            self.structs_changed = True
            p.yeon_roots = getattr(p, "yeon_roots", 0) + got
            p.out.append({"k": "got", "m": f"+연근 {got}", "item": ROOT})
            return p.say(f"연잎이 시든 연못 진흙을 더듬어 굵은 연근 {got}마디를 캤다. 한 마디는 남겨 두었다. 내년에 또 핀다.", "good")
        return p.say("연잎은 여름에, 연근은 가을에 거둔다.")

    def _step_yeonmot(self, dt):
        self._yeon_acc = getattr(self, "_yeon_acc", 0.0) + dt
        if self._yeon_acc < 5.0:
            return
        step, self._yeon_acc = self._yeon_acc, 0.0
        if self.season == "겨울":
            return
        blooming = []
        for s in self.structs.values():
            if s.kind != POND or not s.inv.get("연"):
                continue
            g = s.inv.get("자람", 0.0)
            if g < 100:
                ng = min(100.0, g + B["yeon.grow"] * step)
                s.inv["자람"] = round(ng, 2)
                if int(ng) // 25 != int(g) // 25:
                    self.structs_changed = True
                if ng >= 100:
                    o = self.people.get(s.owner)
                    if o and o.active and not o.bot:
                        o.out.append({"k": "good", "m": "연못에 둥근 연잎이 가득 떴다." + (" 분홍 연꽃 봉오리가 올라온다!" if self.season == "여름" else "")})
            if pond_bloom(s, self.season):
                blooming.append(s)
        if not blooming or self.dark > 0.3:
            return
        for p in self.people.values():
            if not p.alive or not p.present or p.bot or getattr(p, "yeon_view_day", None) == self.day_no:
                continue
            if any(dist(s.x, s.y, p.x, p.y) <= B["yeon.view"] for s in blooming):
                p.yeon_view_day = self.day_no
                p.yeon_views = getattr(p, "yeon_views", 0) + 1
                p.joy = max(getattr(p, "joy", 0.0), B["yeon.joy"])
                p.out.append({"k": "good", "m": "진흙 속에서 피어난 분홍 연꽃이 물 위에 둥실 떴다. 보고 있으니 마음이 맑아진다."})
