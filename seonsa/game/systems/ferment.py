"""메주와 된장 (스물셋째 장 "장 담그는 날").

- 콩을 토기에 삶아 찧은 **메주**(콩 4 → 메주 1)를 **장독**(Struct "장독", place "crock")에 담고 물 토기로 물을 부으면
  (명령 jang_put) 장이 익기 시작한다. 장독 짐 inv: "메주" = 담근 메주 수, "익음" = 0~100.
  한낮엔 B["jang.time"] 초에 다 익고, 밤엔 B["jang.night"] 배, 겨울엔 B["jang.winter"] 배 빠르기.
  다 익으면 메주 하나에 **된장** B["jang.yield"] 덩이 (명령 jang_take). 장독 하나에 메주 B["jang.cap"] 개까지.
- 된장은 상하지 않는다. 된장국(된장 + 조 또는 물고기)은 배를 오래 채우고 몸을 데운다.
- 된장을 이웃에게 건네면(social._give → jang_gift) 고마워한다. 기록: jang_puts, jang_made, jang_gifts.
"""
from ..config import B

CROCK = "장독"


class FermentSystem:
    COMMANDS = {
        "jang_put": ("_cmd_jang_put", True),
        "jang_take": ("_cmd_jang_take", True),
    }

    def init_ferment(self):
        self._jang_acc = 0.0

    def _cmd_jang_put(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != CROCK:
            return p.say("장독 곁에서 장을 담글 수 있다.")
        if s.inv.get("된장", 0) > 0:
            return p.say("다 익은 된장부터 퍼 담자.")
        if s.inv.get("익음", 0) > 0:
            return p.say("장이 익는 중이다. 뚜껑을 함부로 열면 안 된다.")
        n = min(p.inv.get("메주", 0), int(B["jang.cap"]) - s.inv.get("메주", 0))
        if n <= 0:
            return p.say("담글 메주가 없다. 콩을 삶아 메주를 쑤자." if not p.inv.get("메주") else "장독이 가득 찼다.")
        if not p.has("물 토기"):
            return p.say("메주에 부을 물이 있어야 한다. 토기에 물을 길어 오자.")
        p.take("메주", n)
        p.take("물 토기", 1)
        p.add("토기", 1)
        s.inv["메주"] = s.inv.get("메주", 0) + n
        s.inv["익음"] = 0.5
        s.brewer = p.id
        self.structs_changed = True
        p.jang_puts = getattr(p, "jang_puts", 0) + n
        p.say(f"장독에 메주 {n}덩이를 넣고 물을 부었다. 숯 한 조각을 띄우고 뚜껑을 덮었다.", "good")
        return True

    def _cmd_jang_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != CROCK or s.inv.get("된장", 0) < 1:
            return p.say("장독에 다 익은 된장이 없다.")
        n = s.inv.pop("된장")
        got = p.add("된장", n)
        if got < n:
            s.inv["된장"] = n - got
        self.structs_changed = True
        if got:
            p.jang_made = getattr(p, "jang_made", 0) + got
            p.say(f"장독에서 된장 {got}덩이를 펐다! 구수한 냄새가 마을까지 퍼진다.", "good")
        else:
            p.say("가방이 꽉 찼다.", "warn")
        return got > 0

    def jang_rate(self):
        """1초에 익는 정도 (%)"""
        r = 100.0 / max(1.0, B["jang.time"])
        if self.dark > 0.45:
            r *= B["jang.night"]
        if self.season == "겨울":
            r *= B["jang.winter"]
        return r

    def _step_ferment(self, dt):
        self._jang_acc += dt
        if self._jang_acc < 2.0:
            return
        step, self._jang_acc = self._jang_acc, 0.0
        rate = None
        for s in self.structs.values():
            if s.kind != CROCK or s.inv.get("익음", 0) <= 0:
                continue
            rate = self.jang_rate() if rate is None else rate
            old = s.inv["익음"]
            s.inv["익음"] = min(100.0, old + rate * step * self.jd_sun_mult(s))   # 뚜껑 열고 볕 (jangdok.py)
            if s.inv["익음"] >= 100:
                s.inv.pop("익음", None)
                n = s.inv.pop("메주", 0)
                s.inv["된장"] = s.inv.get("된장", 0) + n * int(B["jang.yield"])
                self.structs_changed = True
                who = self.people.get(getattr(s, "brewer", None) or s.owner)
                if who and who.active:
                    who.out.append({"k": "good", "m": "장독에서 구수한 냄새가 난다. 된장이 다 익었다! 퍼 담자.", "x": s.x, "y": s.y})
                if not getattr(self, "_first_jang", False):
                    self._first_jang = True
                    self.broadcast(f"{who.name if who else '누군가'}의 장독에서 처음으로 된장이 익었다. 구수한 냄새가 바람에 실려 온다.", "legend")
            elif int(old // 5) != int(s.inv["익음"] // 5):   # 5% 마다 화면에 알린다
                self.structs_changed = True

    # ── 된장 나누기: social._give 가 부른다 ──
    def jang_gift(self, p, o, item):
        if item != "된장":
            return
        p.jang_gifts = getattr(p, "jang_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 2
