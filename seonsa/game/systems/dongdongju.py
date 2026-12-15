"""동동주 (팔백여섯째 장 "동동주").

- 술독(brew.py)의 술이 거의 다 익어 갈 때(익음 B["ddj.lo"] 넘고 아직 다 익기 전), 위에 삭은 밥알이 동동 뜬다.
  그때 맑은 윗술을 조롱박으로 살살 뜨면 (ddj_scoop{id}) 막걸리 대신 **동동주** B["ddj.n"]사발을 얻는다.
  때를 놓쳐 다 익으면 그냥 막걸리 (술독 inv "익음"이 100이 되면 brew 가 막걸리로 바꾼다).
- 동동주(items food "ddj", tipsy 1): 막걸리보다 맑고 달아 기쁨이 크고 (B["ddj.joy"]), 몸이 데워진다.
- 이웃에게 건네면(social._give → ddj_gift) 막걸리보다 더 반가워한다 (helped +B["ddj.thanks"]).
- 기록: ddj_scoops, ddj_drunk, ddj_gifts.
"""
from ..config import B

JAR, DDJ = "술독", "동동주"


class DongdongjuSystem:
    COMMANDS = {"ddj_scoop": ("_cmd_ddj_scoop", True)}

    def ddj_ready(self, s):
        return s.kind == JAR and B["ddj.lo"] <= s.inv.get("익음", 0) < 100

    def _cmd_ddj_scoop(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != JAR:
            return p.say("술독 곁에서 뜬다.") or True
        if not self.ddj_ready(s):
            if s.inv.get("익음", 0) > 0:
                return p.say("아직 밥알이 뜨지 않았다. 조금 더 괴어야 한다.") or True
            return p.say("술독에 괴는 술이 없다.") or True
        n = int(B["ddj.n"])
        got = 0
        while got < n and p.add(DDJ) > 0:
            got += 1
        if not got:
            return p.say("가방이 꽉 찼다.", "warn") or True
        s.inv.pop("익음", None)
        s.inv.pop("밥", None)
        self.structs_changed = True
        p.ddj_scoops = getattr(p, "ddj_scoops", 0) + 1
        p.say(f"술독 위에 밥알이 동동 떠 있다. 조롱박으로 맑은 윗술만 살살 떠냈다. 동동주 {got}사발! 달큼한 냄새가 코끝을 간질인다.", "good")
        return True

    def ddj_drunk(self, p):
        """items 먹기: 동동주."""
        p.ddj_drunk = getattr(p, "ddj_drunk", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["ddj.joy"])
        if not p.bot:
            p.say("밥알 동동 뜬 동동주를 한 사발 들이켰다. 맑고 달다. 크으, 이 맛이지.", "good")

    def ddj_gift(self, p, o, item):
        if item != DDJ:
            return
        p.ddj_gifts = getattr(p, "ddj_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["ddj.thanks"])
