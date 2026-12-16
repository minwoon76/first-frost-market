"""거북놀이 (팔백서른여덟째 장 "거북놀이").

- 거북 탈(레시피: 마른풀 6 + 끈 2): 수숫대·짚을 엮어 등딱지를 만들고 머리를 내민 커다란 거북. 둘이 들어가 엎드려 기어간다.
- 가을 낮, 거북 탈을 지니고 곁(B["gbk.call"]m)의 주민들 앞에서 놀이를 열면(gbk_start) 주민들이 따라나선다
  (bot listen_to + 내 gather_until, B["gbk.secs"]초). 한 해(가을)에 한 번.
- 놀이 동안 남의 집(쉼터, 주인이 나 아닌 것) 곁(B["gbk.reach"]m)에 가면 저절로 "거북이 왔소! 동해 바다 건너온 거북이가
  배가 고파 쓰러졌소!" 하고 쓰러지는 시늉을 한다. 집주인(주민)은 먹을 것을 내준다(가방 먹을거리 하나, 없으면 떡).
  거북이는 벌떡 일어나 춤추고, 따라온 모두가 기쁘다. 같은 집은 한 번.
- B["gbk.need"]집을 돌면 놀이가 끝나고 마을에 복이 든다: 따라온 주민 모두 정 +1, 나는 B["gbk.luck"]일 동안 운(돌 맞을 일 덜)이 아니라
  간단히 기쁨이 오래 간다(joy 최대). 놀이 시간이 다 되면 그냥 끝난다.
- 기록: gbk_plays, gbk_houses, gbk_done, gbk_food.
"""
import random

from ..config import B, ITEMS
from ..terrain import dist
from .village import struct_role

MASK = "거북 탈"
GIFT = "떡"


