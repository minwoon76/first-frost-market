"""나눔 뒤주 (삼백스물셋째 장 "나눔 뒤주").

- 나눔 뒤주(장작 4 + 끈 1, 돌도끼; Struct "나눔 뒤주", place "duiju"): 마개에 "누구든 열 수 있다(타인능해)"고 새긴 쌀 뒤주.
  창고와 달리 마을 사람이 아니어도, 갓 온 사람도 열 수 있다.
- 넣기(dj_put{id, item}): 누구나 먹을 것을 B["dj.cap"]개까지 넣는다. 남을 위해 넣으면 기록 dj_put, 마음이 흐뭇하다.
- 꺼내 먹기(dj_take{id}): 배가 B["dj.hungry"] 아래면 뒤주 곁(B["dj.reach"]m)에서 가장 든든한 것 하나를 그 자리에서 먹는다
  (가방이 차도 된다). 남의 뒤주는 하루 B["dj.per_day"]번까지. 주인에게 "누군가 끼니를 이었다"고 알린다.
- 기록: dj_built, dj_put, dj_got(남의 뒤주에서 먹은 번), dj_given(내 뒤주에서 남이 먹은 번), dj_day, dj_today.
"""
from ..config import B, ITEMS
from ..terrain import dist

CHEST = "나눔 뒤주"


def _food(item):
    f = (ITEMS.get(item) or {}).get("food")
    if not f or f.get("poison") or f.get("tipsy") or f.get("ginseng") or f.get("keep") or f.get("sick_chance"):
        return None
    return f


class DuijuSystem:
    COMMANDS = {"dj_put": ("_cmd_dj_put", True), "dj_take": ("_cmd_dj_take", True)}

    def dj_built(self, p, name):
        if name != CHEST:
            return
        p.dj_built = getattr(p, "dj_built", 0) + 1
        if p.dj_built <= 1 and not p.bot:
            p.say("뒤주 마개에 '누구든 열 수 있다'고 새겼다. 배고픈 이는 누구라도 한 끼 꺼내 먹고 가라는 뜻이다.", "good")

    def _dj(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != CHEST or dist(s.x, s.y, p.x, p.y) > B["dj.reach"]:
            return None
        return s

    @staticmethod
    def dj_count(s):
        return sum(n for k, n in s.inv.items() if _food(k))

    def _cmd_dj_put(self, p, msg):
        s = self._dj(p, msg)
        if not s:
            return p.say("나눔 뒤주 곁에서 넣는다.")
        item = msg.get("item")
        if not _food(item) or not p.inv.get(item):
            return p.say("뒤주엔 먹을 것만 넣는다.")
        n = min(p.inv[item], int(msg.get("n") or 1), int(B["dj.cap"]) - self.dj_count(s))
        if n <= 0:
            return p.say("뒤주가 가득 찼다.")
        p.take(item, n)
        s.inv[item] = s.inv.get(item, 0) + n
        self.structs_changed = True
        p.dj_put = getattr(p, "dj_put", 0) + n
        p.joy = max(getattr(p, "joy", 0.0), B["dj.joy"])
        p.say(f"뒤주에 {item} {n}을(를) 넣었다. 누군가 배고픈 밤에 꺼내 먹겠지. 마음이 흐뭇하다.", "good")
        return True

    def _cmd_dj_take(self, p, msg):
        s = self._dj(p, msg)
        if not s:
            return p.say("나눔 뒤주 곁에서 꺼낸다.")
        if p.hunger >= B["dj.hungry"]:
            return p.say("아직 배가 덜 고프다. 더 배고픈 이를 위해 남겨 두자.")
        mine = s.owner == p.id
        if not mine:
            if getattr(p, "dj_day", -1) != self.day_no:
                p.dj_day, p.dj_today = self.day_no, 0
            if p.dj_today >= B["dj.per_day"]:
                return p.say("오늘은 이미 얻어먹었다. 남은 것은 다른 이의 몫이다.")
        foods = [(k, _food(k)) for k, n in s.inv.items() if n > 0 and _food(k)]
        if not foods:
            return p.say("뒤주가 텅 비었다.")
        item, spec = max(foods, key=lambda kv: kv[1].get("hunger", 0))
        s.inv[item] -= 1
        if s.inv[item] <= 0:
            del s.inv[item]
        self.structs_changed = True
        p.inv[item] = p.inv.get(item, 0) + 1   # 그 자리에서 먹는다 (가방이 차도)
        self._eat(p, item, spec)
        if mine:
            return True
        p.dj_today += 1
        p.dj_got = getattr(p, "dj_got", 0) + 1
        o = self.people.get(s.owner)
        if o:
            o.dj_given = getattr(o, "dj_given", 0) + 1
            o.joy = max(getattr(o, "joy", 0.0), B["dj.joy"])
            if o.active and not o.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 나눔 뒤주에서 {item}을(를) 꺼내 먹고 갔다. 누군가 끼니를 이었다."})
        if not p.bot:
            p.say(f"'누구든 열 수 있다'는 뒤주에서 {item}을(를) 꺼내 먹었다. 고마운 사람이 있다.", "good")
        return True
