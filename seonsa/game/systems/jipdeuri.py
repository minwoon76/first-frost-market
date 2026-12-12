"""집들이 (사백서른일곱째 장 "집들이").

- 내 집(place "shelter") 안에서 집들이 열기(hwm_open{id}): 먹을 것 B["hwm.food"]개를 상에 차린다 (가방에서 빠짐).
  집 한 채에 한 번 (집 inv "집들이" = 연 날). 곁 B["hwm.range"]m 주민은 소리를 듣고 모여든다(listen_to).
- 잔치는 B["hwm.secs"]초. 그동안 집 곁 B["hwm.r"]m에 들른 손님은 한 번씩:
  · 서로 이름을 알게 되고(known) 기쁘다(joy B["hwm.joy"]초).
  · 주민 손님은 "술술 풀리라고" 끈 한 타래나 소금·마른풀 같은 선물을 들고 온다 (주인 가방, 넘치면 집 앞에 둔다).
- 끝나면 집이 훈훈해진다: 그 집 안에서는 B["hwm.days"]일 동안 추위 × B["hwm.warm"] (weather_cold).
- 기록: hwm_held, hwm_guests(누적), hwm_gifts, hwm_visits(남의 집들이에 간 수).
"""
from ..config import B, ITEMS
from ..entities import Grave
from ..terrain import dist
from .village import struct_role

GIFTS = ("끈", "끈", "소금", "마른풀", "나뭇가지", "열매")


class JipdeuriSystem:
    COMMANDS = {"hwm_open": ("_cmd_hwm_open", True)}

    def _hwm(self):
        h = getattr(self, "hwms", None)
        if h is None:
            h = self.hwms = {}
        return h

    def hwm_foods(self, p):
        return [k for k, n in p.inv.items() if n > 0 and (ITEMS.get(k) or {}).get("food")]

    def _cmd_hwm_open(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or struct_role(s.kind) != "shelter" or s.owner != p.id or self.in_shelter(p.x, p.y) is not s:
            return p.say("내 집 안에서 집들이를 연다.")
        if s.inv.get("집들이"):
            return p.say("이 집은 벌써 집들이를 했다.")
        if s.id in self._hwm():
            return p.say("벌써 잔치 중이다!")
        need = int(B["hwm.food"])
        have = sum(p.inv[k] for k in self.hwm_foods(p))
        if have < need:
            return p.say(f"손님상에 낼 먹을 것이 {need}개는 있어야 한다 (지금 {have}).")
        left = need
        for k in sorted(self.hwm_foods(p), key=lambda k: (ITEMS.get(k) or {}).get("value", 1)):
            while left and p.inv.get(k):
                p.take(k)
                left -= 1
        self._hwm()[s.id] = {"by": p.id, "until": self.t + B["hwm.secs"], "guests": []}
        s.inv["집들이"] = float(self.day_no)
        self.structs_changed = True
        p.hwm_held = getattr(p, "hwm_held", 0) + 1
        p.gather_until, p.gather_at = self.t + B["hwm.secs"], (s.x, s.y)   # 주민이 집 앞으로 모인다 (bots.listen_maybe)
        for o in self.people.values():
            if o is p or not o.active or o.downed or dist(o.x, o.y, s.x, s.y) > B["hwm.range"]:
                continue
            if o.bot:
                if o.bot.role != "thief" and not o.action:
                    o.bot.listen_to = p.id
            else:
                o.out.append({"k": "chat", "who": p.id, "name": self.label_for(o, p), "m": "우리 집 집들이해요! 놀러 오세요~"})
        self.broadcast(f"{p.name}의 {s.kind}에서 집들이 잔치가 열렸다! 상 위에 먹을 것이 차려졌다.", "sound", s.x, s.y, 40)
        return True

    def hwm_warm(self, p):
        s = self.in_shelter(p.x, p.y)
        if s is None:
            return 1.0
        d = s.inv.get("집들이")
        return B["hwm.warm"] if d and self.day_no - d < B["hwm.days"] and s.id not in self._hwm() else 1.0

    def hwm_view(self, viewer):
        return [[sid, round(h["until"] - self.t), len(h["guests"])] for sid, h in self._hwm().items()
                if (s := self.structs.get(sid)) and dist(s.x, s.y, viewer.x, viewer.y) < 60]

    def _step_jipdeuri(self, dt):
        hs = getattr(self, "hwms", None)
        if not hs:
            return
        for sid, h in list(hs.items()):
            s = self.structs.get(sid)
            host = self.people.get(h["by"])
            if not s or not host or not host.alive:
                del hs[sid]
                continue
            for o in self.people.values():
                if o is host or o.id in h["guests"] or not o.active or o.downed or dist(o.x, o.y, s.x, s.y) > B["hwm.r"]:
                    continue
                h["guests"].append(o.id)
                o.known.add(host.id)
                host.known.add(o.id)
                o.joy = max(getattr(o, "joy", 0.0), B["hwm.joy"])
                if o.bot:
                    g = GIFTS[self.rng.randrange(len(GIFTS))]
                    if not host.add(g):
                        b = Grave.bundle(self.nid(), s.x, s.y, {g: 1})
                        self.graves[b.id] = b
                        self.graves_changed = True
                    host.hwm_gifts = getattr(host, "hwm_gifts", 0) + 1
                    if not host.bot:
                        joke = "술술 풀리라고 끈 한 타래" if g == "끈" else g
                        host.out.append({"k": "chat", "who": o.id, "name": self.label_for(host, o), "m": f"집들이 축하해요! {joke} 가져왔어요."})
                else:
                    o.hwm_visits = getattr(o, "hwm_visits", 0) + 1
                    o.say(f"{host.name}의 집들이에 왔다. 상 위 음식을 나눠 먹으며 이야기꽃이 핀다.", "good")
            if self.t >= h["until"]:
                del hs[sid]
                n = len(h["guests"])
                host.hwm_guests = getattr(host, "hwm_guests", 0) + n
                host.joy = max(getattr(host, "joy", 0.0), B["hwm.joy"])
                if not host.bot:
                    host.say(f"집들이가 끝났다. 손님 {n}명이 다녀갔다. 사람 온기가 밴 집이 훈훈하다 ({int(B['hwm.days'])}일 동안 덜 춥다)." if n else
                             "아무도 오지 않았다… 그래도 상을 차리니 내 집 같다.", "good" if n else "info")
