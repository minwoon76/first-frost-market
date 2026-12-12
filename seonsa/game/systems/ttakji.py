"""딱지치기 (사백쉰아홉째 장 "딱지").

- **딱지**(레시피: 한지 2 → 둘): 한지 두 장을 엇갈려 접은 네모 딱지. 골목에서 해 질 때까지 치던 그것.
- 딱지치기(ttak_play{id}): 곁(B["ttak.r"]m) 사람과 한 판. 둘 다 딱지가 있어야 한다 (주민은 주머니에 몇 장씩 있다: bot ttak).
  내가 넘길 확률 = 0.5 + (내 솜씨 - 상대 솜씨) × B["ttak.skill"] (B["ttak.min"]~1-B["ttak.min"]).
  넘기면 상대 딱지 한 장을 딴다. 한 판마다 둘 다 솜씨(ttak_skill)가 는다 (B["ttak.skill_max"]까지).
  같은 사람과는 B["ttak.rest"]초에 한 판. 둘 다 이름을 알고, 이긴 쪽은 기쁘다 (B["ttak.joy"]초).
- 주민 딱지 가운데 드물게(B["ttak.king"]) **왕딱지**가 섞여 있다: 따면 동네 자랑. 왕딱지로 치면 솜씨 +B["ttak.king_skill"].
- 기록: ttak_made, ttak_plays, ttak_wins, ttak_best(한때 가장 많이 가진 딱지), ttak_kings.
"""
from ..config import B
from ..terrain import dist

TTAK, KING = "딱지", "왕딱지"


class TtakjiSystem:
    COMMANDS = {"ttak_play": ("_cmd_ttak_play", True)}

    def ttak_made(self, p, name):
        if name != TTAK:
            return
        p.ttak_made = getattr(p, "ttak_made", 0) + 1
        if p.ttak_made <= 1 and not p.bot:
            p.say("한지 두 장을 길게 접어 엇갈려 끼우고 네 귀를 접어 넣었다. 골목에서 해 질 때까지 치던 그 딱지.", "good")
        self._ttak_best(p)

    def _ttak_best(self, p):
        n = p.inv.get(TTAK, 0) + p.inv.get(KING, 0)
        if n > getattr(p, "ttak_best", 0):
            p.ttak_best = n

    def _ttak_have(self, o):
        if o.bot:
            if getattr(o.bot, "ttak", None) is None:
                o.bot.ttak = 2 + int(self.rng.random() * 4)
                o.bot.ttak_king = self.rng.random() < B["ttak.king"]
            return o.bot.ttak > 0
        return o.has(TTAK) or o.has(KING)

    def ttak_skill(self, o):
        s = getattr(o, "ttak_skill", 0.0) if not o.bot else getattr(o.bot, "ttak_skill", 3.0)
        if not o.bot and o.has(KING):
            s += B["ttak.king_skill"]
        return s

    def _cmd_ttak_play(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.active or o.downed or dist(o.x, o.y, p.x, p.y) > B["ttak.r"]:
            return p.say("딱지 칠 사람이 곁에 있어야 한다.")
        if not self._ttak_have(p):
            return p.say("딱지가 없다. 한지 두 장을 접어 만들자.")
        if not self._ttak_have(o):
            return p.say(f"{o.name}은(는) 딱지를 다 잃었다.")
        last = getattr(p, "_ttak_last", {})
        if self.t - last.get(o.id, -1e9) < B["ttak.rest"]:
            return p.say("방금 쳤다. 숨 좀 돌리고 다시 치자.")
        last[o.id] = self.t
        p._ttak_last = last
        chance = 0.5 + (self.ttak_skill(p) - self.ttak_skill(o)) * B["ttak.skill"]
        chance = min(1 - B["ttak.min"], max(B["ttak.min"], chance))
        win = self.rng.random() < chance
        p.ttak_plays = getattr(p, "ttak_plays", 0) + 1
        p.ttak_skill = min(B["ttak.skill_max"], getattr(p, "ttak_skill", 0.0) + 1.0)
        if o.bot:
            o.bot.ttak_skill = min(B["ttak.skill_max"], getattr(o.bot, "ttak_skill", 3.0) + 0.5)
        else:
            o.ttak_plays = getattr(o, "ttak_plays", 0) + 1
            o.ttak_skill = min(B["ttak.skill_max"], getattr(o, "ttak_skill", 0.0) + 1.0)
        p.known.add(o.id)
        o.known.add(p.id)
        winner, loser = (p, o) if win else (o, p)
        won = self._ttak_take(loser)
        if not winner.bot:
            winner.add(won)
            winner.ttak_wins = getattr(winner, "ttak_wins", 0) + 1
            winner.joy = max(getattr(winner, "joy", 0.0), B["ttak.joy"] * (2 if won == KING else 1))
            if won == KING:
                winner.ttak_kings = getattr(winner, "ttak_kings", 0) + 1
            self._ttak_best(winner)
        else:
            winner.bot.ttak = getattr(winner.bot, "ttak", 0) + 1
        if o.bot:
            o.bot.chat_maybe("ttak", 30)
        elif o is not winner:
            o.say(f"{p.name}이(가) 내리친 딱지에 내 딱지가 홀랑 넘어갔다!", "info")
        else:
            o.say(f"{p.name}의 딱지를 넘겼다! 한 장 땄다.", "good")
        if win:
            return p.say(("짝! 왕딱지가 홀랑 넘어갔다! 동네 아이들이 다 모일 판이다." if won == KING else f"짝! {o.name}의 딱지가 홀랑 넘어갔다. 한 장 땄다.") + f" (딱지 {p.inv.get(TTAK, 0)})", "good")
        return p.say(f"짝! ...안 넘어간다. 되레 {o.name}이(가) 내 딱지를 넘겼다. (딱지 {p.inv.get(TTAK, 0)})", "info")

    def _ttak_take(self, loser):
        """진 쪽에서 딱지 한 장을 떼어 낸다. 돌려주는 것은 딴 딱지 이름."""
        if loser.bot:
            loser.bot.ttak = max(0, getattr(loser.bot, "ttak", 1) - 1)
            if getattr(loser.bot, "ttak_king", False) and loser.bot.ttak <= 1:
                loser.bot.ttak_king = False
                return KING
            return TTAK
        if loser.has(TTAK):
            loser.take(TTAK)
            return TTAK
        loser.take(KING)
        return KING
