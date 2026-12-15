"""불가 이야기: 밤에 타는 불 곁에서 예전 세상 이야기를 들려준다.

- story: 밤(어둠)이고 타는 불 곁이며, 깨어 있는 다른 사람이 곁에 있을 때. 몇 초 동안 이야기한다.
- 들은 사람은 기분이 좋아지고(웃는 얼굴), 이야기한 사람이 아는 발명 하나를 어렴풋이 배울 수 있다.
- 한 사람이 너무 자주 하지 못하게 쉬는 시간이 있다. 값은 data/balance.json 의 story 그룹.
"""
from ..config import B, RECIPES
from ..terrain import dist

TALES = {
    "회사원": ["월요일 아침 회의에서 졸다 걸린 이야기", "엘리베이터 버튼이 열두 개였던 빌딩 이야기", "야근하고 마지막 지하철을 놓친 밤 이야기"],
    "간호사": ["밤샘 근무에 아기가 태어난 새벽 이야기", "작은 바늘 하나로 아픈 걸 낫게 하던 이야기", "하얀 옷을 입은 사람들이 모여 사는 큰 집 이야기"],
    "요리사": ["불 하나로 백 그릇을 만들던 주방 이야기", "매운 국물에 다들 울며 웃던 이야기", "얼음이 저절로 나오는 상자 이야기"],
    "체육교사": ["둥근 공 하나로 온 동네가 뛰던 이야기", "호루라기 한 번에 아이들이 줄을 서던 이야기", "사십이 킬로를 달리는 사람들 이야기"],
    "공대생": ["손바닥만 한 돌판 안에 세상 모든 책이 들어 있던 이야기", "불 없이 밤을 밝히던 유리 열매 이야기", "하늘을 나는 쇠로 된 새 이야기"],
}
DEFAULT_TALES = ["사람이 너무 많아 숨도 못 쉬던 출근길 지하철 이야기"]


class StorySystem:
    COMMANDS = {"story": ("_cmd_story", True)}

    def story_listeners(self, p, r=None):
        r = r or B["story.range"]
        return [o for o in self.people.values() if o is not p and o.active and not o.downed
                and not (o.action and o.action.get("kind") == "sleep") and dist(o.x, o.y, p.x, p.y) < r]

    def story_ready(self, p):
        return (self.dark > 0.45 and self.fire_at(p.x, p.y) is not None and self.t >= getattr(p, "story_at", -1e9)
                and bool(self.story_listeners(p)))

    def _cmd_story(self, p, msg):
        if self._busy(p):
            return
        if self.dark <= 0.45 or not self.fire_at(p.x, p.y):
            return p.say("이야기는 밤에 불가에서 해야 맛이다.")
        if self.t < getattr(p, "story_at", -1e9):
            return p.say("방금 이야기했다. 목이 좀 쉬었다.")
        if not self.story_listeners(p):
            return p.say("들어 줄 사람이 없다.")
        tale = "호랑이를 잡던 밤 이야기" if p.has("호랑이 가죽") or getattr(p, "kills", 0) else self.rng.choice(TALES.get(p.job, DEFAULT_TALES))
        self._set_action(p, "story", B["story.time"], {"tale": tale})
        p.story_at = self.t + B["story.cooldown"]
        for o in self.people.values():
            if o.alive and not o.waiting_train and dist(o.x, o.y, p.x, p.y) <= B["story.range"] + 4:
                o.out.append({"k": "chat", "who": p.id, "name": self.label_for(o, p), "m": f"(불가에서 {tale}을(를) 꺼낸다...)"})
        return True

    def _finish_story(self, p, a):
        if not self.fire_at(p.x, p.y):
            return
        listeners = self.story_listeners(p)
        mine = [n for n in sorted(p.knows) if (RECIPES.get(n) or {}).get("invent")]
        learned = 0
        for o in listeners:
            o.joy = max(getattr(o, "joy", 0.0), B["story.joy"])
            new = [n for n in mine if n not in o.knows]
            if new and self.rng.random() < B["story.teach_chance"]:
                name = self.rng.choice(new)
                o.knows.add(name)
                learned += 1
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}의 {a['tale']}를 듣다가 {name} 만드는 법이 어렴풋이 떠올랐다."})
            else:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}의 {a['tale']}를 들었다. 잠시 웃었다."})
            if o.bot:
                o.bot.on_story(p)
        p.joy = max(getattr(p, "joy", 0.0), B["story.joy"])
        if a.get("tale") == "호랑이를 잡던 밤 이야기" and self.tiger_tale(p, listeners):
            return
        p.say(f"{len(listeners)}명이 이야기를 들었다." + (f" {learned}명이 무언가를 떠올린 눈치다." if learned else ""), "good")
