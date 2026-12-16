"""대장장이 (아흔째 장 "대장간").

- 쇠를 부려 본 사람(iron_made > 0)에게 하루 한 번, 이웃 주민 하나가 쇠 연장을 부탁한다
  (p.smith_order = [주민 id, 물건, 조가비 값, 날]). 값은 B["smith.pay"] (남의 마을 주민이면 B["smith.far"]배).
- 부탁받은 물건을 그 주민에게 건네면(social._give → smith_deliver) 조가비를 받고 고마움이 B["smith.thanks"] 쌓인다.
  쇠도끼를 받은 주민은 나무·돌을 빨리 캐어 마을 장작더미가 빨리 찬다 (gathering axe_speed 가 주민에게도).
- 부탁은 B["smith.days"]일 안에 채우지 않으면 없던 일이 된다.
- 기록: smith_jobs, smith_pay.
"""
from ..config import B

TOOLS = ("쇠도끼",)


class SmithSystem:
    def init_smith(self):
        self._smith_acc = 0.0

    def smith_view(self, p):
        o = getattr(p, "smith_order", None)
        if not o:
            return None
        b = self.people.get(o[0])
        return [o[0], self.label_for(p, b) if b else "", o[1], o[2]]

    def _step_smith(self, dt):
        self._smith_acc += dt
        if self._smith_acc < 5.0:
            return
        self._smith_acc = 0.0
        if self.dark > 0.4:
            return
        for p in self.people.values():
            if p.bot or not p.active or getattr(p, "iron_made", 0) <= 0:
                continue
            o = getattr(p, "smith_order", None)
            if o and self.day_no - o[3] >= B["smith.days"]:
                p.smith_order = o = None
                p.out.append({"k": "info", "m": "부탁받은 쇠 연장을 기다리던 이웃이 단념했다."})
            if o or getattr(p, "smith_day", -1) == self.day_no:
                continue
            p.smith_day = self.day_no
            cands = [b for b in self.people.values() if b.bot and b.present and b.alive and b.bot.role != "thief"
                     and not b.has("쇠도끼")]
            if not cands:
                continue
            b = self.rng.choice(cands)
            item = self.rng.choice(TOOLS)
            far = getattr(b, "village", None) not in (None, getattr(p, "village", None))
            pay = int(round(B["smith.pay"] * (B["smith.far"] if far else 1.0)))
            p.smith_order = [b.id, item, pay, self.day_no]
            p.out.append({"k": "story", "m": f"{self.label_for(p, b)}이(가) 찾아왔다: \"쇠를 부린다면서요? {item} 하나 벼려 주면 조가비 {pay}개 드릴게요.\""})

    def smith_deliver(self, p, o, item):
        """social._give 가 부른다"""
        od = getattr(p, "smith_order", None)
        if not od or od[0] != o.id or od[1] != item:
            return
        p.smith_order = None
        pay = od[2]
        got = max(0, p.add("조가비", pay))
        p.smith_jobs = getattr(p, "smith_jobs", 0) + 1
        p.smith_pay = getattr(p, "smith_pay", 0) + got
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + B["smith.thanks"]
        p.out.append({"k": "got", "m": f"+조가비 {got}", "item": "조가비"})
        p.say(f"{self.label_for(p, o)}이(가) {item}을(를) 받아 들고 날을 손끝으로 쓸어 본다. \"이야, 단단하네요!\" 조가비 {got}개를 받았다.", "good")
        if getattr(p, "smith_jobs", 0) == 1:
            self.broadcast(f"{p.name}이(가) 이웃에게 쇠 연장을 벼려 주었다. 마을에 대장장이가 생겼다.", "legend")
