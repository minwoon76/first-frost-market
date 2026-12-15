"""비둘기 (사백예순아홉째 장 "비둘기").

- **비둘기장**(Struct, place "dovecote": 장작 3 + 마른풀 4 + 끈 1): 집 곁 장대 위 작은 나무 집.
- 모이 주기(dove_feed{id}, 조·쌀·보리·메밀 하나, B["dove.gap"]초에 한 번): 모이가 B["dove.feeds"]번 쌓이면
  들비둘기 두 마리가 둥지를 튼다 (inv "비둘기" 2). 공원 벤치에서 과자 부스러기 던져 주던 그 비둘기.
- 날리기(dove_send{id 비둘기장, to 사람}): 아는 사람(known)에게 쪽지를 매달아 날린다. 비둘기는 B["dove.speed"]m/초로
  받는 사람 쪽으로 날아가 닿으면 둘 다 기쁘고(joy B["dove.joy"]초) 받은 사람이 주민이면 고마워한다(helped).
  주민은 돌아가는 비둘기 발에 답례(열매·도토리·꿀 가운데 하나)를 매달아 보낸다 → 돌아오면 날린 사람 가방에 (꽉 차면 비둘기장에).
  비둘기는 날아가 있는 동안 비둘기장에서 빠진다 (돌아오면 다시 든다). 비둘기 한 마리는 B["dove.rest"]초 쉬어야 다시 난다.
- 날아다니는 비둘기는 세계에 저장된다 (w.doves {id: {x, y, from, to, by, back, gift, t}}).
- 기록: dove_built, dove_feeds, dove_sent, dove_got, dove_gifts.
"""
import math

from ..config import B
from ..terrain import dist

COTE = "비둘기장"
DOVE = "비둘기"
SEEDS = ("조", "쌀", "보리", "메밀")
GIFTS = ("열매", "도토리", "꿀")


