"""쥐덫 (삼백열두째 장 "쥐덫").

- 쥐덫(나뭇가지 3 + 돌 1 + 끈 1): 납작한 돌을 가지로 버텨 세우고 미끼를 단 덫.
- 창고 곁(B["jt.reach"]m)에서 쥐덫을 놓는다 (명령 jt_set{id}): 창고 inv "쥐덫" (한 창고에 B["jt.max"]개까지).
- 쥐가 꾀어 곡식을 갉으려 할 때 놓인 쥐덫이 있으면 B["jt.catch"] 확률로 딸깍! 걸린다:
  곡식은 무사하고, 그 덫은 튕겨서(inv "튕긴 쥐덫") 다시 놓아야 한다 (같은 명령, 덫 없이도 다시 세운다).
- 남의 창고에 놓아 줘도 된다 (이웃 마음 B["jt.trust"]).
- 기록: jt_set (놓은 번), jt_caught (걸린 쥐, 창고 주인), jt_reset (다시 세운 번).
"""
from ..config import B
from ..terrain import dist

TRAP = "쥐덫"
SPRUNG = "튕긴 쥐덫"


class JwideotSystem:
    COMMANDS = {"jt_set": ("_cmd_jt_set", True)}

    def jt_catch(self, s):
        """grainjar: 쥐가 꾀었을 때. 걸리면 True (곡식이 무사하다)."""
        if s.inv.get(TRAP, 0) <= 0 or self.rng.random() >= B["jt.catch"]:
            return False
        s.inv[TRAP] -= 1
        if s.inv[TRAP] <= 0:
            del s.inv[TRAP]
        s.inv[SPRUNG] = s.inv.get(SPRUNG, 0) + 1
        self.structs_changed = True
        o = self.people.get(s.owner)
        if o:
            o.jt_caught = getattr(o, "jt_caught", 0) + 1
            if o.active:
                o.out.append({"k": "good", "m": "창고에서 딸깍! 쥐덫에 쥐가 걸렸다. 곡식은 무사하다. 덫을 다시 세워 두자."})
        return True

    def _cmd_jt_set(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "창고" or dist(s.x, s.y, p.x, p.y) > B["jt.reach"]:
            return p.say("창고 곁에서 쥐덫을 놓는다.")
        if s.inv.get(SPRUNG, 0) > 0:   # 튕긴 덫부터 다시 세운다
            s.inv[SPRUNG] -= 1
            if s.inv[SPRUNG] <= 0:
                del s.inv[SPRUNG]
            s.inv[TRAP] = s.inv.get(TRAP, 0) + 1
            self.structs_changed = True
            p.jt_reset = getattr(p, "jt_reset", 0) + 1
            return p.say("튕긴 쥐덫의 돌을 다시 버텨 세우고 미끼를 갈았다.", "good")
        if not p.has(TRAP):
            return p.say("놓을 쥐덫이 없다. 나뭇가지 3, 돌 1, 끈 1로 만들자.")
        if s.inv.get(TRAP, 0) >= int(B["jt.max"]):
            return p.say(f"이 창고엔 쥐덫이 {int(B['jt.max'])}개 놓여 있다. 더 놓을 자리가 없다.")
        p.take(TRAP, 1)
        s.inv[TRAP] = s.inv.get(TRAP, 0) + 1
        self.structs_changed = True
        p.jt_set = getattr(p, "jt_set", 0) + 1
        o = self.people.get(s.owner)
        if o is not None and o is not p:
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["jt.trust"])
            o.say(f"{self.label_for(o, p)}이(가) 내 창고에 쥐덫을 놓아 주었다.", "good")
        p.say(f"창고 구석 쥐구멍 앞에 쥐덫을 놓았다 ({s.inv[TRAP]}/{int(B['jt.max'])}). 쥐가 꾀면 딸깍 걸린다.", "good")
        return True
