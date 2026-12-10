"""한지 (백스물넷째 장 "한지").

- 뽕나무(닥나무 무리)에서 잎을 따다 보면 B["hanji.bark"] 확률로 **닥 껍질**을 벗긴다 (gathering → hanji_bark).
- 닥 껍질 2와 물 토기로 **한지** 2장을 뜬다 (레시피, 토기는 돌려받는다).
- 내 집 곁(B["hanji.reach"]m)에서 창호 바르기(changho{id}): 한지 B["hanji.need"]장으로 문과 창에 창호지를 바른다 (집 inv "창호").
  창호 바른 집은 바람을 막아 집 안 추위가 B["hanji.cold"]배가 된다 (thatch_cold).
- 편지(letter{to 또는 name, m}, 대화창에 "편지 이름 할 말"): 한지 1장에 글을 써서 아는 사람(이름을 아는 사람)에게 보낸다. 멀리 있어도 닿는다. 받는 이가 없으면 돌아온다.
- 기록: bark_peeled, changho_done, letters_sent, letters_got.
"""
from ..config import B
from .village import struct_role

BARK = "닥 껍질"
HANJI = "한지"


class HanjiSystem:
    COMMANDS = {
        "changho": ("_cmd_changho", True),
        "letter": ("_cmd_letter", True),
    }

    def hanji_bark(self, p, r):
        if r.kind != "mulberry" or self.rng.random() >= B["hanji.bark"]:
            return
        if p.add(BARK, 1) > 0:
            p.bark_peeled = getattr(p, "bark_peeled", 0) + 1
            p.out.append({"k": "got", "m": f"+{BARK}", "item": BARK})
            if not p.bot and p.bark_peeled <= 2:
                p.say("가지 껍질이 길게 벗겨졌다. 질기고 하얀 속껍질... 물에 불려 두들기면 종이가 되겠다!", "good")

    def hanji_cold(self, s):
        return B["hanji.cold"] if s is not None and s.inv.get("창호") else 1.0

    def _cmd_changho(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["hanji.reach"])
        if not s or struct_role(s.kind) != "shelter" or s.owner != p.id:
            return p.say("내 집 곁에서 바른다.")
        if s.inv.get("창호"):
            return p.say("이미 창호지를 발랐다. 바람 한 점 안 든다.")
        need = int(B["hanji.need"])
        if p.inv.get(HANJI, 0) < need:
            return p.say(f"한지가 {need}장 있어야 한다.")
        p.take(HANJI, need)
        s.inv["창호"] = 1
        self.structs_changed = True
        p.changho_done = getattr(p, "changho_done", 0) + 1
        p.say("풀을 쑤어 문살에 한지를 팽팽히 발랐다. 은은한 빛이 들고 황소바람이 멎었다.", "good")

    def _cmd_letter(self, p, msg):
        text = str(msg.get("m", "")).strip()[:120]
        o = self.people.get(msg.get("to"))
        if o is None and msg.get("name"):   # 이름으로: 아는 사람 가운데서 찾는다
            nm = str(msg.get("name"))
            o = next((q for q in self.people.values() if q.id in p.known and q.alive and q.name == nm), None)
        if not text:
            return p.say("쓸 말이 없다.")
        if not p.has(HANJI):
            return p.say("편지를 쓰려면 한지가 한 장 있어야 한다.")
        if not o or o is p or not o.alive or o.id not in p.known:
            return p.say("이름을 아는 사람에게만 보낼 수 있다.")
        p.take(HANJI, 1)
        p.letters_sent = getattr(p, "letters_sent", 0) + 1
        o.letters_got = getattr(o, "letters_got", 0) + 1
        o.out.append({"k": "chat", "who": p.id, "name": self.label_for(o, p), "m": f"[편지] {text}"})
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.say(f"{self.label_for(p, o)}에게 한지에 쓴 편지를 띄웠다.", "good")
