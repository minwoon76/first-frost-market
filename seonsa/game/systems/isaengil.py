"""이웃 생일 (오백일흔둘째 장 "이웃 생일").

- 주민도 해마다(계절 길이 × 4일) 생일이 있다: 해의 몇째 날인지 이름으로 정해진다 (crc32, 저장 안 해도 늘 같다).
- 아는 주민 곁(B["nbd.r"]m)에서 생일을 물어 둔다 (nbd_ask{id}, 하루 한 번): p.nbd_known {봇 id: 해의 날}.
  알아 둔 생일이 다가오면 그날 아침 알려 준다 ("오늘은 ○○ 생일이다").
- 생일 당일 그 주민 곁에서 축하한다 (nbd_wish{id}, 해마다 한 번): 정 +B["nbd.wish"].
  가방에 먹을 것이 있으면 선물로 건넨다 (좋아하는 것이 있으면 그것, chwihyang): 정 +B["nbd.gift"], 최애면 +B["nbd.best"] 더.
  곁(B["nbd.party_r"]m)에 다른 아는 주민이 B["nbd.party_n"] 넘게 함께 있으면 **생일 잔치**: 모인 주민 모두 정 +1, 마을 이야기에 남는다.
- 묻지 않고도 생일을 맞혀 축하하면 (우연히 그날 곁에 있다) 더 놀란다.
- 기록: nbd_known, nbd_asked, nbd_wished, nbd_parties.
"""
import zlib

from ..config import B
from ..terrain import dist


