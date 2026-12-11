"""확성기 (삼백서른일곱째 장 "확성기").

- 발명(invent): 확성기(구리 1 + 가죽 1 + 끈 1 + 전지 1, 돌도끼): 가죽을 고깔로 말아 구리 줄 떨판을 대고 전지로 소리를 키운다.
  출근길 역 광장 선거 유세차의 그 확성기.
- 쓰기(use "확성기"): "다들 모여요!" B["mega.range"]m 안 모두에게 "[확성기]"로 들린다. 전기 한 번(p.mega_left)을 쓴다.
  만들 때 끼운 전지로 B["mega.uses"]번, 다 쓰면 가방의 전지를 하나 끼워 다시 (mega_cells).
  - 일 없는 주민(도둑 빼고, 깊은 밤 빼고)은 B["mega.secs"]초 동안 곁으로 모여든다 (bots.listen_maybe → mega_until). 품앗이·상여·놀이에 사람을 모은다.
  - B["mega.scare"]m 안 호랑이는 요란한 소리에 놀라 B["mega.flee"]초 달아난다.
- 기록: mega_calls, mega_came, mega_scares, mega_cells.
"""
from ..config import B
from ..terrain import dist

MEGA, CELL = "확성기", "전지"


class HwakseongSystem:
    COMMANDS = {}

    def mega_made(self, p, name):
        """crafting: 만들 때 끼운 전지로 바로 쓴다."""
        if name == MEGA:
            p.mega_left = getattr(p, "mega_left", 0) + int(B["mega.uses"])
            if not p.bot:
                p.say("아, 아, 마이크 시험. 가죽 고깔 끝에서 목소리가 쩌렁쩌렁 울린다. 쓰면 온 마을에 들린다.", "good")

    def mega_use(self, p):
        """items._use "확성기"""
        if getattr(p, "mega_left", 0) <= 0:
            if not p.take(CELL):
                return p.say("확성기 전기가 다 됐다. 전지가 있어야 소리가 커진다.")
            p.mega_left = int(B["mega.uses"])
            p.mega_cells = getattr(p, "mega_cells", 0) + 1
        p.mega_left -= 1
        p.mega_calls = getattr(p, "mega_calls", 0) + 1
        p.mega_until = self.t + B["mega.secs"]
        came = 0
        deep = self.dark > 0.8
        for o in self.people.values():
            if o is p or not o.active:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d > B["mega.range"]:
                continue
            if not o.bot:
                o.out.append({"k": "chat", "who": p.id, "name": f"[확성기] {self.label_for(o, p)}", "m": "아, 아! 다들 이리로 모여요!"})
            elif not deep and o.bot.role != "thief" and not o.action and not o.downed:
                o.bot.listen_to = p.id
                came += 1
        p.mega_came = getattr(p, "mega_came", 0) + came
        scared = 0
        for tg in list(self.tigers.values()):
            if dist(tg.x, tg.y, p.x, p.y) <= B["mega.scare"] and tg.state != "trapped":
                self._tiger_flee(tg, p, B["mega.flee"])
                scared += 1
        if scared:
            p.mega_scares = getattr(p, "mega_scares", 0) + 1
        self.broadcast("", "sound", p.x, p.y, B["mega.range"], snd="yaho")
        note = f" 이웃 {came}명이 이쪽으로 온다." if came else (" 아무도 대답이 없다." if not deep else " 깊은 밤이라 다들 잔다.")
        if scared:
            note += " 쩌렁쩌렁한 소리에 호랑이가 꽁무니를 뺀다!"
        p.say(f"확성기에 대고 외쳤다. \"다들 모여요!\"{note} (남은 전기 {p.mega_left}번)", "good")
        return True

    def mega_calling(self, o):
        return self.t < getattr(o, "mega_until", 0.0)
