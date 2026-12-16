"""당산나무 (오백일흔다섯째 장 "당산나무").

- 마을 들머리(불 피우던 평지에서 B["dsn.far"]m 남짓, 북쪽부터 집이 없는 곳)에 몇백 년 묵은 느티나무가 한 그루 서 있다.
  자리는 세계마다 땅을 보고 정한다 (물·벼랑·바위가 아닌 곳, 저장 안 함). 처음 B["dsn.see"]m 안에 오면 알아본다.
- 그늘에서 쉬기 (dsn_rest, 나무 곁 B["dsn.r"]m, 해 있을 때, 하루 한 번, 겨울엔 잎이 져 그늘이 없다):
  고단함 B["dsn.ease"], 더위 B["dsn.cool"]이 풀린다. 곁에 다른 사람이 있으면 수다가 늘어져
  외로움이 B["dsn.chat"] 풀리고 곁의 아는 주민마다 정 +1.
- 당산제 (dsn_offer, 해마다 한 번, 봄에만): 떡·시루떡·송편·약과·막걸리 가운데 하나를 나무 밑 돌 제단에 올린다.
  곁(B["dsn.fest"]m)의 아는 주민 모두 정 +B["dsn.bond"], 마을 이야기에 남는다.
  그해 내내 나무에 금줄이 걸려 있고 (모두에게 보인다), 올린 사람은 그해 그늘 쉼이 B["dsn.bless"]배로 잘 풀린다.
- 여름 한낮(낮 B["dsn.noon0"]~B["dsn.noon1"])엔 그날 마음 내킨 주민(B["dsn.shade"])이 그늘에 와서 앉는다 (bots.dsn_shade_maybe).
- 기록: dsn_seen, dsn_rests, dsn_chats, dsn_offers, dsn_year.
"""
import math
import zlib

from ..config import B
from ..core import CYCLE
from ..terrain import CAMP, CLIFF, DAY_LEN, ROCK, WATER, dist

OFFER = ("시루떡", "떡", "송편", "약과", "막걸리")