class IsaengilSystem:
    COMMANDS = {"nbd_ask": ("_cmd_nbd_ask", True), "nbd_wish": ("_cmd_nbd_wish", True)}

    def _nbd_year(self):
        return int(B["time.season_days"]) * 4

    def nbd_day(self, o):
        """그 주민 생일이 해의 몇째 날인가 (0부터)."""
        return zlib.crc32(f"nbd:{o.name}".encode()) % self._nbd_year()

    def nbd_left(self, o):
        y = self._nbd_year()
        return (self.nbd_day(o) - (self.day_no - 1) % y) % y

    def _nbd_bot(self, p, bid, r=None):
        o = self.people.get(bid)
        if not o or not o.bot or not o.alive or o.id not in p.known:
            return None
        if r is not None and dist(o.x, o.y, p.x, p.y) > r:
            return None
        return o

    def _nbd_known(self, p):
        k = getattr(p, "nbd_known", None)
        return dict(k) if isinstance(k, dict) else {}

    def _cmd_nbd_ask(self, p, msg):
        o = self._nbd_bot(p, msg.get("id"), B["nbd.r"])
        if not o:
            return p.say("아는 이웃 곁에서 묻자.") or True
        k = self._nbd_known(p)
        if str(o.id) in k:
            left = self.nbd_left(o)
            return p.say(f"{o.name} 생일은 " + ("오늘이다!" if left == 0 else f"{left}일 뒤다.")) or True
        if getattr(p, "nbd_ask_day", None) == self.day_no:
            return p.say("오늘은 벌써 한 사람한테 물었다. 꼬치꼬치 캐물으면 이상하게 본다.") or True
        p.nbd_ask_day = self.day_no
        k[str(o.id)] = self.nbd_day(o)
        p.nbd_known = k
        p.nbd_asked = getattr(p, "nbd_asked", 0) + 1
        left = self.nbd_left(o)
        when = "오늘이에요, 사실." if left == 0 else ("내일이에요." if left == 1 else f"{left}일 뒤예요.")
        p.say(f"{o.name}: \"제 생일요? 지하철에서 떨어지기 전 달력으로 치면… {when} 왜요?\" 쑥스러워한다.", "info")
        return True

    def _nbd_gift(self, p, o):
        best = self.cwi_taste(o.id)[2] if hasattr(self, "cwi_taste") else None
        foods = self.ITEMS_FOOD() if hasattr(self, "ITEMS_FOOD") else set()
        if best and p.inv.get(best, 0) >= 1:
            return best, True
        for it, n in p.inv.items():
            if n >= 1 and it in foods:
                return it, False
        return None, False

    def _cmd_nbd_wish(self, p, msg):
        o = self._nbd_bot(p, msg.get("id"), B["nbd.r"])
        if not o:
            return p.say("생일인 이웃 곁에서 축하하자.") or True
        if self.nbd_left(o) != 0:
            return p.say(f"오늘은 {o.name} 생일이 아니다.") or True
        year = (self.day_no - 1) // self._nbd_year()
        done = dict(getattr(p, "nbd_done", None) or {})
        if done.get(str(o.id)) == year:
            return p.say(f"{o.name}에게 벌써 축하했다.") or True
        done[str(o.id)] = year
        p.nbd_done = done
        known = str(o.id) in self._nbd_known(p)
        gain = int(B["nbd.wish"])
        item, fav = self._nbd_gift(p, o)
        lines = [f"\"{o.name}, 생일 축하해요!\""]
        if item and p.take(item, 1):
            o.add(item, 1)
            gain += int(B["nbd.gift"]) + (int(B["nbd.best"]) if fav else 0)
            lines.append(f"{item}을(를) 손에 쥐여 주었다." + (" 제일 좋아하는 거다! 눈시울이 붉어진다." if fav else ""))
        if not known:
            lines.append(f"{o.name}: \"어떻게 알았어요? 아무한테도 말 안 했는데!\"")
            gain += 1
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + gain
        p.nbd_wished = getattr(p, "nbd_wished", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["nbd.joy"])
        guests = [q for q in self.people.values() if q.bot and q.alive and q.id != o.id and q.id in p.known
                  and dist(q.x, q.y, o.x, o.y) <= B["nbd.party_r"]]
        if len(guests) >= B["nbd.party_n"]:
            for q in guests + [o]:
                q.bot.helped[p.id] = q.bot.helped.get(p.id, 0) + 1
            p.nbd_parties = getattr(p, "nbd_parties", 0) + 1
            names = ", ".join(q.name for q in guests[:3])
            lines.append(f"{names}도 모여 손뼉을 치며 노래를 부른다. 생일 잔치다!")
            self.chr_add(f"{p.name}이(가) {o.name}의 생일 잔치를 열었다")
        else:
            lines.append(f"{o.name}이(가) 수줍게 웃는다. \"이런 데서 생일 축하를 다 받네요.\"")
        p.say(" ".join(lines), "good")
        return True

    def _step_isaengil(self, dt):
        """알아 둔 생일날 아침에 알려 준다."""
        self._nbd_acc = getattr(self, "_nbd_acc", 0.0) + dt
        if self._nbd_acc < 30.0:
            return
        self._nbd_acc = 0.0
        if self.dark >= 0.5:
            return
        for p in self.people.values():
            if p.bot or not p.active or getattr(p, "nbd_morning", None) == self.day_no:
                continue
            k = self._nbd_known(p)
            if not k:
                continue
            p.nbd_morning = self.day_no
            today = [self.people[int(i)].name for i in k if int(i) in self.people and self.people[int(i)].alive
                     and self.nbd_left(self.people[int(i)]) == 0]
            if today:
                p.say(f"오늘은 {', '.join(today)}의 생일이다. 곁에 가서 축하해 주자. 먹을 걸 하나 챙겨 가면 더 좋다.", "info")

    def nbd_view(self, p):
        if p.bot:
            return None
        k = self._nbd_known(p)
        year = (self.day_no - 1) // self._nbd_year()
        done = getattr(p, "nbd_done", None) or {}
        today, up = [], []
        for i in list(k.keys()):
            o = self.people.get(int(i))
            if not o or not o.alive:
                continue
            left = self.nbd_left(o)
            if left == 0 and done.get(str(o.id)) != year:
                today.append([o.id, o.name, round(o.x, 1), round(o.y, 1), 1 if dist(o.x, o.y, p.x, p.y) <= B["nbd.r"] else 0])
            elif 0 < left <= 3:
                up.append([o.id, o.name, left])
        ask = None
        if getattr(p, "nbd_ask_day", None) != self.day_no:
            best = None
            for o in self.people.values():
                if o.bot and o.alive and o.id in p.known and str(o.id) not in k:
                    d = dist(o.x, o.y, p.x, p.y)
                    if d <= B["nbd.r"] and (best is None or d < best[0]):
                        best = (d, o)
            if best:
                ask = [best[1].id, best[1].name, round(best[1].x, 1), round(best[1].y, 1)]
        if not today and not up and not ask:
            return None
        return {"today": today, "up": up, "ask": ask}
