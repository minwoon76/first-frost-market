"""나무에 새긴 이름 (오백쉰여덟째 장 "나무에 새긴 이름").

- 정이 B["nms.trust"] 넘게 쌓인 아는 주민과 곁(B["nms.r"]m)에 있고, B["nms.tree"]m 안에 나무가 있으면 돌날로 둘의 이름을 새긴다
  (nms_carve{id}, 돌날 필요, 주민마다 평생 한 번). 정 +B["nms.bond"], 기쁨, 마을 연대기에 적힌다.
  p.nms = {봇 id: [나무 id, x, y, 날]} (저장).
- 그 나무 곁(B["nms.visit"]m)을 지나면 하루 한 번 이름을 쓰다듬는다 (_step_ireum 5초): 기쁨, 외로움 -B["nms.ease"] (nms_visits).
  - 그 주민이 세상을 떠났으면 그리움에 잠긴다: 기쁨 대신 고향 생각이 덜어지고(함께한 날을 떠올린다), nms_missed.
  - 나무가 베여 없어졌으면 한 번 서운해하고 새김을 지운다 (nms_lost).
- 기록: nms_n, nms_visits, nms_day, nms_missed, nms_lost.
"""
from ..config import B
from ..terrain import dist

BLADE = "돌날"


class IreumSystem:
    COMMANDS = {"nms_carve": ("_cmd_nms_carve", True)}

    def _nms_tree(self, p):
        for d, r in self.res_near(p.x, p.y, B["nms.tree"], kind="tree"):
            return r
        return None

    def nms_mate(self, p, reach=30.0):
        if p.bot or not p.has(BLADE):
            return None
        marks = getattr(p, "nms", None) or {}
        best, bd = None, reach
        for o in self.people.values():
            if (not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known or str(o.id) in marks
                    or o.bot.helped.get(p.id, 0) < B["nms.trust"]):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        return best

    def _cmd_nms_carve(self, p, msg):
        if not p.has(BLADE):
            return p.say("이름을 새기려면 돌날이 있어야 한다.") or True
        o = self.people.get(msg.get("id"))
        marks = dict(getattr(p, "nms", None) or {})
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["nms.r"]:
            return p.say("함께 새길 이웃이 곁에 없다.") or True
        if str(o.id) in marks:
            return p.say(f"{o.name}와(과)는 벌써 이름을 새겼다.") or True
        if o.bot.helped.get(p.id, 0) < B["nms.trust"]:
            return p.say(f"{o.name}: \"이름까지 새기기엔… 우리 아직 좀 어색하잖아요.\"", "info") or True
        tr = self._nms_tree(p)
        if not tr:
            return p.say("이름을 새길 나무 곁으로 가자.") or True
        marks[str(o.id)] = [tr.id, round(tr.x, 1), round(tr.y, 1), self.day_no]
        p.nms = marks
        p.nms_n = getattr(p, "nms_n", 0) + 1
        p.nms_day = dict(getattr(p, "nms_day", None) or {}, **{str(o.id): self.day_no})
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["nms.bond"])
        p.joy = max(getattr(p, "joy", 0.0), B["nms.joy"])
        p.say(f"나무껍질에 돌날로 꾹꾹 '{p.name} ♥ {o.name}'을(를) 새겼다. {o.name}: \"나무가 자라면 우리 이름도 같이 크겠네요.\"", "good")
        if hasattr(self, "chr_add"):
            self.chr_add(f"{p.name}와(과) {o.name}이(가) 나무에 나란히 이름을 새겼다.")
        return True

    def _step_ireum(self, dt):
        self._nms_acc = getattr(self, "_nms_acc", 0.0) + dt
        if self._nms_acc < 5.0:
            return
        self._nms_acc = 0.0
        for p in self.people.values():
            marks = getattr(p, "nms", None)
            if p.bot or not marks or not p.alive or not p.present:
                continue
            days = dict(getattr(p, "nms_day", None) or {})
            for bid, m in list(marks.items()):
                if days.get(bid) == self.day_no or dist(p.x, p.y, m[1], m[2]) > B["nms.visit"]:
                    continue
                days[bid] = self.day_no
                tr = self.res.get(m[0]) if hasattr(self, "res") else None
                o = self.people.get(int(bid)) if str(bid).lstrip("-").isdigit() else None
                if not tr or tr.kind != "tree" or tr.amt <= 0:
                    marks.pop(bid, None)
                    p.nms_lost = getattr(p, "nms_lost", 0) + 1
                    p.say("이름을 새긴 나무가 베여 그루터기만 남았다… 마음 한쪽이 휑하다.", "warn")
                    continue
                name = o.name if o else "그 사람"
                if not o or not o.alive:
                    p.nms_missed = getattr(p, "nms_missed", 0) + 1
                    if hasattr(self, "_hyang_add"):
                        self._hyang_add(p, -B["nms.ease"])
                    p.say(f"나무에 새긴 '{name}' 이름을 손끝으로 더듬었다. 함께 웃던 날이 떠올라 눈시울이 뜨겁다.", "info")
                    continue
                p.nms_visits = getattr(p, "nms_visits", 0) + 1
                p.joy = max(getattr(p, "joy", 0.0), B["nms.joy"] / 2)
                if hasattr(self, "lonely_ease"):
                    self.lonely_ease(p, B["nms.ease"])
                p.say(f"함께 새긴 '{name}' 이름이 조금 더 굵어졌다. 괜히 웃음이 난다.", "good")
            p.nms_day = days
            p.nms = marks

    def nms_view(self, p):
        if p.bot:
            return None
        o = self.nms_mate(p)
        marks = getattr(p, "nms", None) or {}
        if not o and not marks:
            return None
        return {"mate": [o.id, o.name, 1 if dist(o.x, o.y, p.x, p.y) <= B["nms.r"] else 0, 1 if self._nms_tree(p) else 0] if o else None,
                "marks": [[m[1], m[2]] for m in marks.values()]}
