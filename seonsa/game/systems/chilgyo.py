"""칠교 (육백열둘째 장 "칠교").

- 칠교판(만들기: 장작 1, 돌날): 얇게 켠 나무판을 일곱 조각(큰 세모 둘, 가운데 세모, 작은 세모 둘, 네모, 기운 네모)으로 자른 것.
- 칠교 놀이(chg_play): 칠교판이 있으면 하루 B["chg.tries"]번. 일곱 조각으로 그림 하나를 맞춘다.
  오늘 맞출 그림은 아직 못 맞춘 그림 가운데 crc32(날) 로 고른다 (SHAPES 열두 가지).
  맞을 확률 = B["chg.base"] + 솜씨×B["chg.per_skill"] (많아야 0.9),
  · 비 오는 날 지붕 밑이면 차분해서 ×B["chg.rain"] (비 오는 날 할 거리),
  · 아는 이웃이 곁(B["chg.r"]m)에 있으면 같이 머리를 맞대 +B["chg.help"] (이웃 정 하루 한 번 +1).
  맞추면 그 그림을 모은다(chg_shapes), 기쁨. 못 맞춰도 솜씨가 는다.
- 열두 가지를 다 맞추면 마을 이야기에 남고 별명 "칠교 박사".
- 기록: chg_day, chg_tries, chg_shapes, chg_skill, chg_plays, chg_n, chg_rain, chg_help_day.
"""
import zlib

from ..config import B
from ..terrain import dist

BOARD = "칠교판"
SHAPES = ("집", "배", "고양이", "토끼", "새", "물고기", "사람", "촛불", "여우", "거북이", "산", "다리")


class ChilgyoSystem:
    COMMANDS = {"chg_play": ("_cmd_chg_play", True)}

    def chg_target(self, p):
        made = set(getattr(p, "chg_shapes", None) or [])
        left = [i for i in range(len(SHAPES)) if i not in made]
        if not left:
            return None
        return left[zlib.crc32(f"chg:{p.id}:{self.day_no}".encode()) % len(left)]

    def _chg_helper(self, p):
        for o in self.people.values():
            if o.bot and o.alive and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["chg.r"]:
                return o
        return None

    def chg_rainy(self, p):
        return self.weather in ("rain", "storm") and bool(self.in_shelter(p.x, p.y))

    def chg_chance(self, p):
        c = B["chg.base"] + min(20, getattr(p, "chg_skill", 0)) * B["chg.per_skill"]
        if self.chg_rainy(p):
            c *= B["chg.rain"]
        if self._chg_helper(p):
            c += B["chg.help"]
        return max(0.05, min(0.9, c))

    def _chg_left(self, p):
        if getattr(p, "chg_day", None) != self.day_no:
            return int(B["chg.tries"])
        return max(0, int(B["chg.tries"]) - getattr(p, "chg_tries", 0))

    def _cmd_chg_play(self, p, msg):
        if not p.has(BOARD):
            return p.say("칠교판이 있어야 한다. 장작을 얇게 켜서 일곱 조각으로 자르자.") or True
        tgt = self.chg_target(p)
        if tgt is None:
            return p.say("열두 가지 그림을 다 맞췄다. 이젠 눈 감고도 맞춘다.") or True
        if self._chg_left(p) <= 0:
            return p.say("오늘은 칠교를 실컷 했다. 눈이 빙빙 돈다. 내일 또 하자.") or True
        if getattr(p, "chg_day", None) != self.day_no:
            p.chg_day, p.chg_tries = self.day_no, 0
        p.chg_tries += 1
        p.chg_plays = getattr(p, "chg_plays", 0) + 1
        chance = self.chg_chance(p)
        rainy = self.chg_rainy(p)
        helper = self._chg_helper(p)
        roll = (zlib.crc32(f"chgr:{p.id}:{self.day_no}:{p.chg_tries}".encode()) % 1000) / 1000.0
        ok = roll < chance
        p.chg_skill = getattr(p, "chg_skill", 0) + 1
        name = SHAPES[tgt]
        tail = ""
        if helper and getattr(p, "chg_help_day", None) != self.day_no:
            p.chg_help_day = self.day_no
            helper.bot.helped[p.id] = helper.bot.helped.get(p.id, 0) + 1
            tail = f" {helper.name}이(가) 옆에서 '그 세모를 돌려 봐요!' 하고 거들었다."
        if ok:
            shapes = list(getattr(p, "chg_shapes", None) or [])
            shapes.append(tgt)
            p.chg_shapes = shapes
            p.chg_n = len(shapes)
            p.joy = max(getattr(p, "joy", 0.0), B["chg.joy"] * (1.5 if rainy else 1.0))
            if rainy:
                p.chg_rain = getattr(p, "chg_rain", 0) + 1
            msg_t = f"조각 일곱 개를 이리 돌리고 저리 붙여... {name} 완성! ({p.chg_n}/{len(SHAPES)})"
            if rainy:
                msg_t += " 빗소리 들으며 하니 시간 가는 줄 모르겠다."
            p.say(msg_t + tail, "good")
            if p.chg_n == len(SHAPES):
                self.chr_add(f"{p.name}이(가) 칠교 그림 열두 가지를 다 맞췄다")
        else:
            p.say(f"{name}을(를) 맞추려는데 기운 네모가 자꾸 남는다... 아깝다. 다음엔 되겠지." + tail)
        p.out.append({"k": "chg", "s": tgt, "nm": name, "ok": 1 if ok else 0})
        return True

    def chg_view(self, p):
        """[오늘 그림 이름, 맞춘 수, 모두, 남은 번, 확률%, 비 오는 날 지붕 밑] — 칠교판이 있을 때만."""
        if p.bot or not p.has(BOARD):
            return None
        tgt = self.chg_target(p)
        return [SHAPES[tgt] if tgt is not None else None, len(getattr(p, "chg_shapes", None) or []), len(SHAPES),
                self._chg_left(p), int(self.chg_chance(p) * 100), 1 if self.chg_rainy(p) else 0]
