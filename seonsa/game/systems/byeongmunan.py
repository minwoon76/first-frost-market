"""병문안 (팔백서른째 장 "병문안").

- 이웃(사람·주민)이 앓으면(배탈·고뿔 등 p.ill) 먹을 것을 들고 찾아가 병문안(bmw_visit{id}):
  곁(B["bmw.reach"]m)에서 죽·곶감·꿀·참외 같은 먹을거리 하나를 건넨다 (GIFTS 순, 없으면 아무 먹을거리).
  · 앓는 이는 배가 B["bmw.food"] 차고, 남은 앓이가 B["bmw.cut"]초 줄어든다 — 그날 찾아온 사람이 많을수록 더
    (× (1 + B["bmw.crowd"] × 앞서 온 사람 수)). 다 줄면 낫는다. 외로움도 가시고 기쁘다.
  · 주민은 크게 고마워한다 (helped + B["bmw.bond"]). 사람마다 하루 한 번.
- 다친 이(체력 B["bmw.hurt"] 밑)에게도 병문안할 수 있다: 체력이 B["bmw.hp"] 돈다.
- 기록: bmw_visits(찾아간 번), bmw_got(받은 번), bmw_cured(내 병문안으로 나은 이).
"""
from ..config import B, ITEMS
from ..terrain import dist

GIFTS = ("호박죽", "팥죽", "조 죽", "곶감", "꿀", "참외", "쌀밥", "열매")


class ByeongmunanSystem:
    COMMANDS = {"bmw_visit": ("_cmd_bmw_visit", True)}

    def bmw_needs(self, o):
        return bool(getattr(o, "ill", "")) or o.hp < B["bmw.hurt"]

    def bmw_gift(self, p):
        g = next((g for g in GIFTS if p.inv.get(g)), None)
        if g:
            return g
        return next((k for k, n in p.inv.items() if n > 0 and (ITEMS.get(k) or {}).get("food") and not (ITEMS.get(k) or {}).get("food", {}).get("cure")), None)

    def _cmd_bmw_visit(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or o.waiting_train or dist(o.x, o.y, p.x, p.y) > B["bmw.reach"]:
            return p.say("병문안할 이웃이 곁에 없다.") or True
        if not self.bmw_needs(o):
            return p.say(f"{self.label_for(p, o)}는(은) 아픈 데가 없다. 다행이다.") or True
        g = self.bmw_gift(p)
        if not g:
            return p.say("빈손으로 갈 수는 없다. 죽이나 곶감, 꿀 같은 먹을 것을 챙기자.") or True
        rec = getattr(o, "bmw_today", None)
        if not rec or rec[0] != self.day_no:
            rec = o.bmw_today = [self.day_no, []]
        if p.id in rec[1]:
            return p.say("오늘은 이미 다녀왔다. 푹 쉬게 두자.") or True
        p.take(g)
        before = len(rec[1])
        rec[1].append(p.id)
        p.bmw_visits = getattr(p, "bmw_visits", 0) + 1
        o.bmw_got = getattr(o, "bmw_got", 0) + 1
        o.hunger = min(100.0, o.hunger + B["bmw.food"])
        o.joy = max(getattr(o, "joy", 0.0), B["mood.joy_secs"])
        self.lonely_ease(o, B["bmw.lonely"])   # 외로움 (oeroum.py)
        p.known.add(o.id)
        o.known.add(p.id)
        nm = self.label_for(p, o)
        cured = False
        if getattr(o, "ill", ""):
            o.ill_t = getattr(o, "ill_t", 0.0) - B["bmw.cut"] * (1 + B["bmw.crowd"] * before)
            if o.ill_t <= 0:
                self.cure(o)
                cured = True
                p.bmw_cured = getattr(p, "bmw_cured", 0) + 1
        if o.hp < B["bmw.hurt"]:
            o.hp = min(100.0, o.hp + B["bmw.hp"])
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["bmw.bond"])
            o.say("아이고, 이렇게 와 주고… 벌써 다 나은 것 같아요." if cured else "와 줘서 고마워요. 이거 먹고 얼른 털고 일어날게요.")
        elif o.active:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) {g}을(를) 들고 병문안을 왔다. 마음이 따뜻해진다." + (" 다 나았다!" if cured else "")})
        crowd = f" 오늘 {before + 1}번째 문병이다." if before else ""
        p.say(f"{nm}에게 {g}을(를) 들고 병문안을 갔다. \"좀 어때요?\"" + (" 기운을 차리더니 다 나았다!" if cured else " 한결 낯빛이 낫다.") + crowd, "good")
        return True

    def bmw_view(self, p):
        """곁(40m)의 아픈 이웃 [[id, 앓는 것, 오늘 내가 다녀왔나]] — 없으면 None."""
        if p is None:
            return None
        out = []
        for o in self.people.values():
            if o is p or not o.alive or o.waiting_train or dist(o.x, o.y, p.x, p.y) > 40 or not self.bmw_needs(o):
                continue
            rec = getattr(o, "bmw_today", None)
            out.append([o.id, getattr(o, "ill", "") or "다침", 1 if rec and rec[0] == self.day_no and p.id in rec[1] else 0])
        return out or None