class DangsanSystem:
    COMMANDS = {"dsn_rest": ("_cmd_dsn_rest", True), "dsn_offer": ("_cmd_dsn_offer", True)}

    def dsn_spot(self):
        s = getattr(self, "_dsn_cache", None)
        if s:
            return s
        far = B["dsn.far"]
        for r in (far, far + 10, far + 20, far - 10):
            for k in range(16):
                a = math.radians(90 + (k + 1) // 2 * 22.5 * (1 if k % 2 else -1))   # 북쪽(강 위쪽)부터 양옆으로
                x, y = CAMP[0] + math.cos(a) * r, CAMP[1] - math.sin(a) * r
                ok = all(self.cell(x + dx, y + dy) not in (WATER, CLIFF, ROCK) for dx, dy in ((0, 0), (6, 0), (-6, 0), (0, 6), (0, -6)))
                ok = ok and not any(dist(st.x, st.y, x, y) < 9 for st in self.structs.values())
                if ok:
                    self._dsn_cache = (round(x, 1), round(y, 1))
                    return self._dsn_cache
        self._dsn_cache = (round(CAMP[0] + far, 1), round(CAMP[1], 1))
        return self._dsn_cache

    def _dsn_year(self):
        return (self.day_no - 1) // max(1, int(B["time.season_days"]) * 4)

    def _dsn_near(self, p, r):
        x, y = self.dsn_spot()
        return dist(x, y, p.x, p.y) <= r

    def dsn_roped(self):
        """올해 당산제를 지냈나 (누구든)."""
        y = self._dsn_year()
        return any(getattr(q, "dsn_year", None) == y for q in self.people.values() if not q.bot)

    def dsn_can_rest(self, p):
        return (not p.bot and self.season != "겨울" and self.dark < 0.5 and self._dsn_near(p, B["dsn.r"])
                and getattr(p, "dsn_rest_day", None) != self.day_no)

    def _dsn_gift(self, p):
        return next((it for it in OFFER if p.inv.get(it, 0) >= 1), None)

    def dsn_can_offer(self, p):
        return (not p.bot and self.season == "봄" and self._dsn_near(p, B["dsn.r"])
                and getattr(p, "dsn_year", None) != self._dsn_year())

    def _dsn_mates(self, p, r):
        return [o for o in self.people.values() if o is not p and o.alive and o.active and o.bot and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= r]

    def _cmd_dsn_rest(self, p, msg):
        if not self._dsn_near(p, B["dsn.r"]):
            return p.say("당산나무 그늘 밑으로 가자.") or True
        if self.season == "겨울":
            return p.say("잎이 다 져서 앙상한 가지 사이로 찬바람만 지나간다. 그늘은 여름 이야기다.") or True
        if self.dark >= 0.5:
            return p.say("밤의 당산나무는 어쩐지 으스스하다. 낮에 오자.") or True
        if getattr(p, "dsn_rest_day", None) == self.day_no:
            return p.say("오늘은 벌써 한참 쉬었다. 너무 늘어지면 일을 못 한다.") or True
        p.dsn_rest_day = self.day_no
        p.dsn_rests = getattr(p, "dsn_rests", 0) + 1
        k = B["dsn.bless"] if getattr(p, "dsn_year", None) == self._dsn_year() else 1.0
        if hasattr(self, "_mom_set"):
            self._mom_set(p, getattr(p, "fatigue", 0.0) - B["dsn.ease"] * k)
        p.heat = max(0.0, getattr(p, "heat", 0.0) - B["dsn.cool"] * k)
        mates = self._dsn_mates(p, B["dsn.r"] + 2)
        humans = [o for o in self.people.values() if o is not p and o.alive and o.active and not o.bot and dist(o.x, o.y, p.x, p.y) <= B["dsn.r"] + 2]
        if mates or humans:
            p.dsn_chats = getattr(p, "dsn_chats", 0) + 1
            self.lonely_ease(p, B["dsn.chat"])
            for o in mates:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            names = ", ".join(o.name for o in (mates + humans)[:3])
            p.say(f"느티나무 그늘에 {names}와(과) 나란히 앉았다. 바람이 잎을 쏴아 흔들고, 수다가 끝없이 늘어진다.", "good")
        else:
            p.say("커다란 느티나무 그늘에 등을 기대고 앉았다. 잎 사이로 햇빛이 아롱거린다. 땀이 식고 어깨가 풀린다.", "good")
        return True

    def _cmd_dsn_offer(self, p, msg):
        if not self._dsn_near(p, B["dsn.r"]):
            return p.say("당산나무 밑 돌 제단 앞에 서야 한다.") or True
        if self.season != "봄":
            return p.say("당산제는 봄에, 한 해를 여는 때에 지낸다.") or True
        if getattr(p, "dsn_year", None) == self._dsn_year():
            return p.say("올해 당산제는 이미 지냈다.") or True
        it = self._dsn_gift(p)
        if not it or not p.take(it, 1):
            return p.say("제단에 올릴 것이 없다. 떡이나 송편, 약과, 막걸리 하나면 된다.") or True
        p.dsn_year = self._dsn_year()
        p.dsn_offers = getattr(p, "dsn_offers", 0) + 1
        mates = self._dsn_mates(p, B["dsn.fest"])
        for o in mates:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["dsn.bond"])
        self.lonely_ease(p, B["dsn.chat"])
        self.chr_add(f"{p.name}이(가) 당산나무에 {it}을(를) 올리고 당산제를 지냈다" + (f" ({len(mates)}명이 함께 빌었다)" if mates else ""))
        tail = f" {', '.join(o.name for o in mates[:3])}도 모여 두 손을 모은다." if mates else ""
        p.say(f"돌 제단에 {it}을(를) 올리고 줄기에 새끼 금줄을 둘렀다. \"올 한 해 마을에 탈이 없게 해 주세요.\"{tail}", "good")
        return True

    def _step_dangsan(self, dt):
        self._dsn_acc = getattr(self, "_dsn_acc", 0.0) + dt
        if self._dsn_acc < 5.0:
            return
        self._dsn_acc = 0.0
        x, y = self.dsn_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "dsn_seen", None) or dist(x, y, p.x, p.y) > B["dsn.see"]:
                continue
            p.dsn_seen = self.day_no
            p.say("마을 들머리에 아름드리 느티나무가 서 있다. 몇백 년은 묵었을 듯하다. 여름엔 그늘에서 쉬고, 봄엔 당산제를 지내자.", "info")

    def dsn_shade_time(self, o):
        """bots.py: 여름 한낮(낮 B["dsn.noon0"]~B["dsn.noon1"]), 그날 B["dsn.shade"] 확률로 마음 내킨 주민."""
        if not o.bot or self.season != "여름" or self.dark >= 0.3:
            return False
        tod = self.t % CYCLE
        if not (DAY_LEN * B["dsn.noon0"] <= tod <= DAY_LEN * B["dsn.noon1"]):
            return False
        return zlib.crc32(f"dsh:{o.id}:{self.day_no}".encode()) % 1000 < B["dsn.shade"] * 1000

    def dsn_view(self, p):
        """모두에게: [x, y, 금줄, 겨울, 쉴 수 있나, 제 지낼 수 있나, 제물 있나]."""
        x, y = self.dsn_spot()
        if p.bot or dist(x, y, p.x, p.y) > 160:
            return None
        return [x, y, 1 if self.dsn_roped() else 0, 1 if self.season == "겨울" else 0,
                1 if self.dsn_can_rest(p) else 0, 1 if self.dsn_can_offer(p) else 0, 1 if self._dsn_gift(p) else 0]
