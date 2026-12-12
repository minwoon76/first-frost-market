"""불종 (삼백여든다섯째 장 "불종").

- 발명(invent): 불종(구리 3 + 장작 4 + 밧줄 1 + 토기 3, 돌도끼; Struct "불종", place "firebell"):
  나무 종각에 구리 종을 달고 물동이(토기) 셋을 걸어 둔다. 회사 복도 빨간 화재 경보기 그 자리.
- 종각 B["fbell.reach"]m 안 나무에 산불이 붙으면 종이 저절로 땡땡땡 울린다 (산불이 다 꺼질 때까지 한 번).
  울리면 B["fbell.call"]m 안 사람에게 소식이 가고, 도둑 아닌 주민은 하던 일을 놓고 불을 끄러 온다
  (물 토기가 없으면 토기를 들고 강·우물에서 길어 오고, 토기도 없으면 종각에 걸린 토기를 하나 들고 간다).
- 곁에서 종 치기(bell_ring{id}): 산불이 없어도 이웃을 부른다 (주민 listen_to). 
- 기록: fbell_built, fbell_rings, fbell_douses(종 소리에 온 주민이 끈 불), fbell_calls.
"""
from ..config import B
from ..terrain import dist

BELL = "불종"


class BuljongSystem:
    COMMANDS = {"bell_ring": ("_cmd_bell_ring", True)}

    def fbell_built(self, p, name):
        if name != BELL:
            return
        p.fbell_built = getattr(p, "fbell_built", 0) + 1
        for s in self.structs.values():
            if s.kind == BELL and s.owner == p.id and "토기" not in s.inv and not s.inv.get("걸었다"):
                s.inv["토기"] = 3
                s.inv["걸었다"] = 1
        if p.fbell_built <= 1 and not p.bot:
            p.say("종각에 구리 종을 달고 물동이 셋을 걸었다. 회사 복도 빨간 화재 경보기가 있던 그 자리 같다.", "good")

    def fbell_duty(self, bot_p):
        """bots: 지금 불 끄러 가야 하는 산불 자리 (불종이 울리는 동안), 없으면 None."""
        for s in self.structs.values():
            if s.kind != BELL or not s.inv.get("울림") or dist(s.x, s.y, bot_p.x, bot_p.y) > B["fbell.call"]:
                continue
            fires = self.wildfire_near(s.x, s.y, B["fbell.reach"])
            if fires:
                return s, min(fires, key=lambda f: dist(f["x"], f["y"], bot_p.x, bot_p.y))
        return None

    def fbell_take_jar(self, bot_p, s):
        if s.inv.get("토기", 0) > 0 and dist(s.x, s.y, bot_p.x, bot_p.y) <= 3.0:
            s.inv["토기"] -= 1
            bot_p.add("토기")
            self.structs_changed = True
            return True
        return False

    def fbell_douse(self, p):
        """wildfire._cmd_douse 끝: 종 소리에 온 주민이 껐으면 종 주인 공."""
        if not p.bot:
            return
        for s in self.structs.values():
            if s.kind == BELL and s.inv.get("울림") and dist(s.x, s.y, p.x, p.y) < B["fbell.reach"] + 10:
                o = self.people.get(s.owner)
                if o is not None:
                    o.fbell_douses = getattr(o, "fbell_douses", 0) + 1
                return

    def _ring(self, s, why):
        self.broadcast("", "sound", s.x, s.y, B["fbell.call"], snd="ring")
        for o in self.people.values():
            if o.active and not o.bot and dist(o.x, o.y, s.x, s.y) <= B["fbell.call"]:
                o.out.append({"k": "warn", "m": why})

    def _step_buljong(self, dt):
        self._fb_acc = getattr(self, "_fb_acc", 0.0) + dt
        if self._fb_acc < 1.0:
            return
        self._fb_acc = 0.0
        for s in self.structs.values():
            if s.kind != BELL:
                continue
            fires = self.wildfire_near(s.x, s.y, B["fbell.reach"])
            if fires and not s.inv.get("울림"):
                s.inv["울림"] = 1
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o is not None:
                    o.fbell_rings = getattr(o, "fbell_rings", 0) + 1
                self._ring(s, f"땡땡땡! 불종이 울린다. 종각 곁 숲에 산불이다! 물 토기를 들고 모이자.")
                for b in self.people.values():
                    if b.bot and b.active and b.bot.role != "thief" and dist(b.x, b.y, s.x, s.y) <= B["fbell.call"]:
                        b.bot.chat_maybe("wildfire", 5)
            elif not fires and s.inv.get("울림"):
                s.inv.pop("울림", None)
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o is not None and o.active and not o.bot:
                    o.out.append({"k": "good", "m": "불종이 멎었다. 종각 곁 산불이 다 꺼졌다."})

    def _cmd_bell_ring(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != BELL or dist(s.x, s.y, p.x, p.y) > 3.0:
            return p.say("불종 곁에서 친다.")
        came = 0
        for o in self.people.values():
            if o is p or not o.active or not o.bot or o.bot.role == "thief" or o.action or o.downed:
                continue
            if dist(o.x, o.y, s.x, s.y) <= B["fbell.call"]:
                o.bot.listen_to = p.id
                came += 1
        p.fbell_calls = getattr(p, "fbell_calls", 0) + 1
        self._ring(s, f"땡땡땡! {p.name}이(가) 불종을 친다. 모이라는 소리다.")
        p.say(f"땡땡땡! 불종을 쳐서 이웃을 불렀다. ({came}명이 온다)", "good")
        return True
