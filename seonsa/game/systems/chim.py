"""침술 (백여섯째 장 "침술").

- 뼈를 갈아 만든 **침**(뼈 2, 숫돌·돌날로 갈아서: 뼈 2 + 돌날 도구)으로 앓거나 다친 이웃을 놓아 준다(chim{id}).
  곁(B["chim.reach"]m)의 사람에게 B["chim.time"]초 동안 침을 놓으면: 앓는 시간이 B["chim.ill"]배로 줄고
  (남은 시간이 B["chim.cure_below"]초 밑이면 바로 낫는다), 체력 B["chim.heal"]·기력 B["chim.stamina"]이 돌아온다.
- 한 사람에게 B["chim.gap"]초에 한 번. 자기 몸엔 못 놓는다. 주민은 고마워한다 (helped +B["chim.trust"]).
- 침을 놓을수록 손이 익어(chim_skill, 최대 10) 체력이 더 돌아온다 (+skill×B["chim.skill"]).
- 기록: chim_count, chim_cured, chim_skill.
"""
from ..config import B
from ..terrain import dist


class ChimSystem:
    COMMANDS = {
        "chim": ("_cmd_chim", True),
    }

    def _cmd_chim(self, p, msg):
        if not p.has("침"):
            return p.say("침이 없다. 뼈를 갈아 만들자.")
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.active or dist(o.x, o.y, p.x, p.y) > B["chim.reach"]:
            return p.say("침은 곁의 다른 사람에게 놓는다.")
        if not getattr(o, "ill", "") and o.hp >= B["chim.hurt_below"] and not o.downed:
            return p.say(f"{self.label_for(p, o)}은(는) 아픈 데가 없다.")
        last = getattr(o, "chim_at", -1e9)
        if self.t - last < B["chim.gap"]:
            return p.say(f"방금 침을 맞았다. {int((B['chim.gap'] - (self.t - last)) / 60) + 1}분쯤 뒤에 또.")
        self._set_action(p, "chim", B["chim.time"], {"pid": o.id})
        return True

    def _finish_chim(self, p, a):
        o = self.people.get(a.get("pid"))
        if not o or not o.active or dist(o.x, o.y, p.x, p.y) > B["chim.reach"] + 1.0:
            return p.say("침을 놓다 말았다. 곁에 있어야 한다.")
        o.chim_at = self.t
        skill = min(10, getattr(p, "chim_skill", 0))
        heal = B["chim.heal"] + skill * B["chim.skill"]
        o.hp = min(100.0, o.hp + heal)
        o.stamina = min(100.0, o.stamina + B["chim.stamina"])
        cured = False
        if getattr(o, "ill", ""):
            o.ill_t = getattr(o, "ill_t", 0.0) * B["chim.ill"]
            if o.ill_t < B["chim.cure_below"]:
                cured = self.cure(o, by=p)
        p.chim_skill = min(10, skill + 1)
        p.chim_count = getattr(p, "chim_count", 0) + 1
        if cured:
            p.chim_cured = getattr(p, "chim_cured", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + B["chim.trust"]
            o.bot.chat_maybe("chim", 20)
        who = self.label_for(p, o)
        p.say(f"{who}의 손등과 발등 혈자리에 침을 놓았다. 낯빛이 한결 낫다." + (" 병이 씻은 듯 나았다!" if cured else ""), "good")
        if not o.bot:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 침을 놓아 주었다. 따끔하더니 몸이 가뿐하다."})
        return True
