"""엿장수 (이백아흔다섯째 장 "엿장수").

- B["yj.every"]일마다(장날과 엇갈려) 아침에 엿장수가 엿판을 메고 사람 사는 집 곁에 온다 (Struct "엿장수", 주인 없음).
  철컥철컥 큰 가위 소리가 멀리(B["yj.hear"]m)까지 들린다. 해가 지거나 날이 바뀌면 떠난다.
- 고물(GOMUL: 열차에서 들고 온 쓸모없는 물건, 무덤에서 주운 잡동사니)을 엿으로 바꿔 준다 (명령 yj_trade{id, item}).
  고물 하나에 엿 GOMUL[item]가락, "엿장수 마음대로" B["yj.bonus"] 확률로 한 가락 더 얹어 준다.
  엿판의 엿(struct inv "엿")이 B["yj.stock"]가락 떨어지면 더 못 바꾼다.
- 가방을 비우는 길이다: 무덤 짐으로 가방이 찬 새 사람(run34)이 쓸모없는 물건을 덜고 먹을 것을 얻는다.
- 기록: yj_traded(바꾼 고물 수), yj_yeot(받은 엿), yj_bonus(덤 받은 번), yj_heard(가위 소리 들은 날 수).
"""
import math

from ..config import B
from ..terrain import CLIFF, WATER, dist, in_wreck
from .village import struct_role

CANDY = "엿장수"
GOMUL = {"이어폰": 1, "볼펜": 1, "사원증": 1, "교통카드": 1, "우산": 2}


class YeotjangsuSystem:
    COMMANDS = {"yj_trade": ("_cmd_yj_trade", True)}

    def yj_here(self):
        return next((s for s in self.structs.values() if s.kind == CANDY), None)

    def yj_day(self):
        every = max(2, int(B["yj.every"]))
        return self.day_no % every == every // 2 and self.dark < 0.4

    def yj_view(self, p):
        s = self.yj_here()
        if not s or not p:
            return None
        return {"id": s.id, "left": int(s.inv.get("엿", 0)), "take": {it: n for it, n in GOMUL.items() if p.has(it)}}

    def _step_yeotjangsu(self, dt):
        acc = getattr(self, "_yj_acc", 0.0) + dt
        if acc < 5.0:
            self._yj_acc = acc
            return
        self._yj_acc = 0.0
        s = self.yj_here()
        if s and (s.inv.get("날") != self.day_no or self.dark >= 0.5):
            del self.structs[s.id]
            self.structs_changed = True
            for p in self.people.values():
                if p.active and not p.bot and dist(p.x, p.y, s.x, s.y) <= B["yj.hear"]:
                    p.out.append({"k": "info", "m": "철컥… 철컥… 엿장수 가위 소리가 고갯길 너머로 멀어진다."})
            return
        if s or getattr(self, "_yj_day", None) == self.day_no or not self.yj_day():
            return
        if not any(q.active and not q.bot for q in self.people.values()):
            return
        homes = [h for h in self.structs.values() if struct_role(h.kind) == "shelter" and h.owner is not None
                 and (o := self.people.get(h.owner)) and o.alive and not o.bot]
        if not homes:
            return
        self._yj_day = self.day_no
        h = max(homes, key=lambda h: (sum(1 for q in self.people.values() if q.active and dist(q.x, q.y, h.x, h.y) <= 40), h.id))
        for k in range(8):
            a = k * math.pi / 4 + 2.2
            x, y = h.x + math.cos(a) * 6.5, h.y + math.sin(a) * 6.5
            if self.cell(x, y) not in (WATER, CLIFF) and not in_wreck(x, y) and not any(dist(o.x, o.y, x, y) < 2.5 for o in self.structs.values()):
                break
        else:
            return
        s = self._new_struct(CANDY, x, y)
        s.inv["날"] = self.day_no
        s.inv["엿"] = int(B["yj.stock"])
        self.structs_changed = True
        for p in self.people.values():
            if p.active and not p.bot and dist(p.x, p.y, s.x, s.y) <= B["yj.hear"]:
                p.yj_heard = getattr(p, "yj_heard", 0) + 1
                p.say("철컥철컥! 큰 가위 소리. \"엿 사려~ 고물 삽니다~\" 엿장수가 왔다. 쓸모없는 물건을 엿으로 바꿔 준다.", "good")

    def _cmd_yj_trade(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != CANDY or dist(s.x, s.y, p.x, p.y) > B["yj.reach"]:
            return p.say("엿장수 곁에서 바꾼다.")
        it = msg.get("item")
        if it not in GOMUL or not p.has(it):
            return p.say("엿장수가 고개를 젓는다. \"그건 고물이 아니오.\"")
        left = int(s.inv.get("엿", 0))
        if left <= 0:
            return p.say("엿판이 비었다. 다음에 또 오시오.")
        n = GOMUL[it]
        bonus = self._yj_roll() < B["yj.bonus"]
        n = min(left, n + (1 if bonus else 0))
        p.take(it)
        got = p.add("엿", n)
        s.inv["엿"] = left - got
        self.structs_changed = True
        p.yj_traded = getattr(p, "yj_traded", 0) + 1
        p.yj_yeot = getattr(p, "yj_yeot", 0) + got
        if bonus:
            p.yj_bonus = getattr(p, "yj_bonus", 0) + 1
        tail = " \"엿장수 마음대로요!\" 한 가락 더 얹어 준다." if bonus else ""
        p.say(f"{it}을(를) 내밀자 엿장수가 가위로 철컥철컥 엿판을 끊어 {got}가락을 준다.{tail}", "good")
        return True

    def _yj_roll(self):
        return self.rng.random()
