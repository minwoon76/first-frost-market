"""짚 둥우리 (칠백쉰째 장 "둥우리").

- 마른풀 6·끈 1로 "짚 둥우리"를 엮는다 (레시피). 닭이 알을 품고 낳는 짚 바구니.
- 넣기 (jdw_put{id}): 내 닭장 곁(B["jdw.reach"]m)에서 둥우리를 깔아 준다 → 닭장 짐 "둥우리" = 깐 날.
  B["jdw.days"]일 동안 닭이 아늑한 둥우리에서 B["jdw.lay"]배 빨리 알을 낳는다 (dakjang coop_lay_k → jdw_lay).
  날이 지나면 짚이 눌리고 더러워져 효과가 없다 — 새 둥우리로 갈아 주자 (헌 둥우리는 두엄 거리 마른풀 2로 돌아온다).
- 기록: jdw_puts.
"""
from ..config import B
from ..terrain import dist

KEY = "둥우리"


class JipdunguiSystem:
    COMMANDS = {"jdw_put": ("_cmd_jdw_put", True)}

    def jdw_fresh(self, s):
        d = s.inv.get(KEY)
        return d is not None and 0 <= self.day_no - int(d) < int(B["jdw.days"])

    def jdw_lay(self, s):
        return B["jdw.lay"] if self.jdw_fresh(s) else 1.0

    def _jdw_coop(self, p, sid=None):
        best = None
        for s in self.structs.values():
            if s.kind != "닭장" or s.owner != p.id or (sid is not None and s.id != sid):
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["jdw.reach"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_jdw_put(self, p, msg):
        s = self._jdw_coop(p, msg.get("id"))
        if s is None:
            return p.say("내 닭장 곁으로 가자.") or True
        if not p.has("짚 둥우리"):
            return p.say("깔 둥우리가 없다. 마른풀과 끈으로 엮자.") or True
        if self.jdw_fresh(s) and self.day_no - int(s.inv.get(KEY)) < int(B["jdw.days"]) // 2:
            return p.say("둥우리가 아직 폭신하다. 눌리면 갈아 주자.") or True
        old = s.inv.get(KEY) is not None
        p.take("짚 둥우리")
        s.inv[KEY] = self.day_no
        self.structs_changed = True
        p.jdw_puts = getattr(p, "jdw_puts", 0) + 1
        msg2 = ""
        if old:
            got = p.add("마른풀", 2)
            if got:
                msg2 = f" 눌린 헌 짚은 걷어 냈다 (마른풀 {got}, 두엄 거리)."
        hens = int(s.inv.get("닭", 0))
        tail = "꼬꼬댁— 암탉이 고개를 갸웃하더니 둥우리에 쏙 들어가 앉는다." if hens else "닭이 생기면 이 둥우리에서 알을 낳겠다."
        p.say(f"닭장 구석에 짚 둥우리를 폭신하게 깔아 주었다. {tail}{msg2}", "good")
        return True

    def jdw_view(self, p):
        """[곁 내 닭장 id(둥우리 깔 수 있으면), [[닭장 x, y, 둥우리 남은 날]…(40m 안 내 닭장)]] 또는 None."""
        if p.bot:
            return None
        mine = [s for s in self.structs.values() if s.kind == "닭장" and s.owner == p.id and dist(s.x, s.y, p.x, p.y) <= 40]
        if not mine and not p.has("짚 둥우리"):
            return None
        out = [[round(s.x, 1), round(s.y, 1), max(0, int(B["jdw.days"]) - (self.day_no - int(s.inv.get(KEY)))) if self.jdw_fresh(s) else 0]
               for s in mine]
        c = self._jdw_coop(p) if p.has("짚 둥우리") else None
        return [c.id if c else 0, out]
