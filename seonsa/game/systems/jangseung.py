"""장승 (예순여덟째 장 "장승").

- 통나무를 깎아 부릅뜬 눈과 웃는 입을 새기고 숯으로 칠한 **장승**(Struct "장승", place "jangseung") 한 쌍을 세운다.
  천하대장군·지하여장군이 마을 어귀를 지킨다.
- 밤도둑은 장승이 선 곳(B["jangseung.range"] m 안)의 불가 장작더미와 사람 주머니에 손대지 못한다 (bots.think_thief).
  도둑이 장승 앞에서 물러설 때마다(도둑 하나에 하룻밤 한 번) 장승 주인의 jangseung_saves 가 는다.
- 기록: jangseung_saves.
"""
from ..config import B
from ..terrain import dist

POLE = "장승"


class JangseungSystem:
    def jangseung_near(self, x, y):
        r = B["jangseung.range"]
        return next((s for s in self.structs.values() if s.kind == POLE and dist(s.x, s.y, x, y) <= r), None)

    def jangseung_deter(self, thief, s):
        night = self.day_no
        seen = getattr(s, "deterred", None)
        if seen is None:
            seen = s.deterred = {}
        if seen.get(thief.id) == night:
            return False
        seen[thief.id] = night
        o = self.people.get(s.owner)
        if o:
            o.jangseung_saves = getattr(o, "jangseung_saves", 0) + 1
            if o.active and not o.bot:
                o.say("어둠 속에서 누가 장승을 보고 흠칫 물러선다. 장승이 마을을 지켰다.", "good")
        if thief.bot:
            thief.bot.chat_maybe("jangseung", 30)
        return True
