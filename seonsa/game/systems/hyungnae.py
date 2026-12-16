"""흉내 내기 (오백여든아홉째 장 "흉내").

- 불가에서 곁(B["hmn.r"]m)에 아는 주민이 하나라도 있으면, 아는 주민 하나를 골라 말투·몸짓을 흉내 낸다 (hmn_do{id}, 하루 한 번).
  주민마다 입버릇이 있다 (겁쟁이 "흐윽... 집에 가고 싶어요", 지킴이 "다들 불 가까이 앉아요!", 탐험가 "저 산 너머엔 뭐가 있을까요?",
  좀도둑 "에이~ 그거 원래 주인 없는 거잖아요").
- 얼마나 닮았나 = 그 주민과 쌓은 정(helped) / B["hmn.know"] (잘 알아야 잘 흉내 낸다).
  · B["hmn.good"] 넘게 닮았으면 듣는 주민마다 배꼽을 잡는다: 정 +1, 외로움 -B["hmn.chat"]. 아니면 "누구 흉내야?" 썰렁.
  · 흉내 낸 그 주민이 곁에 있으면: 정이 B["hmn.trust"] 넘으면 같이 웃고(정 +1), 아니면 기분 상한다 (memory_bad +1).
- 기록: hmn_day, hmn_n, hmn_hits.
"""
from ..config import B
from ..terrain import dist

CATCH = {"timid": "흐윽... 집에 가고 싶어요...", "keeper": "다들 불 가까이 앉아요! 불 꺼지면 끝이에요!",
         "explorer": "저 산 너머엔 뭐가 있을까요? 가 봐야겠어요!", "thief": "에이~ 그거 원래 주인 없는 거잖아요~"}


class HyungnaeSystem:
    COMMANDS = {"hmn_do": ("_cmd_hmn_do", True)}

    def _hmn_listeners(self, p, skip=None):
        return [o for o in self.people.values() if o is not p and o is not skip and o.alive and o.active and o.bot
                and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["hmn.r"]]

    def _hmn_like(self, p, o):
        return min(1.0, o.bot.helped.get(p.id, 0) / max(1.0, B["hmn.know"]))

    def hmn_can(self, p):
        return (not p.bot and getattr(p, "hmn_day", None) != self.day_no and self.fire_at(p.x, p.y)
                and bool(self._hmn_listeners(p)))

    def _cmd_hmn_do(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not self.fire_at(p.x, p.y):
            return p.say("흉내는 불가에 다 같이 모였을 때 내야 제맛이다.") or True
        if getattr(p, "hmn_day", None) == self.day_no:
            return p.say("오늘은 벌써 한바탕 웃겼다. 너무 자주 하면 재미없다.") or True
        if not o or not o.bot or o.id not in p.known:
            return p.say("흉내 낼 만큼 아는 이웃을 골라야 한다.") or True
        ls = self._hmn_listeners(p, skip=o)
        if not ls:
            return p.say("봐 줄 사람이 곁에 있어야 한다.") or True
        p.hmn_day = self.day_no
        p.hmn_n = getattr(p, "hmn_n", 0) + 1
        line = CATCH.get(getattr(o.bot, "role", ""), "음... 그러니까요...")
        like = self._hmn_like(p, o)
        head = f"어깨를 움츠리고 목소리를 바꿔 {o.name} 흉내를 냈다. \"{line}\""
        present = o.alive and o.active and dist(o.x, o.y, p.x, p.y) <= B["hmn.r"]
        if like >= B["hmn.good"]:
            p.hmn_hits = getattr(p, "hmn_hits", 0) + 1
            for q in ls:
                q.bot.helped[p.id] = q.bot.helped.get(p.id, 0) + 1
            self.lonely_ease(p, B["hmn.chat"])
            tail = f" {', '.join(q.name for q in ls[:3])}이(가) 배꼽을 잡고 뒹군다. \"똑같아! 똑같아!\""
        else:
            tail = f" ... {ls[0].name}: \"누구 흉내야?\" 썰렁하다. {o.name}을(를) 더 알아야 닮게 하겠다."
        if present:
            if o.bot.helped.get(p.id, 0) >= B["hmn.trust"]:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                tail += f" {o.name}도 얼굴이 빨개져서는 \"내가 언제 그랬어!\" 하고 같이 웃는다."
            else:
                o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
                tail += f" 그런데 {o.name}의 얼굴이 굳었다. 아직 그럴 사이는 아니었나 보다..."
        p.say(head + tail, "good" if like >= B["hmn.good"] else "info")
        return True

    def hmn_view(self, p):
        """{who: [[id, 이름, 닮음 %, 곁에 있나]] (정 많은 셋), n: 들을 사람 수}."""
        if not self.hmn_can(p):
            return None
        cand = [o for o in self.people.values() if o is not p and o.bot and o.alive and o.id in p.known]
        cand.sort(key=lambda o: -o.bot.helped.get(p.id, 0))
        who = [[o.id, o.name, int(self._hmn_like(p, o) * 100), 1 if dist(o.x, o.y, p.x, p.y) <= B["hmn.r"] else 0] for o in cand[:3]]
        return {"who": who, "n": len(self._hmn_listeners(p))}
