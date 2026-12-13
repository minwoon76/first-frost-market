"""월식 (육백서른한째 장 "월식").

- 보름밤 가운데 crc32("wsk:날") % B["wsk.every"] == 0 인 밤, 밤이 B["wsk.start"]만큼 지났을 때부터 B["wsk.len"] 동안
  달이 지구 그림자에 들어가 붉게 물든다 (wsk_depth 0~1, 가운데가 가장 붉다). 비·눈보라 밤엔 안 보인다.
  그림: 하늘 왼쪽 위 붉은 달 (render drawBloodMoon), 온 땅이 불그스름.
- 구경(wsk_watch): 월식마다 한 번. 기쁨 B["wsk.joy"]초, 외로움 −B["wsk.ease"]. 처음이면 연대기.
- 그림자 보여 주기(wsk_show{id}): 불가(fire_at)에서 곁 B["wsk.r"]m 아는 이웃에게, 불빛 앞에 주먹(지구)과 열매(달)를 대고
  그림자를 보여 준다. 이웃마다 한 번 배운다 (p.wsk_taught 저장, 정 +B["wsk.calm"]).
  "해가 지구를 비추면 그림자가 생기고, 달이 그 그림자에 들어가면 붉어져요."
- 겁 많은 이웃(timid·keeper)은 월식 밤에 무서워한다 (_step_wolsik, crc32 말). 배운 이웃이 곁(B["wsk.spread_r"]m)에 있으면
  대신 일러 주어 덜 무서워한다 → 가르친 사람의 wsk_spread +1 (아는 것이 퍼진다).
- 기록: wsk_seen, wsk_watches, wsk_shows, wsk_spread.
"""
import math
import zlib

from ..config import B
from ..terrain import DAY_LEN, CYCLE, dist

SCARED = ("timid", "keeper")


class WolsikSystem:
    COMMANDS = {"wsk_watch": ("_cmd_wsk_watch", True), "wsk_show": ("_cmd_wsk_show", True)}

    def wsk_night(self, day=None):
        d = self.day_no if day is None else day
        return self.full_moon(d) and zlib.crc32(f"wsk:{d}".encode()) % max(1, int(B["wsk.every"])) == 0

    def wsk_depth(self):
        if not self.wsk_night():
            return 0.0
        tod = self.t % CYCLE
        if tod < DAY_LEN:
            return 0.0
        k = ((tod - DAY_LEN) / (CYCLE - DAY_LEN) - B["wsk.start"]) / max(0.01, B["wsk.len"])
        if not 0.0 <= k <= 1.0:
            return 0.0
        return math.sin(math.pi * k)

    def wsk_on(self):
        return self.wsk_depth() > 0.05 and self.weather not in ("rain", "storm", "snow", "cloudy")

    def _wsk_taught(self, p):
        t = getattr(p, "wsk_taught", None)
        return list(t) if isinstance(t, (list, tuple)) else []

    def _cmd_wsk_watch(self, p, msg):
        if not self.wsk_on():
            return p.say("지금 달은 여느 보름달이다.") or True
        if getattr(p, "wsk_watch_day", None) == self.day_no:
            return p.say("붉은 달을 한참 올려다봤다.") or True
        p.wsk_watch_day = self.day_no
        p.wsk_watches = getattr(p, "wsk_watches", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["wsk.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["wsk.ease"])
        if p.wsk_watches == 1:
            self.chr_add(f"{p.name}이(가) 붉게 물든 보름달을 올려다보았다")
            p.say("보름달이 한쪽부터 먹혀 들어가더니 핏빛으로 물들었다. 개기월식이다. 회사 다닐 땐 뉴스 알림만 보고 넘겼는데...", "good")
        else:
            p.say("붉은 달이 구릿빛으로 타오른다. 숨죽이고 올려다봤다.", "good")
        return True

    def _cmd_wsk_show(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["wsk.r"]:
            return p.say("곁의 아는 이웃에게 보여 주자.") or True
        if not self.fire_at(p.x, p.y):
            return p.say("불빛이 있어야 그림자를 보여 줄 수 있다. 불가로 가자.") or True
        taught = self._wsk_taught(p)
        if o.id in taught:
            return p.say(f"{o.name}은(는) 벌써 안다. 오히려 남한테 일러 준다.") or True
        taught.append(o.id)
        p.wsk_taught = taught
        p.wsk_shows = getattr(p, "wsk_shows", 0) + 1
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["wsk.calm"])
        p.say(f"불빛 앞에 주먹을 대고 그 그림자 속으로 열매를 천천히 밀어 넣었다. \"이게 해, 이게 땅, 이게 달이에요.\" "
              f"{o.name}이(가) 눈을 동그랗게 뜬다. \"그럼 불개가 문 게 아니라... 우리 그림자예요?\"", "good")
        if self.wsk_on():
            o.say("하나도 안 무섭네! 다른 사람한테도 알려 줘야지.")
        return True

    def _step_wolsik(self, dt):
        self._wsk_acc = getattr(self, "_wsk_acc", 0.0) + dt
        if self._wsk_acc < 10.0:
            return
        self._wsk_acc = 0.0
        if not self.wsk_on():
            return
        day = self.day_no
        teachers = {}
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            for bid in self._wsk_taught(p):
                teachers.setdefault(bid, p)
            if p.active and getattr(p, "wsk_seen_day", None) != day:
                p.wsk_seen_day = day
                p.wsk_seen = getattr(p, "wsk_seen", 0) + 1
                p.say("보름달 한쪽이 거뭇하게 먹혀 들어간다. 월식이다!", "info")
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or getattr(o.bot, "role", None) not in SCARED or o.id in teachers:
                continue
            if getattr(o, "wsk_said", None) == day:
                continue
            helper = next((q for q in self.people.values() if q.id in teachers and q.alive and q is not o
                           and dist(q.x, q.y, o.x, o.y) <= B["wsk.spread_r"]), None)
            if helper:
                o.wsk_said = day
                t = teachers[helper.id]
                t.wsk_spread = getattr(t, "wsk_spread", 0) + 1
                self.command(helper, {"t": "chat", "m": f"무서워 마. {t.name}이(가) 그러는데 저건 우리 땅 그림자래."})
                self.command(o, {"t": "chat", "m": "그림자? ...그렇구나. 그럼 좀 덜 무섭다."})
            elif zlib.crc32(f"wsk:{o.id}:{day}:{int(self.t // 60)}".encode()) % 10 < 3:
                o.wsk_said = day
                self.command(o, {"t": "chat", "m": ("불개가 달을 물어뜯어요! 피가 흘러요...", "달이 핏빛이야. 무슨 난리가 나려고...",
                                                     "솥뚜껑이라도 두드려야 하나요? 달님이 먹혀요!")[o.id % 3]})

    def wsk_view(self, p):
        """[깊이, 구경 가능, 보여 줄 이웃 [id, 이름] 또는 null, 가르친 수] — 월식 밤만."""
        if p.bot or not self.wsk_on():
            return None
        taught = self._wsk_taught(p)
        show = None
        if self.fire_at(p.x, p.y):
            for o in self.people.values():
                if o.bot and o.alive and o.id in p.known and o.id not in taught and dist(o.x, o.y, p.x, p.y) <= B["wsk.r"]:
                    show = [o.id, o.name]
                    break
        return [round(self.wsk_depth(), 2), 1 if getattr(p, "wsk_watch_day", None) != self.day_no else 0, show, len(taught)]
