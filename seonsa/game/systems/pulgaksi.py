"""풀각시 (육백서른여덟째 장 "풀각시").

- 마른풀을 가지에 감아 머리를 땋고, 풀잎 치마를 입힌 풀각시(레시피). 회사 책상 서랍 속 피규어 대신.
- 소꿉놀이 (pgs_play{id}): 풀각시를 들고 곁(B["pgs.r"]m)의 아는 이웃과 논다. 이웃마다 하루 한 번.
  · 이웃 정 +B["pgs.trust"], 나와 이웃 외로움 −B["pgs.ease"], 기쁨 B["pgs.joy"]초.
  · 꽃(꽃반지·봉숭아꽃·토끼풀·꽃다발)이 있으면 풀각시 머리에 꽂아 준다: 정 +1 더.
  · 이웃 성격(봇 역할)마다 소꿉 놀이 말이 다르다.
  · 풀각시는 B["pgs.uses"]번 놀면 바스러진다.
- 건네기 (pgs_give{id}): 아는 이웃에게 풀각시를 준다. 정 +B["pgs.gift"]. 그 이웃은 그날 밤 외롭지 않다 (lonely 0).
- 기록: pgs_plays, pgs_gives.
"""
from ..config import B
from ..terrain import dist

DOLL = "풀각시"
FLOWERS = ("꽃반지", "봉숭아꽃", "토끼풀", "꽃다발")
TALK = {
    "keeper": "그럼 나는 장 보러 가는 할멈 할게. 풀각시야, 밥 먹고 가라~",
    "timid": "(수줍게) 풀각시가… 시집가는 거야? 그럼 내가 가마 들어 줄게.",
    "thief": "이 풀각시 내가 데려간다~ 헤헤, 농담이야. 같이 놀자.",
}


class PulgaksiSystem:
    COMMANDS = {"pgs_play": ("_cmd_pgs_play", True), "pgs_give": ("_cmd_pgs_give", True)}

    def _pgs_friend(self, p, oid):
        o = self.people.get(oid)
        if not o or not o.bot or not o.alive or not o.active or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["pgs.r"]:
            return None
        return o

    def _cmd_pgs_play(self, p, msg):
        if not p.has(DOLL):
            return p.say("풀각시가 있어야 소꿉놀이를 한다. 마른풀과 나뭇가지로 만들자.") or True
        o = self._pgs_friend(p, msg.get("id"))
        if not o:
            return p.say("곁의 아는 이웃과 놀자.") or True
        done = getattr(p, "pgs_done", None)
        if not isinstance(done, dict) or done.get("_d") != self.day_no:
            done = {"_d": self.day_no}
            p.pgs_done = done
        if done.get(str(o.id)):
            return p.say(f"{o.name}와(과)는 오늘 벌써 놀았다. 내일 또 놀자.") or True
        done[str(o.id)] = 1
        add = int(B["pgs.trust"])
        flower = next((f for f in FLOWERS if p.has(f)), None)
        if flower:
            add += 1
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + add
        p.pgs_plays = getattr(p, "pgs_plays", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["pgs.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["pgs.ease"])
            self.lonely_ease(o, B["pgs.ease"])
        o.say(TALK.get(getattr(o.bot, "role", ""), "풀각시 머리 내가 땋아 줄래! 우리 어릴 때 이렇게 놀았지."))
        msg_ = f"{o.name}와(과) 풀각시로 소꿉놀이를 했다. 사금파리 밥상에 풀잎 반찬. 다 큰 어른 둘이 깔깔 웃었다."
        if flower:
            msg_ += f" {flower}을(를) 풀각시 머리에 꽂아 주니 {o.name}이(가) 손뼉을 친다."
        p.pgs_wear = getattr(p, "pgs_wear", 0) + 1
        if p.pgs_wear >= B["pgs.uses"]:
            p.pgs_wear = 0
            p.take(DOLL, 1)
            msg_ += " 너무 만졌는지 풀각시가 바스러졌다. 또 만들자."
        p.say(msg_, "good")
        if p.pgs_plays == 1:
            self.chr_add(f"{p.name}이(가) {o.name}와(과) 풀각시 소꿉놀이를 했다")
        return True

    def _cmd_pgs_give(self, p, msg):
        if not p.has(DOLL):
            return p.say("줄 풀각시가 없다.") or True
        o = self._pgs_friend(p, msg.get("id"))
        if not o:
            return p.say("곁의 아는 이웃에게 건네자.") or True
        p.take(DOLL, 1)
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["pgs.gift"])
        o.lonely = 0.0
        p.pgs_gives = getattr(p, "pgs_gives", 0) + 1
        o.say("나 주는 거야? …머리맡에 두고 잘게. 오늘 밤은 하나도 안 외롭겠다.")
        p.say(f"{o.name}에게 풀각시를 건넸다. 두 손으로 받아 들고 한참 들여다본다.", "good")
        return True

    def pgs_view(self, p):
        """[[id, 이름, 오늘 놀았나, x, y]] — 풀각시를 지녔을 때 B["pgs.show"]m 안의 아는 이웃."""
        if p.bot or not p.has(DOLL):
            return None
        done = getattr(p, "pgs_done", None)
        done = done if isinstance(done, dict) and done.get("_d") == self.day_no else {}
        out = []
        for o in self.people.values():
            if o.bot and o.alive and o.active and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["pgs.show"]:
                out.append([o.id, o.name, 1 if done.get(str(o.id)) else 0, round(o.x, 1), round(o.y, 1)])
        return out
