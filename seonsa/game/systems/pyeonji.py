"""편지와 우체통 (삼백서른째 장 "우체통").

- 편지(레시피: 한지 1 + 숯 1): 숯 끝을 갈아 한지에 꾹꾹 눌러 쓴다.
- 우체통(Struct "우체통", place "mailbox": 장작 3 + 돌 2 + 끈 1): 마을 어귀에 세우는 빨간 나무 통.
- 부치기(mail_post{id, to}): 우체통 곁에서 이름을 아는 사람(known) 누구에게나 편지를 부친다.
  받는 사람이 지금 없어도(접속하지 않아도) 편지는 기다린다 (받는 사람 p.mail = [[보낸 이 id, 날], ...], 저장).
  한 사람에게 하루 B["mail.per_day"]통까지.
- 읽기(mail_read{id}): 어느 우체통에서든 내게 온 편지를 꺼내 읽는다. 읽은 사람은 기쁨 B["mail.joy"]초,
  보낸 사람에게는 "편지를 읽었다"는 소식이 가고(곁에 없어도) 기쁨. 주민(bot)은 읽으면 helped +B["mail.helped"]
  하고 다음 날 아침 답장을 부친다 (보낸 사람 mail에 쌓인다).
- 기록: mail_sent, mail_read, mail_replies(주민 답장 받은 수).
"""
from ..config import B
from ..terrain import dist

LETTER, BOX = "편지", "우체통"
REPLIES = ("잘 지내요? 편지 고마워요. 덕분에 하루가 환했어요.", "글씨가 삐뚤빼뚤해도 마음은 잘 받았어요. 장날에 봐요.",
           "요즘 밤이 길어요. 불 꺼뜨리지 말고 몸조심해요.", "당신 편지를 읽고 집 생각이 났어요. 그래도 여기서 버텨 봐요.")


class PyeonjiSystem:
    COMMANDS = {"mail_post": ("_cmd_mail_post", True), "mail_read": ("_cmd_mail_read", True)}

    def _mail_box(self, p, sid):
        s = self.structs.get(sid)
        return s if s and s.kind == BOX and dist(s.x, s.y, p.x, p.y) <= 3.5 else None

    def mail_waiting(self, p):
        return len(getattr(p, "mail", None) or [])

    def mail_to_list(self, p):
        """편지를 부칠 수 있는 사람: 이름을 아는, 살아 있는 사람 (가까운 사이 먼저, 많아야 6)."""
        out = []
        for oid in getattr(p, "known", ()):
            o = self.people.get(oid)
            if o and o is not p and o.alive:
                out.append(o)
        out.sort(key=lambda o: (-(o.bot.helped.get(p.id, 0) if o.bot else 5), o.id))
        return [[o.id, o.name] for o in out[:6]]

    def _cmd_mail_post(self, p, msg):
        s = self._mail_box(p, msg.get("id"))
        if not s:
            return p.say("우체통 곁에서 편지를 부친다.")
        o = self.people.get(msg.get("to"))
        if not o or o is p or not o.alive or o.id not in p.known:
            return p.say("이름을 아는 사람에게만 부칠 수 있다.")
        if not p.has(LETTER):
            return p.say("부칠 편지가 없다. 한지에 숯으로 써 오자.")
        sent = getattr(p, "mail_day", None)
        if not sent or sent.get("_day") != self.day_no:
            sent = p.mail_day = {"_day": self.day_no}
        if sent.get(str(o.id), 0) >= B["mail.per_day"]:
            return p.say(f"{o.name}에게는 오늘 벌써 부쳤다. 내일 또 쓰자.")
        p.take(LETTER)
        sent[str(o.id)] = sent.get(str(o.id), 0) + 1
        o.mail = list(getattr(o, "mail", None) or []) + [[p.id, self.day_no]]
        p.mail_sent = getattr(p, "mail_sent", 0) + 1
        s.inv["편지"] = s.inv.get("편지", 0) + 1
        self.structs_changed = True
        if o.active and not o.bot:
            o.out.append({"k": "good", "m": f"우체통에 {self.label_for(o, p)}의 편지가 왔다! 우체통에 가서 꺼내 읽자."})
        p.say(f"{o.name}에게 편지를 부쳤다. 빨간 통 속으로 사각, 편지가 떨어진다.{' 지금은 곁에 없지만 돌아오면 읽겠지.' if not o.active else ''}", "good")
        return True

    def _cmd_mail_read(self, p, msg):
        s = self._mail_box(p, msg.get("id"))
        if not s:
            return p.say("우체통 곁에서 편지를 꺼낸다.")
        mail = list(getattr(p, "mail", None) or [])
        if not mail:
            return p.say("우체통이 비었다. 내게 온 편지는 없다.")
        p.mail = []
        names = []
        for fid, day in mail:
            o = self.people.get(fid)
            name = o.name if o else "누군가"
            names.append(name)
            p.mail_read = getattr(p, "mail_read", 0) + 1
            self.lonely_ease(p, B["lonely.letter"])   # 외로움 (oeroum.py)
            if o and o.alive:
                o.joy = max(getattr(o, "joy", 0.0), B["mail.joy"])
                if not o.bot and o.active:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 내 편지를 읽었다."})
            if day == "reply":
                p.mail_replies = getattr(p, "mail_replies", 0) + 1
                p.say(f"{name}의 답장: \"{REPLIES[(p.mail_replies + fid) % len(REPLIES)]}\"", "good")
        p.joy = max(getattr(p, "joy", 0.0), B["mail.joy"])
        s.inv["편지"] = max(0, s.inv.get("편지", 0) - len(mail))
        if s.inv["편지"] <= 0:
            s.inv.pop("편지", None)
        self.structs_changed = True
        p.say(f"우체통에서 편지 {len(mail)}통을 꺼내 읽었다 ({', '.join(dict.fromkeys(names))}). 꾹꾹 눌러 쓴 숯 글씨에 마음이 따뜻해진다.", "good")
        return True

    def _step_pyeonji(self, dt):
        """주민(bot)은 받은 편지를 하루 뒤 아침에 읽고 답장을 부친다."""
        if getattr(self, "_mail_day", None) == self.day_no or self.dark > 0.5:
            return
        self._mail_day = self.day_no
        for o in self.people.values():
            if not o.bot or not o.alive or not getattr(o, "mail", None):
                continue
            mail, o.mail = o.mail, []
            for fid, day in mail:
                p = self.people.get(fid)
                if not p or not p.alive or day == "reply":
                    continue
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["mail.helped"])
                o.mail_read = getattr(o, "mail_read", 0) + 1
                p.mail = list(getattr(p, "mail", None) or []) + [[o.id, "reply"]]
                if p.active and not p.bot:
                    p.out.append({"k": "good", "m": f"{self.label_for(p, o)}이(가) 내 편지를 읽고 답장을 부쳤다. 우체통에 가 보자."})