class GeobukSystem:
    COMMANDS = {"gbk_start": ("_cmd_gbk_start", True)}

    def _gbk_rng(self):
        r = getattr(self, "_gbk_r", None)
        if r is None:
            r = self._gbk_r = random.Random(47)
        return r

    def _gbk_year(self):
        return (self.day_no - 1) // max(1, int(B["time.season_days"]) * 4)

    def _gbk_bots(self, p, r):
        return [o for o in self.people.values() if o.bot and o.alive and not o.downed and not getattr(o, "waiting_train", False)
                and dist(o.x, o.y, p.x, p.y) <= r]

    def gbk_can(self, p):
        return (self.season == "가을" and self.dark < 0.4 and p.inv.get(MASK) and not getattr(p, "gbk_on", None)
                and getattr(p, "gbk_year", -1) != self._gbk_year())

    def _cmd_gbk_start(self, p, msg):
        if not p.inv.get(MASK):
            return p.say("거북 탈이 없다. 마른풀과 끈으로 엮자.") or True
        if self.season != "가을":
            return p.say("거북놀이는 가을 한가위 무렵에 한다.") or True
        if self.dark >= 0.4:
            return p.say("어둡다. 날 밝을 때 돌자.") or True
        if getattr(p, "gbk_on", None):
            return p.say("벌써 거북놀이 중이다.") or True
        if getattr(p, "gbk_year", -1) == self._gbk_year():
            return p.say("올가을 거북놀이는 벌써 했다. 내년 가을에.") or True
        crew = self._gbk_bots(p, B["gbk.call"])
        if not crew:
            return p.say("같이 탈을 쓰고 따라다닐 이웃이 없다. 주민들 곁에서 열자.") or True
        for o in crew:
            if getattr(o.bot, "listen_to", None) in (None, p.id):
                o.bot.listen_to = p.id
        p.gather_until = self.t + B["gbk.secs"]
        p.gather_at = None
        p.gbk_on = {"until": self.t + B["gbk.secs"], "houses": [], "crew": [o.id for o in crew]}
        p.gbk_year = self._gbk_year()
        p.gbk_plays = getattr(p, "gbk_plays", 0) + 1
        names = ", ".join(self.label_for(p, o) for o in crew[:3])
        p.say(f"거북 탈을 뒤집어쓰고 엉금엉금! {names}이(가) 꽹과리를 치며 따라나선다. 이웃집을 돌며 \"거북이 왔소!\" 하자.", "good")
        self.broadcast(f"♪ 덩더쿵— {p.name}네 거북이가 마을을 돈다!", "sound", p.x, p.y, 60)
        return True

    def _gbk_house_at(self, p, done):
        for s in self.structs.values():
            if s.owner == p.id or s.id in done or struct_role(s.kind) != "shelter":
                continue
            if dist(s.x, s.y, p.x, p.y) <= B["gbk.reach"]:
                return s
        return None

    def _gbk_food_from(self, host):
        if host is None:
            return GIFT
        foods = [k for k, n in host.inv.items() if n > 0 and (ITEMS.get(k) or {}).get("food") and not (ITEMS[k]["food"].get("poison") or ITEMS[k]["food"].get("sick_chance"))]
        if foods:
            k = self._gbk_rng().choice(foods)
            host.take(k)
            return k
        return GIFT

    def _gbk_end(self, p, done):
        g = p.gbk_on
        p.gbk_on = None
        if getattr(p, "gather_until", 0) > self.t:
            p.gather_until = self.t
        if done:
            p.gbk_done = getattr(p, "gbk_done", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["gbk.joy"] * 2)
            for oid in g["crew"]:
                o = self.people.get(oid)
                if o and o.bot:
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            p.say(f"집 {len(g['houses'])}곳을 다 돌았다! 거북이가 기운을 차려 동해 바다로 돌아간단다. \"이 마을 올해도 무탈하고 풍년 들어라!\" 다들 배를 잡고 웃는다.", "good")
        else:
            p.say("거북이가 지쳐 탈을 벗었다. 거북놀이를 마쳤다.", "info")

    def _step_geobuk(self, dt):
        self._gbk_acc = getattr(self, "_gbk_acc", 0.0) + dt
        if self._gbk_acc < 1.0:
            return
        self._gbk_acc = 0.0
        for p in self.people.values():
            g = getattr(p, "gbk_on", None)
            if not g:
                continue
            if not p.alive or self.t >= g["until"] or self.dark >= 0.5 or not p.inv.get(MASK):
                self._gbk_end(p, False)
                continue
            s = self._gbk_house_at(p, g["houses"])
            if not s:
                continue
            g["houses"].append(s.id)
            host = self.people.get(s.owner)
            food = self._gbk_food_from(host if host and host.alive else None)
            got = p.add(food, 1)
            p.gbk_houses = getattr(p, "gbk_houses", 0) + 1
            if got:
                p.gbk_food = getattr(p, "gbk_food", 0) + 1
                p.out.append({"k": "got", "m": f"+{food}", "item": food})
            p.joy = max(getattr(p, "joy", 0.0), B["gbk.joy"])
            hn = self.label_for(p, host) if host else "빈집"
            p.say(f"\"거북이 왔소! 동해 바다 건너온 거북이가 배가 고파 쓰러졌소!\" 털썩— {hn}이(가) 웃으며 {food}을(를) 내준다. 거북이가 벌떡 일어나 덩실덩실!", "good")
            for oid in g["crew"]:
                o = self.people.get(oid)
                if o and o.bot:
                    o.joy = max(getattr(o, "joy", 0.0), B["gbk.joy"])
            if host and not host.bot and host.active:
                host.say(f"{self.label_for(host, p)}네 거북이가 우리 집에 왔다! 먹을 것을 내주자 춤을 춘다.", "good")
            if len(g["houses"]) >= B["gbk.need"]:
                self._gbk_end(p, True)

    def gbk_view(self, p):
        """놀이 중: [1, 돈 집 수, 남은 초, 필요 집 수, 가까운 남의 집 x, y] / 열 수 있음: [0, 곁 주민 있나]"""
        if p is None or p.bot:
            return None
        g = getattr(p, "gbk_on", None)
        if g:
            near = None
            best = None
            for s in self.structs.values():
                if s.owner == p.id or s.id in g["houses"] or struct_role(s.kind) != "shelter":
                    continue
                d = dist(s.x, s.y, p.x, p.y)
                if d <= 300 and (best is None or d < best):
                    best, near = d, s
            return [1, len(g["houses"]), max(0, int(g["until"] - self.t)), int(B["gbk.need"]),
                    round(near.x, 1) if near else None, round(near.y, 1) if near else None]
        if self.season == "가을" and self.dark < 0.4 and getattr(p, "gbk_year", -1) != self._gbk_year():
            return [0, 1 if self._gbk_bots(p, B["gbk.call"]) else 0]
        return None
