"""오곡밥 (이백예순여섯째 장 "오곡밥").

- **오곡밥**(레시피, 쌀·조·콩·팥·보리 하나씩, 토기, 불, 세 그릇): 다섯 곡식을 섞어 지은 밥. 먹으면(food "ogok") 든든하다.
- 정월 대보름(봄 보름, bureom_day)엔 오곡밥을 이웃과 나눈다. "세 집 이상 오곡밥을 나눠야 한 해 복이 든다":
  대보름날 서로 다른 B["ogok.houses"]사람에게 오곡밥을 건네면(social._give → ogok_gift) 그해(봄~가을, daechu_year)
  곡식을 거둘 때 ×B["ogok.yield"] (farming harvest → ogok_yield).
- 대보름날 오곡밥을 먹으면 기쁨 B["ogok.joy"]초.
- 기록: ogok_made, ogok_eaten, ogok_given, ogok_to{year, ids}, ogok_luck(해), ogok_harvests.
"""
from ..config import B

RICE = "오곡밥"


class OgokSystem:
    COMMANDS = {}

    def ogok_made(self, p, name):
        if name == RICE:
            p.ogok_made = getattr(p, "ogok_made", 0) + 1

    def ogok_eat(self, p):
        p.ogok_eaten = getattr(p, "ogok_eaten", 0) + 1
        if self.bureom_day():
            p.say("대보름 오곡밥. 쌀·조·콩·팥·보리가 오도독 고소하다. 올 한 해 오곡이 잘 여물기를!", "good")
            p.joy = max(getattr(p, "joy", 0.0), B["ogok.joy"])

    def ogok_to_now(self, p):
        """올해 대보름에 오곡밥을 건넨 사람 id 목록."""
        rec = getattr(p, "ogok_to", None) or {}
        return list(rec.get("ids", [])) if rec.get("year") == self.daechu_year() else []

    def ogok_lucky(self, p):
        return getattr(p, "ogok_luck", None) == self.daechu_year()

    def ogok_gift(self, p, o, item):
        """_give 가 부른다."""
        if item != RICE:
            return
        p.ogok_given = getattr(p, "ogok_given", 0) + 1
        if not self.bureom_day():
            return
        year = self.daechu_year()
        ids = self.ogok_to_now(p)
        if o.id not in ids:
            ids.append(o.id)
        p.ogok_to = {"year": year, "ids": ids}
        o.known.add(p.id)
        p.known.add(o.id)
        need = int(B["ogok.houses"])
        if len(ids) >= need and not self.ogok_lucky(p):
            p.ogok_luck = year
            p.say(f"대보름에 {len(ids)}집과 오곡밥을 나눴다. 올 한 해 복이 든다! 가을 곡식이 넉넉하겠다.", "good")
        elif len(ids) < need:
            p.say(f"대보름 오곡밥을 나눴다 ({len(ids)}/{need}집). 세 집 넘게 나누면 한 해 복이 든다.", "good")
        if o.active and not o.bot:
            o.say(f"{self.label_for(o, p)}이(가) 대보름 오곡밥을 나눠 주었다. 고소한 냄새!", "good")
        for a in (p, o):
            a.joy = max(getattr(a, "joy", 0.0), B["ogok.joy"])

    def ogok_yield(self, p, n):
        """harvest 가 부른다: 대보름에 오곡밥을 나눈 해의 곡식."""
        if n <= 0 or not self.ogok_lucky(p):
            return n, ""
        p.ogok_harvests = getattr(p, "ogok_harvests", 0) + 1
        return max(n + 1, round(n * B["ogok.yield"])), " 대보름에 오곡밥을 나눈 복인지 이삭이 묵직하다."