class BidulgiSystem:
    COMMANDS = {"dove_feed": ("_cmd_dove_feed", True), "dove_send": ("_cmd_dove_send", True)}

    def _doves(self):
        if getattr(self, "doves", None) is None:
            self.doves = {}
        return self.doves

    def dove_built(self, p, name):
        if name != COTE:
            return
        p.dove_built = getattr(p, "dove_built", 0) + 1
        if p.dove_built <= 1 and not p.bot:
            p.say("장대 위에 작은 비둘기장을 올렸다. 모이를 뿌려 두면 들비둘기가 날아와 깃들지도 모른다.", "good")

    def _cote_near(self, p, sid=None):
        s = self.structs.get(sid) if sid is not None else None
        if s is None:
            cands = [s for s in self.structs.values() if s.kind == COTE and s.owner == p.id]
            s = min(cands, key=lambda s: dist(s.x, s.y, p.x, p.y)) if cands else None
        if not s or s.kind != COTE or dist(s.x, s.y, p.x, p.y) > B["dove.reach"]:
            return None
        return s

    def _cmd_dove_feed(self, p, msg):
        s = self._cote_near(p, msg.get("id"))
        if not s:
            return p.say("비둘기장 곁에서 모이를 뿌리자.")
        seed = next((k for k in SEEDS if p.inv.get(k, 0) > 0), None)
        if not seed:
            return p.say("뿌릴 모이(조·쌀·보리·메밀)가 없다.")
        if self.t - getattr(s, "_dove_fed", -1e9) < B["dove.gap"]:
            return p.say("방금 모이를 뿌렸다. 비둘기가 쪼아 먹을 때까지 기다리자.")
        p.take(seed)
        s._dove_fed = self.t
        p.dove_feeds = getattr(p, "dove_feeds", 0) + 1
        if s.inv.get(DOVE, 0) + getattr(s, "_dove_out", 0) > 0:
            p.say(f"비둘기장 앞에 {seed}을(를) 뿌렸다. 구구구, 비둘기들이 부지런히 쪼아 먹는다.", "good")
            return True
        s.inv["모이"] = s.inv.get("모이", 0) + 1
        self.structs_changed = True
        if s.inv["모이"] >= B["dove.feeds"]:
            s.inv.pop("모이", None)
            s.inv[DOVE] = 2
            p.say("푸드덕! 들비둘기 두 마리가 비둘기장에 내려앉아 둥지를 틀었다. 구구구구.", "good")
        else:
            p.say(f"비둘기장 앞에 {seed}을(를) 뿌렸다. 멀리 나뭇가지에서 비둘기가 지켜본다 ({s.inv['모이']}/{int(B['dove.feeds'])}).", "info")
        return True

    def dove_targets(self, p):
        """날려 보낼 수 있는 아는 사람 (가까운 순)."""
        out = [o for o in self.people.values() if o is not p and o.alive and o.present and o.id in p.known]
        return sorted(out, key=lambda o: dist(o.x, o.y, p.x, p.y))

    def _cmd_dove_send(self, p, msg):
        s = self._cote_near(p, msg.get("id"))
        if not s:
            return p.say("비둘기장 곁에서 비둘기를 날리자.")
        if s.inv.get(DOVE, 0) <= 0:
            return p.say("비둘기장에 쉬고 있는 비둘기가 없다.")
        if self.t - getattr(s, "_dove_sent", -1e9) < B["dove.rest"]:
            return p.say("비둘기가 아직 숨을 고르고 있다. 조금 쉬게 두자.")
        o = self.people.get(msg.get("to"))
        if not o or o is p or not o.alive or not o.present or o.id not in p.known:
            return p.say("비둘기는 아는 사람에게만 날아간다.")
        s.inv[DOVE] -= 1
        self.structs_changed = True
        s._dove_out = getattr(s, "_dove_out", 0) + 1
        s._dove_sent = self.t
        did = self.nid()
        self._doves()[str(did)] = {"x": s.x, "y": s.y - 2.0, "from": s.id, "to": o.id, "by": p.id, "back": False, "gift": None, "t": self.t}
        p.dove_sent = getattr(p, "dove_sent", 0) + 1
        p.say(f"쪽지를 비둘기 발에 묶어 {o.name}에게 날려 보냈다. 푸드덕, 하늘로 솟는다.", "good")
        return True

    def dove_view(self):
        return [[int(k), round(v["x"], 1), round(v["y"], 1), 1 if v["back"] else 0] for k, v in self._doves().items()]

    def _dove_arrive(self, k, v, o):
        by = self.people.get(v["by"])
        o.joy = max(getattr(o, "joy", 0.0), B["dove.joy"])
        if by:
            by.joy = max(getattr(by, "joy", 0.0), B["dove.joy"])
            o.known.add(by.id)
        name = by.name if by else "누군가"
        if o.bot:
            if by:
                o.bot.helped[by.id] = o.bot.helped.get(by.id, 0) + 1
            o.bot.chat_maybe("dove", 20)
            v["gift"] = GIFTS[int(self.rng.random() * len(GIFTS)) % len(GIFTS)]
        else:
            o.dove_got = getattr(o, "dove_got", 0) + 1
            self.lonely_ease(o, B["lonely.letter"])   # 외로움 (oeroum.py)
            o.say(f"구구구, 비둘기 한 마리가 어깨에 내려앉았다. 발목의 쪽지: \"{name}이(가) 안부 전해요. 잘 지내죠?\"", "good")
        v["back"] = True

    def _step_bidulgi(self, dt):
        doves = self._doves()
        if not doves:
            return
        self._dove_acc = getattr(self, "_dove_acc", 0.0) + dt
        if self._dove_acc < 0.25:
            return
        step, self._dove_acc = self._dove_acc, 0.0
        for k, v in list(doves.items()):
            home = self.structs.get(v["from"])
            if v["back"]:
                if not home:
                    doves.pop(k, None)
                    continue
                tx, ty = home.x, home.y - 2.0
            else:
                o = self.people.get(v["to"])
                if not o or not o.alive or not o.present:
                    v["back"] = True
                    continue
                tx, ty = o.x, o.y
            d = dist(v["x"], v["y"], tx, ty)
            mv = B["dove.speed"] * step
            if d <= max(mv, 1.0):
                v["x"], v["y"] = tx, ty
                if v["back"]:
                    doves.pop(k, None)
                    home._dove_out = max(0, getattr(home, "_dove_out", 1) - 1)
                    home.inv[DOVE] = home.inv.get(DOVE, 0) + 1
                    self.structs_changed = True
                    by = self.people.get(v["by"])
                    if v["gift"] and by and by.alive:
                        to = self.people.get(v["to"])
                        got = by.add(v["gift"], 1)
                        if not got:
                            home.inv[v["gift"]] = home.inv.get(v["gift"], 0) + 1
                        if not by.bot:
                            by.dove_gifts = getattr(by, "dove_gifts", 0) + 1
                            by.say(f"비둘기가 돌아왔다. 발목에 {to.name if to else '누군가'}의 답례 {v['gift']}이(가) 매달려 있다." + ("" if got else " (가방이 꽉 차 비둘기장에 두었다)"), "good")
                else:
                    self._dove_arrive(k, v, self.people[v["to"]])
                continue
            a = math.atan2(ty - v["y"], tx - v["x"])
            v["x"] += math.cos(a) * mv
            v["y"] += math.sin(a) * mv
