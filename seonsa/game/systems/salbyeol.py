"""살별 (오백일흔여덟째 장 "살별").

- 해마다 한 번쯤 꼬리 긴 별(살별, 혜성)이 밤하늘에 며칠 걸린다: 해의 날((날-1) % B["cmt.every"])이
  B["cmt.start"]부터 B["cmt.nights"]일 동안, 어둠 ≥ B["cmt.dark"], 비·눈구름이 없을 때 보인다 (저장 안 함).
  처음 뜨는 밤엔 모두에게 알린다. 화면 하늘엔 긴 꼬리를 끄는 별이 그려진다 (S.wx.cmt).
- 살별 보기 (cmt_watch, 그 밤에 한 번): 기쁨 B["cmt.joy"]초, 외로움이 B["cmt.ease"] 풀린다. 처음 보면 마을 이야기에 남는다.
- 옛사람(이 땅 주민 가운데 겁 많은 이·요리사)은 살별을 난리의 징조로 여겨 벌벌 떤다 — 그 밤에 한 번 무섭다고 중얼거린다.
  곁(B["cmt.r"]m)에서 다독이면 (cmt_calm{id}, 살별 한 번에 주민마다 한 번)
  "얼음과 먼지 덩어리예요, 몇십 년마다 오는 손님이죠" — 정 +B["cmt.calm"].
- 기록: cmt_seen(본 살별 번), cmt_watches, cmt_calms, cmt_night(본 밤), cmt_calmed {봇 id: 살별 번호}.
"""
import zlib

from ..config import B
from ..core import CYCLE
from ..terrain import dist

SCARED = ("timid", "keeper")


class SalbyeolSystem:
    COMMANDS = {"cmt_watch": ("_cmd_cmt_watch", True), "cmt_calm": ("_cmd_cmt_calm", True)}

    def _cmt_night(self):
        return int(round(self.t / CYCLE))

    def cmt_index(self):
        """지금 살별 철이면 그 살별의 번호 (몇 번째 해), 아니면 None."""
        every = max(1, int(B["cmt.every"]))
        d = (self.day_no - 1) % every
        s = int(B["cmt.start"])
        if s <= d < s + int(B["cmt.nights"]) or (d == s + int(B["cmt.nights"]) and self.t % CYCLE < CYCLE / 2):
            return (self.day_no - 1) // every
        return None

    def cmt_on(self):
        return (self.cmt_index() is not None and self.dark >= B["cmt.dark"]
                and self.weather not in ("rain", "storm", "snow"))

    def _cmt_scared(self, o):
        return o.bot and getattr(o.bot, "role", None) in SCARED

    def _cmd_cmt_watch(self, p, msg):
        if not self.cmt_on():
            return p.say("지금은 하늘에 살별이 안 보인다.") or True
        if getattr(p, "cmt_night", None) == self._cmt_night():
            return p.say("오늘 밤은 이미 한참 올려다봤다. 목이 뻐근하다.") or True
        p.cmt_night = self._cmt_night()
        p.cmt_watches = getattr(p, "cmt_watches", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["cmt.joy"])
        self.lonely_ease(p, B["cmt.ease"])
        first = getattr(p, "cmt_watches", 0) == 1
        if first:
            self.chr_add(f"{p.name}이(가) 꼬리 긴 살별을 올려다보았다")
        p.say("목을 젖히고 살별을 올려다봤다. 희뿌연 꼬리가 하늘 반을 가로지른다. 회사 옥상에서 뉴스로만 듣던 혜성을 "
              "이런 데서 맨눈으로 보다니." if first else "살별 꼬리가 어제보다 조금 더 길어진 것 같다. 한참을 말없이 올려다봤다.", "good")
        return True

    def _cmt_calmed(self, p):
        c = getattr(p, "cmt_calmed", None)
        return dict(c) if isinstance(c, dict) else {}

    def _cmd_cmt_calm(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["cmt.r"]:
            return p.say("떠는 이웃 곁으로 가서 다독이자.") or True
        idx = self.cmt_index()
        if idx is None or not self.cmt_on():
            return p.say("하늘에 살별이 없다. 다독일 일이 없다.") or True
        if not self._cmt_scared(o):
            return p.say(f"{o.name}은(는) 무서워하기는커녕 신이 나서 하늘만 본다.") or True
        c = self._cmt_calmed(p)
        if c.get(str(o.id)) == idx:
            return p.say(f"{o.name}은(는) 이제 덜 무서워한다.") or True
        c[str(o.id)] = idx
        p.cmt_calmed = c
        p.cmt_calms = getattr(p, "cmt_calms", 0) + 1
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["cmt.calm"])
        p.say(f"\"{o.name}, 저건 얼음이랑 먼지 덩어리예요. 몇십 년마다 한 번씩 지나가는 손님이에요. 아무 일 없어요.\" "
              f"{o.name}이(가) 그제야 어깨를 편다. \"…정말요? 하늘이 무너지는 줄 알았어요.\"", "good")
        return True

    def _step_salbyeol(self, dt):
        self._cmt_acc = getattr(self, "_cmt_acc", 0.0) + dt
        if self._cmt_acc < 10.0:
            return
        self._cmt_acc = 0.0
        if not self.cmt_on():
            return
        idx, night = self.cmt_index(), self._cmt_night()
        for p in self.people.values():
            if not p.alive or not p.active:
                continue
            if not p.bot:
                if getattr(p, "cmt_seen_idx", None) != idx:
                    p.cmt_seen_idx = idx
                    p.cmt_seen = getattr(p, "cmt_seen", 0) + 1
                    p.say("밤하늘에 희뿌연 꼬리를 끄는 별이 걸렸다. 살별이다! 며칠은 밤마다 보일 것이다.", "info")
            elif self._cmt_scared(p) and getattr(p, "cmt_said", None) != night and zlib.crc32(f"cms:{p.id}:{night}:{int(self.t // 60)}".encode()) % 10 < 3:
                p.cmt_said = night
                line = ("하늘에 빗자루별이… 난리가 나려나 봐요.", "저 꼬리별 보면 안 된대요. 할머니가 그랬어요…",
                        "살별이 뜨면 흉년이 든다던데… 어떡해요.")[p.id % 3]
                self.command(p, {"t": "chat", "m": line})

    def cmt_view(self, p):
        if p.bot or not self.cmt_on():
            return None
        idx = self.cmt_index()
        c = self._cmt_calmed(p)
        calm = None
        bd = 30.0
        for o in self.people.values():
            if self._cmt_scared(o) and o.alive and o.active and o.id in p.known and c.get(str(o.id)) != idx:
                d = dist(o.x, o.y, p.x, p.y)
                if d < bd:
                    calm, bd = [o.id, o.name, round(o.x, 1), round(o.y, 1), 1 if d <= B["cmt.r"] else 0], d
        return {"watch": 1 if getattr(p, "cmt_night", None) != self._cmt_night() else 0, "calm": calm}
