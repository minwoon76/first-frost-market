"""복조리 (이백마흔일곱째 장 "복조리").

- 조리(레시피, 대나무 2 + 끈 1): 가는 대오리를 엮어 만든 쌀 이는 도구.
  가방에 조리를 지니고 쌀밥·보리밥을 지으면 돌과 뉘를 골라내 B["jori.extra"] 확률로 한 그릇 더 나온다 (jori_made).
- 설날 무렵(봄 B["jori.days"]일째까지) 내 집에 조리를 걸면 복조리가 된다 (명령 jori_hang{집 id}, 조리 1 씀):
  집 inv "복조리" = 그해 번호 (daechu_year: 봄에 시작해 겨울에 끝나는 한 해). 복을 쌀알처럼 일어 담는다.
- 복조리 건 해엔 그 집 사람이 거두는 곡식이 B["jori.yield"]배 (farming, jori_yield).
- 기록: jori_made(만든 조리), jori_rinsed(일어 지은 밥), jori_extra(더 나온 그릇), jori_hung(건 해 수), jori_year, jori_harvests.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

SIEVE = "조리"
BOK = "복조리"
RICE = ("쌀밥", "보리밥")


class JoriSystem:
    COMMANDS = {"jori_hang": ("_cmd_jori_hang", True)}

    def jori_open(self):
        return self.season == "봄" and self.season_day()[0] <= int(B["jori.days"])

    def jori_made(self, p, name):
        """crafting 이 만든 뒤 부른다."""
        if name == SIEVE:
            p.jori_made = getattr(p, "jori_made", 0) + 1
            if p.jori_made <= 1:
                p.say("대오리를 촘촘히 엮어 조리를 만들었다. 쌀을 물에 일면 돌이 가라앉고 쌀만 건져진다.", "good")
            return
        if name not in RICE or not p.has(SIEVE):
            return
        p.jori_rinsed = getattr(p, "jori_rinsed", 0) + 1
        if self.rng.random() < B["jori.extra"]:
            got = p.add(name, 1)
            if got:
                p.jori_extra = getattr(p, "jori_extra", 0) + 1
                p.say(f"조리로 살살 일어 돌과 뉘를 골라냈더니 버릴 낟알이 없다. {name} 한 그릇이 더 나왔다.", "good")

    def jori_home(self, p):
        y = self.daechu_year()
        for s in self.structs.values():
            if s.inv.get(BOK, -1) == y and struct_role(s.kind) == "shelter" and s.owner is not None and s.owner in (p.id, getattr(p, "spouse", None)):
                return s
        return None

    def jori_yield(self, p, n):
        """harvest 가 부른다: 복조리 건 해의 곡식."""
        if n <= 0 or not self.jori_home(p):
            return n, ""
        p.jori_harvests = getattr(p, "jori_harvests", 0) + 1
        m = max(n + 1, round(n * B["jori.yield"]))
        return m, " 대문에 건 복조리 덕인지 낟알이 소복소복하다."

    def _cmd_jori_hang(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or struct_role(s.kind) != "shelter" or dist(s.x, s.y, p.x, p.y) > B["jori.reach"]:
            return p.say("내 집 대문 곁에서 건다.")
        if s.owner != p.id:
            return p.say("남의 집이다. 복조리는 내 집에 건다.")
        if not self.jori_open():
            return p.say(f"복조리는 설날 무렵(봄 {int(B['jori.days'])}일째까지) 건다.")
        if not p.has(SIEVE):
            return p.say("조리가 없다. 대나무 2와 끈으로 엮자.")
        y = self.daechu_year()
        if s.inv.get(BOK, -1) == y:
            return p.say("올해 복조리는 벌써 걸었다.")
        p.take(SIEVE)
        s.inv[BOK] = y
        self.structs_changed = True
        p.jori_hung = getattr(p, "jori_hung", 0) + 1
        p.jori_year = y
        p.say(f"새해 복을 쌀알처럼 일어 담으라고 대문 위에 복조리를 걸었다. 올해 거두는 곡식이 {B['jori.yield']:.2g}배로 소복하다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}네 대문에 복조리가 걸렸다.", s.x, s.y)
