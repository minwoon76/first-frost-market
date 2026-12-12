"""분실물 (오백쉰두째 장 "분실물").

- 낮에 30초마다 B["lst.chance"] 확률로, 사람 곁(B["lst.near"]m 안)을 지나던 주민 하나가 조가비 주머니를 떨어뜨린다
  (w.lst: 자리·주인·조가비 B["lst.coins"]개, 저장 안 함, 한 번에 하나, B["lst.secs"]초 뒤엔 누가 주워 간다).
  주머니엔 주인 이름이 수놓여 있다.
- B["lst.see"]m 안에 오면 풀숲에 뭔가 반짝인다 (view lst). 곁(2.5m)에서 줍는다 (lst_take): 가방에 "주머니".
- 주운 주머니는:
  · 돌려주기 (lst_return{id}): 주인 곁(B["lst.r"]m)에서. 주인이 크게 고마워한다: 정 +B["lst.bond"], 답례 조가비 B["lst.thanks"].
  · 슬쩍하기 (lst_keep): 조가비를 챙긴다. 곁(B["lst.witness"]m)에 본 주민이 있으면 주인에게 일러 주인·본 이 모두 앙금 +1.
  · 그냥 들고 있으면 B["lst.wait"]초 뒤 주인이 "내 주머니 못 봤어?" 하고 찾으러 다닌다 (한 번).
- 기록: lst_found, lst_returned, lst_kept, lst_caught.
"""
import math

from ..config import B
from ..terrain import CLIFF, WATER, dist

POUCH = "주머니"


class BunsilSystem:
    COMMANDS = {"lst_take": ("_cmd_lst_take", True), "lst_return": ("_cmd_lst_return", True), "lst_keep": ("_cmd_lst_keep", True)}

    def _step_bunsil(self, dt):
        self._lst_t = getattr(self, "_lst_t", 0.0) + dt
        if self._lst_t < 30.0:
            return
        self._lst_t = 0.0
        g = getattr(self, "lst", None)
        if g and self.t > g["until"]:
            self.lst = None
            g = None
        for p in self.people.values():   # 들고만 있으면 주인이 찾는다
            h = getattr(p, "lst_has", None)
            if p.bot or not h or h.get("asked") or self.t < h["at"] + B["lst.wait"]:
                continue
            h["asked"] = 1
            o = self.people.get(h["owner"])
            if o and o.alive:
                p.say(f"{o.name}이(가) 두리번거린다: \"내 주머니 못 봤어? 이름 수놓은 거…\"", "info")
        if g or self.is_night or self.rng.random() >= B["lst.chance"]:
            return
        humans = [q for q in self.people.values() if not q.bot and q.alive and q.active]
        bots = [o for o in self.people.values() if o.bot and o.alive and o.active and not o.downed
                and any(dist(o.x, o.y, q.x, q.y) <= B["lst.near"] for q in humans)]
        if not bots:
            return
        o = self.rng.choice(bots)
        for _ in range(6):
            a = self.rng.random() * math.tau
            x, y = o.x + math.cos(a) * 4, o.y + math.sin(a) * 4
            if self.cell(x, y) not in (WATER, CLIFF):
                break
        else:
            return
        self.lst = {"x": round(x, 1), "y": round(y, 1), "owner": o.id, "oname": o.name, "coins": int(B["lst.coins"]),
                    "until": self.t + B["lst.secs"]}

    def _cmd_lst_take(self, p, msg):
        g = getattr(self, "lst", None)
        if not g or dist(g["x"], g["y"], p.x, p.y) > 2.5:
            return p.say("주울 것이 곁에 없다.") or True
        if getattr(p, "lst_has", None):
            return p.say("주운 주머니를 벌써 하나 들고 있다. 그것부터 임자를 찾아 주자.") or True
        self.lst = None
        p.add(POUCH, 1)
        p.lst_has = {"owner": g["owner"], "oname": g["oname"], "coins": g["coins"], "at": self.t}
        p.lst_found = getattr(p, "lst_found", 0) + 1
        p.say(f"풀숲에서 작은 주머니를 주웠다. 짤랑짤랑 조가비 소리. 귀퉁이에 '{g['oname']}' 이름이 수놓여 있다.", "info")
        return True

    def _lst_drop_pouch(self, p):
        if p.inv.get(POUCH):
            p.inv[POUCH] -= 1
            if p.inv[POUCH] <= 0:
                del p.inv[POUCH]
        p.lst_has = None

    def _cmd_lst_return(self, p, msg):
        h = getattr(p, "lst_has", None)
        if not h:
            return p.say("돌려줄 주머니가 없다.") or True
        o = self.people.get(msg.get("id"))
        if not o or o.id != h["owner"] or not o.alive or dist(o.x, o.y, p.x, p.y) > B["lst.r"]:
            return p.say(f"{h['oname']}을(를) 찾아가 돌려주자.") or True
        self._lst_drop_pouch(p)
        p.lst_returned = getattr(p, "lst_returned", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["lst.bond"])
        got = p.add("조가비", int(B["lst.thanks"])) if B["lst.thanks"] > 0 else 0
        p.joy = max(getattr(p, "joy", 0.0), 90.0)
        p.say(f"\"이거 {o.name} 거지?\" — {o.name}: \"내 주머니! 어디서 찾았어? 아이고 고마워라!\" 손을 꼭 잡는다."
              + (f" 조가비 {got}개를 답례로 쥐여 준다." if got else ""), "good")
        return True

    def _cmd_lst_keep(self, p, msg):
        h = getattr(p, "lst_has", None)
        if not h:
            return p.say("슬쩍할 주머니가 없다.") or True
        self._lst_drop_pouch(p)
        p.add("조가비", h["coins"])
        p.lst_kept = getattr(p, "lst_kept", 0) + 1
        seen = [o for o in self.people.values() if o.bot and o.alive and o.active and o.id != h["owner"]
                and dist(o.x, o.y, p.x, p.y) <= B["lst.witness"]]
        if seen:
            p.lst_caught = getattr(p, "lst_caught", 0) + 1
            owner = self.people.get(h["owner"])
            for o in seen + ([owner] if owner and owner.bot else []):
                o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
            p.say(f"주머니를 풀어 조가비 {h['coins']}개를 챙겼다… {seen[0].name}이(가) 그걸 보고 고개를 젓는다. \"그거 {h['oname']} 거잖아.\" (앙금이 남았다)", "warn")
        else:
            p.say(f"아무도 안 볼 때 주머니를 풀어 조가비 {h['coins']}개를 챙겼다. 마음 한구석이 찜찜하다.", "info")
        return True

    def lst_view(self, p):
        if p.bot:
            return None
        g = getattr(self, "lst", None)
        h = getattr(p, "lst_has", None)
        out = {}
        if g and dist(g["x"], g["y"], p.x, p.y) <= B["lst.see"]:
            out["at"] = [g["x"], g["y"]]
        if h:
            out["has"] = [h["owner"], h["oname"], h["coins"]]
        return out or None
