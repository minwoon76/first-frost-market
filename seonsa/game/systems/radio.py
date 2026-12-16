"""라디오 (삼백마흔째 장 "라디오").

- 발명(invent): 라디오(구리 1 + 유리 1 + 장작 1 + 전지 1, 돌도끼): 나무 상자에 유리 진공관과 구리 코일, 둥근 손잡이.
  출근길 버스에서 듣던 아침 라디오.
- 지니고 있으면 해 질 녘(어둠이 B["fm.dusk"]를 넘을 때) 하루 한 번 저녁 일기예보가 흘러나온다:
  첨성대가 읽는 것과 같은 내일 징조(불볕더위·꽃샘추위·황사·안개, 다가오는 태풍·지진)를 알려 준다 (cheomseong.star_omens).
  징조가 없으면 "내일은 맑고 무탈" 하고 노래가 흐른다 (기분 joy).
  한 번 들을 때 라디오 전기(p.fm_left)를 하나 쓴다. 만들 때 끼운 전지로 B["fm.days"]번, 다 쓰면 가방의 전지를 하나 끼운다 (fm_cells).
- 기록: fm_casts, fm_warns, fm_cells.
"""
from ..config import B

RADIO, CELL = "라디오", "전지"


class RadioSystem:
    COMMANDS = {}

    def fm_made(self, p, name):
        if name == RADIO:
            p.fm_left = getattr(p, "fm_left", 0) + int(B["fm.days"])
            if not p.bot:
                p.say("손잡이를 돌리자 치지직... 하다 사람 목소리가 잡힌다! 해 질 녘마다 저녁 일기예보가 나온다.", "good")

    def _fm_ready(self, p):
        if getattr(p, "fm_left", 0) > 0:
            return True
        if p.take(CELL):
            p.fm_left = int(B["fm.days"])
            p.fm_cells = getattr(p, "fm_cells", 0) + 1
            return True
        return False

    def fm_cast(self, p):
        """저녁 일기예보 한 번. 들었으면 참."""
        if not p.inv.get(RADIO) or getattr(p, "fm_night", None) == self.day_no:
            return False
        if not self._fm_ready(p):
            return False
        p.fm_night = self.day_no
        p.fm_left -= 1
        p.fm_casts = getattr(p, "fm_casts", 0) + 1
        omens = self.star_omens()
        if omens:
            p.fm_warns = getattr(p, "fm_warns", 0) + len(omens)
            p.say("[라디오 저녁 일기예보] " + " / ".join(o.split(". ", 1)[-1] if ". " in o else o for o in omens) + ".", "warn")
        else:
            p.joy = max(getattr(p, "joy", 0.0), B["fm.joy"])
            p.say("[라디오 저녁 일기예보] 내일은 맑고 무탈하겠습니다. 이어서 노래 한 곡... 흥얼흥얼, 마음이 놓인다.", "info")
        return True

    def _step_radio(self, dt):
        self._fm_acc = getattr(self, "_fm_acc", 0.0) + dt
        if self._fm_acc < 2.0:
            return
        self._fm_acc = 0.0
        if self.dark <= B["fm.dusk"]:
            return
        for p in self.people.values():
            if p.active and not p.bot and p.inv.get(RADIO):
                self.fm_cast(p)
