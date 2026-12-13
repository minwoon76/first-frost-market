"""질투 (오백예순여섯째 장 "질투").

- 가장 가까운 이웃(짝이 주민이면 짝, 아니면 나를 가장 고마워하는(helped) 아는 주민, B["jtu.close"] 넘게)이 있다.
- 그 사람이 곁(B["jtu.see"]m)에 있는데, 오늘 다른 주민과 B["jtu.gap"]만큼 더 정을 쌓으면(그 주민의 helped 가 그만큼 더 늘면)
  샘이 난다 → p.jtu = [그 사람 id, 날] (저장). "흥" 하고 돌아앉는다.
- 달래기 (jtu_soothe{id, how}, 곁 B["jtu.r"]m, 하루 한 번):
  - how 0 선물: 가방의 먹을거리 하나. 그 사람이 아주 좋아하는 것이면 꼭, 아니면 B["jtu.gift"] 확률.
  - how 1 말: "너밖에 없어" — B["jtu.talk"] 확률 (짝이면 B["jtu.mate"] 더).
  - 풀리면 정 +B["jtu.bond"], 기쁨. 못 풀면 오늘은 그만.
- 하루 넘게 못 풀면 날마다 앙금 +1, B["jtu.days"]일 지나면 저절로 풀리되 정 -B["jtu.cost"].
- 기록: jtu_n(샘낸 번), jtu_soothed, jtu_snap{봇: 그날 아침 helped}, jtu_snap_day, jtu_try_day.
"""
from ..config import B, ITEMS
from ..terrain import dist


class JiltuSystem:
    COMMANDS = {"jtu_soothe": ("_cmd_jtu_soothe", True)}

    def jtu_close(self, p):
        sp = self.spouse_of(p) if hasattr(self, "spouse_of") else None
        if sp is not None and sp.bot and sp.alive:
            return sp
        best, bh = None, B["jtu.close"]
        for o in self.people.values():
            if o.bot and o.alive and o.id in p.known:
                h = o.bot.helped.get(p.id, 0)
                if h > bh:
                    best, bh = o, h
        return best

    def _jtu_food(self, p, o):
        like, hate, best = self.cwi_taste(o.id)
        if p.inv.get(best, 0) >= 1 and best in self.ITEMS_FOOD():
            return best
        for it, n in p.inv.items():
            if n >= 1 and it in self.ITEMS_FOOD():
                return it
        return None

    def ITEMS_FOOD(self):
        return {k for k, v in ITEMS.items() if isinstance(v, dict) and v.get("food")}

    def _step_jiltu(self, dt):
        self._jtu_acc = getattr(self, "_jtu_acc", 0.0) + dt
        if self._jtu_acc < 15.0:
            return
        self._jtu_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            if getattr(p, "jtu_snap_day", None) != self.day_no:
                j = getattr(p, "jtu", None)
                if j and j[1] < self.day_no:   # 하루 넘게 못 달랬다
                    o = self.people.get(j[0])
                    if o and o.bot:
                        if self.day_no - j[1] >= B["jtu.days"]:
                            o.bot.helped[p.id] = max(0, o.bot.helped.get(p.id, 0) - B["jtu.cost"])
                            p.jtu = None
                            p.say(f"{o.name}의 토라짐이 시간이 지나 겨우 풀렸다. 그래도 사이가 전 같지 않다.", "warn")
                        else:
                            o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
                            p.say(f"{o.name}이(가) 아직도 토라져 있다. 오늘은 꼭 달래 주자.", "warn")
                    else:
                        p.jtu = None
                p.jtu_snap_day = self.day_no
                p.jtu_snap = {str(o.id): o.bot.helped.get(p.id, 0) for o in self.people.values() if o.bot and o.id in p.known}
                continue
            if getattr(p, "jtu", None):
                continue
            c = self.jtu_close(p)
            if not c or not c.active or dist(c.x, c.y, p.x, p.y) > B["jtu.see"]:
                continue
            snap = getattr(p, "jtu_snap", None) or {}
            cg = c.bot.helped.get(p.id, 0) - snap.get(str(c.id), c.bot.helped.get(p.id, 0))
            for o in self.people.values():
                if not o.bot or o is c or o.id not in p.known:
                    continue
                g = o.bot.helped.get(p.id, 0) - snap.get(str(o.id), o.bot.helped.get(p.id, 0))
                if g - cg >= B["jtu.gap"]:
                    p.jtu = [c.id, self.day_no]
                    p.jtu_n = getattr(p, "jtu_n", 0) + 1
                    p.say(f"{c.name}이(가) 멀찍이서 뾰로통하게 본다. \"흥, {o.name}이랑만 놀고…\" 샘이 났다. 달래 주자.", "warn")
                    break

    def _cmd_jtu_soothe(self, p, msg):
        j = getattr(p, "jtu", None)
        o = self.people.get(msg.get("id"))
        if not j or not o or o.id != j[0]:
            return p.say("샘난 사람이 없다.", "info") or True
        if dist(o.x, o.y, p.x, p.y) > B["jtu.r"]:
            return p.say(f"{o.name} 곁으로 가서 달래자.", "info") or True
        if getattr(p, "jtu_try_day", None) == self.day_no:
            return p.say(f"{o.name}은(는) 오늘은 말도 안 섞으려 한다. 내일 다시 달래 보자.", "info") or True
        how = 1 if msg.get("how") == 1 else 0
        p.jtu_try_day = self.day_no
        if how == 0:
            item = self._jtu_food(p, o)
            if not item:
                p.jtu_try_day = None
                return p.say("건넬 먹을거리가 없다.", "info") or True
            p.take(item, 1)
            o.add(item, 1)
            best = self.cwi_taste(o.id)[2]
            ok = item == best or self.rng.random() < B["jtu.gift"]
            line = f"{item}을(를) 슬쩍 내밀었다."
        else:
            sp = self.spouse_of(p) if hasattr(self, "spouse_of") else None
            ok = self.rng.random() < B["jtu.talk"] + (B["jtu.mate"] if sp is o else 0)
            line = "\"너밖에 없는 거 알잖아.\""
        if not ok:
            return p.say(f"{line} {o.name}: \"흥, 됐거든.\" 오늘은 안 통한다.", "info") or True
        p.jtu = None
        p.jtu_soothed = getattr(p, "jtu_soothed", 0) + 1
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + B["jtu.bond"]
        p.joy = max(getattr(p, "joy", 0.0), B["jtu.joy"])
        p.say(f"{line} {o.name}의 입꼬리가 슬쩍 올라간다. \"…다음엔 나랑도 놀아.\" 토라짐이 풀렸다.", "good")
        return True

    def jtu_view(self, p):
        j = getattr(p, "jtu", None)
        if p.bot or not j:
            return None
        o = self.people.get(j[0])
        if not o:
            return None
        return [o.id, o.name, 1 if dist(o.x, o.y, p.x, p.y) <= B["jtu.r"] else 0, 1 if getattr(p, "jtu_try_day", None) != self.day_no else 0,
                self._jtu_food(p, o) or "", self.day_no - j[1]]
