"""전화기 (삼백예순셋째 장 "전화기").

- 발명(invent): 전화기(구리 3 + 쇠 1 + 장작 2 + 진흙 1, 돌도끼; Struct "전화기", place "telephone"):
  나무 상자에 쇠 종 둘과 구리 줄 감은 수화기. 손잡이를 돌리면 저쪽 종이 따르릉 운다. 사무실 책상 위 그 전화.
- 줄(line): 전화기끼리는 B["tel.line"]m 안이면 구리 줄로 바로 이어지고, 둘 다 전기 길(grid) 곁이면 멀어도 이어진다.
- 잇기(tel_on{id}): 전지 하나로 B["tel.calls"]번 건다 (짐 inv "전기" = 남은 통화). 전기 길 곁이면 전지 없이.
- 걸기(tel_ring{id}): 이어진 다른 전화기마다 B["tel.range"]m 안 사람이 듣는다.
  사람에게는 "[전화]" 말이 가고, 주민(도둑 아님, 하던 일 없고, 깊은 밤 아님)은 건 사람에게 온다 (bots listen_to, tel_until).
  다친 채 쓰러진 사람이 있는 곳에 이웃을 부를 수도 있다. 멀리 떨어진 집과 집 사이를 잇는 첫 목소리.
- 기록: tel_built, tel_ons, tel_calls, tel_came, tel_heard.
"""
from ..config import B
from ..terrain import dist

PHONE, CELL = "전화기", "전지"


class JeonhwaSystem:
    COMMANDS = {
        "tel_on": ("_cmd_tel_on", True),
        "tel_ring": ("_cmd_tel_ring", True),
    }

    def tel_built(self, p, name):
        if name != PHONE:
            return
        p.tel_built = getattr(p, "tel_built", 0) + 1
        if p.tel_built <= 1 and not p.bot:
            p.say("나무 상자에 쇠 종 둘과 수화기를 달았다. 저쪽에도 전화기가 있어야 따르릉 울린다.", "good")

    def _phone(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != PHONE or dist(s.x, s.y, p.x, p.y) > 3.5:
            return None
        return s

    def tel_lines(self, s):
        """s 와 이어진 다른 전화기들: 가까우면 구리 줄로, 둘 다 전기 길 곁이면 멀어도."""
        on_grid = self.grid_near(s.x, s.y)
        out = []
        for o in self.structs.values():
            if o is s or o.kind != PHONE:
                continue
            if dist(o.x, o.y, s.x, s.y) <= B["tel.line"] or (on_grid and self.grid_near(o.x, o.y)):
                out.append(o)
        return out

    def _cmd_tel_on(self, p, msg):
        s = self._phone(p, msg)
        if not s:
            return p.say("전화기 곁에서 전지를 잇는다.")
        if self.grid_near(s.x, s.y):
            return p.say("전기 길 곁이라 전지 없이도 걸린다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 종이 울린다.")
        p.take(CELL)
        s.inv["전기"] = s.inv.get("전기", 0) + int(B["tel.calls"])
        self.structs_changed = True
        p.tel_ons = getattr(p, "tel_ons", 0) + 1
        p.say(f"전지를 이었다. {s.inv['전기']}번 걸 수 있다.", "good")
        return True

    def _cmd_tel_ring(self, p, msg):
        s = self._phone(p, msg)
        if not s:
            return p.say("전화기 곁에서 손잡이를 돌린다.")
        grid = self.grid_near(s.x, s.y)
        if not grid and s.inv.get("전기", 0) < 1:
            return p.say("전기가 없다. 전지를 잇거나 전기 길 곁에 두자.")
        lines = self.tel_lines(s)
        if not lines:
            return p.say(f"이어진 전화기가 없다. {int(B['tel.line'])}m 안에 한 대 더 놓거나, 둘 다 전기 길 곁에 두자.")
        if not grid:
            s.inv["전기"] -= 1
            if s.inv["전기"] <= 0:
                s.inv.pop("전기", None)
            self.structs_changed = True
        p.tel_calls = getattr(p, "tel_calls", 0) + 1
        p.tel_until = self.t + B["tel.secs"]
        deep = self.dark > 0.8
        heard, came = set(), 0
        for ph in lines:
            self.broadcast("", "sound", ph.x, ph.y, B["tel.range"], snd="ring")
            for o in self.people.values():
                if o is p or not o.active or o.id in heard:
                    continue
                if dist(o.x, o.y, ph.x, ph.y) > B["tel.range"]:
                    continue
                heard.add(o.id)
                o.tel_heard = getattr(o, "tel_heard", 0) + 1
                if not o.bot:
                    o.out.append({"k": "chat", "who": p.id, "name": f"[전화] {self.label_for(o, p)}", "m": "따르릉! 여보세요, 이리 좀 와 줘요!"})
                elif not deep and o.bot.role != "thief" and not o.action and not o.downed:
                    o.bot.listen_to = p.id
                    came += 1
        p.tel_came = getattr(p, "tel_came", 0) + came
        if heard and not getattr(self, "tel_first", False):
            self.tel_first = True
            self.broadcast(f"{p.name}이(가) 이 땅에서 처음으로 전화를 걸었다. 멀리서 종이 따르릉 울렸다.", "legend")
        note = f" 이웃 {came}명이 \"갈게요!\" 하고 이쪽으로 온다." if came else (" 저쪽에서 누가 들었다." if heard else (" 깊은 밤이라 아무도 안 받는다." if deep else " 따르릉... 아무도 받지 않는다."))
        p.say(f"손잡이를 돌렸다. 저쪽 전화기 {len(lines)}대가 따르릉 운다.{note}" + ("" if grid else f" (남은 통화 {s.inv.get('전기', 0)}번)"), "good")
        return True
