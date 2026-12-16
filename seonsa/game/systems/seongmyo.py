"""성묘 (아흔여덟째 장 "성묘").

- 먼저 간 사람의 무덤은 돌보지 않으면 B["seongmyo.weed_days"]일 지나 풀이 덮인다 (무덤 tended = 마지막 벌초 때, 화면 g[9]).
- 무덤 곁에서 돌날·낫으로 **벌초**(grave_tend)하면 하루 한 번(무덤마다) 마음이 놓이고, 먼저 간 이들의 지혜가 곁에 있는 듯
  B["seongmyo.days"]일 동안 새 발명 시제품이 B["seongmyo.invent"]만큼 잘 된다 (crafting invent_roll → ancestor_bonus).
  구운 먹을거리 하나를 **올리면**(가방에 있으면 저절로) 그 날 수가 두 배.
- 가을 첫 B["seongmyo.chuseok"]일은 **추석**: 성묘하면 또 두 배, 곁(12m)의 이웃도 같이 기분이 좋아진다.
- 기록: seongmyo(벌초 수), seongmyo_offer(올린 수), chuseok_visits, ancestor_until.
"""
from ..config import B
from ..terrain import dist
from ..terrain import CYCLE

CUTTERS = ("청동 낫", "돌날", "쇠도끼")
OFFER = ("다식", "떡", "꿀떡", "곶감", "구운 고기", "구운 물고기", "삶은 알", "두부", "콩조밥", "쌀밥", "도토리묵", "열매")


class SeongmyoSystem:
    COMMANDS = {
        "grave_tend": ("_cmd_grave_tend", True),
    }

    def init_seongmyo(self):
        self.grave_tend_day = {}

    def grave_weedy(self, g):
        if not g.name or g.cause == "drop":
            return False
        return self.t - getattr(g, "tended", 0.0) > B["seongmyo.weed_days"] * CYCLE

    def chuseok(self):
        return self.season == "가을" and self.season_day()[0] <= B["seongmyo.chuseok"]

    def ancestor_bonus(self, p):
        return B["seongmyo.invent"] if getattr(p, "ancestor_until", 0) > self.t else 0.0

    def _cmd_grave_tend(self, p, msg):
        g = self.graves.get(msg.get("id"))
        if not g or not g.name or g.cause == "drop" or dist(p.x, p.y, g.x, g.y) > 3.0:
            return p.say("먼저 간 사람의 무덤 곁에서 벌초한다.")
        if self.grave_tend_day.get(g.id) == self.day_no:
            return p.say(f"{g.name}의 무덤은 오늘 이미 말끔하다.")
        cut = next((c for c in CUTTERS if p.inv.get(c)), None)
        if not cut:
            return p.say("풀을 벨 돌날이나 낫이 있어야 벌초한다.")
        self.grave_tend_day[g.id] = self.day_no
        was_weedy = self.grave_weedy(g)
        g.tended = self.t
        self.graves_changed = True
        days = B["seongmyo.days"]
        food = next((f for f in OFFER if p.inv.get(f)), None)
        note = ""
        if food:
            p.take(food, 1)
            days *= 2 * self.dasik_offer(p, food)   # 다식이면 더 (songhwa.py)
            p.seongmyo_offer = getattr(p, "seongmyo_offer", 0) + 1
            note = f" {food}을(를) 올리고 절을 했다."
        chu = self.chuseok()
        if chu:
            days *= 2
            p.chuseok_visits = getattr(p, "chuseok_visits", 0) + 1
            for o in self.people.values():
                if o is not p and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) < 12:
                    o.joy = max(getattr(o, "joy", 0.0), B["yut.joy"])
                    if o.bot:
                        o.bot.chat_maybe("chuseok", 30)
            note += " 추석이다. 이웃들도 곁에서 고개를 숙인다."
        p.ancestor_until = max(getattr(p, "ancestor_until", 0.0), self.t) + days * CYCLE
        p.seongmyo = getattr(p, "seongmyo", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["yut.joy"])
        weed = "무성한 풀을" if was_weedy else "웃자란 풀을"
        p.say(f"{cut}로 {g.name}의 무덤에 {weed} 베었다.{note} 마음이 차분해진다. 앞서 간 이의 손끝이 곁에 있는 듯하다 (발명이 잘 된다).", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {g.name}의 무덤을 벌초했다.", p.x, p.y)
        return True

