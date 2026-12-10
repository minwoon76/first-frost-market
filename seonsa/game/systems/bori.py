"""보리밟기 (백아흔일곱째 장 "보리밟기").

- 들보리: 가을·봄 풀숲에서 B["bori.find"] 확률로 보리 3줌 (bori_find, gathering). 낟알이 그대로 씨.
- 보리는 가을·겨울에만 뿌린다 (farming _cmd_sow). 다른 곡식과 달리 **겨울에도 자란다** (B["bori.winter_k"]배, bori_winter_grow).
  첫서리·된서리에 얼지 않는다 (seori.py·farming.first_frost 가 건너뛴다). 여무는 데 조의 B["bori.time_mult"]배.
- 들뜸: 겨울 아침마다 B["bori.heave"] 확률로 얼었다 녹으며 흙이 부풀어 보리 뿌리가 뜬다 (밭 inv "들뜸", 최대 3).
  들뜸 1단계마다 자람이 B["bori.heave_cut"]씩 더디고 (bori_grow), 3단계에서 또 들뜨면 포기 하나가 말라 죽는다.
- bori_tread{id}: 들뜬 보리밭을 꾹꾹 밟아 준다 (B["bori.time"]초, FINISH "bori"). 들뜸이 사라진다. 남의 밭도 밟아 줄 수 있다.
  B["bori.with_r"]m 안에서 함께 밟는 이웃이 있으면 기분 B["bori.joy"].
- 거둘 때: 보리 × B["bori.yield"] (땅심 따라), 땅심 B["bori.soil"] 덜어 낸다. 보리밥 (보리 3, 토기, 불).
- 기록: bori_found, bori_harvests, bori_treads, bori_lost(들떠 죽은 포기), bori_eaten.
"""
from ..config import B
from ..core import CYCLE
from ..terrain import dist

GRAIN = "보리"


class BoriSystem:
    COMMANDS = {
        "bori_tread": ("_cmd_bori_tread", True),
    }

    def bori_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season not in ("가을", "봄") or self.rng.random() >= B["bori.find"]:
            return False
        if p.add(GRAIN, 3) <= 0:
            return False
        p.bori_found = getattr(p, "bori_found", 0) + 1
        p.out.append({"k": "got", "m": "+보리 3", "item": GRAIN})
        if p.bori_found <= 2:
            p.say("까끄라기가 긴 이삭... 들보리다! 훑어 담았다. 가을에 뿌리면 눈 속에서도 파랗게 겨울을 난다.", "good")
        return True

    def bori_grow(self, s):
        lv = s.inv.get("들뜸", 0)
        return max(0.1, 1.0 - B["bori.heave_cut"] * lv) if lv else 1.0

    def bori_winter_grow(self, s):
        """farming: 겨울인데 보리면 자란다 (배수), 아니면 None."""
        return B["bori.winter_k"] if s.inv.get(GRAIN) else None

    def _cmd_bori_tread(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "밭" or dist(p.x, p.y, s.x, s.y) > B["bori.reach"]:
            return p.say("보리밭 곁에 서야 한다.")
        if not s.inv.get(GRAIN):
            return p.say("보리를 심은 밭이 아니다.")
        if not s.inv.get("들뜸"):
            return p.say("보리 뿌리가 땅에 잘 붙어 있다. 밟을 때가 아니다.")
        self._set_action(p, "bori", B["bori.time"], {"sid": s.id})

    def _finish_bori(self, p, a):
        s = self.structs.get(a.get("sid"))
        if not s or not s.inv.get(GRAIN) or not s.inv.get("들뜸"):
            return p.say("벌써 다 밟았다.")
        s.inv.pop("들뜸", None)
        self.structs_changed = True
        p.bori_treads = getattr(p, "bori_treads", 0) + 1
        msg = "보리 고랑을 따라 뒷짐 지고 꾹꾹 밟았다. 들뜬 흙이 가라앉고 뿌리가 땅을 문다."
        mates = [q for q in self.people.values() if q is not p and q.alive and q.action and q.action.get("kind") == "bori"
                 and dist(q.x, q.y, p.x, p.y) <= B["bori.with_r"]]
        if mates:
            p.joy = max(getattr(p, "joy", 0.0), B["bori.joy"])
            msg += " 나란히 밟으며 수다를 떠니 언 발도 따뜻하다."
        if s.owner != p.id:
            o = self.people.get(s.owner)
            if o and o.active:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 내 보리밭을 밟아 주었다."})
        p.say(msg, "good")

    def bori_eat(self, p):
        p.bori_eaten = getattr(p, "bori_eaten", 0) + 1

    def _step_bori(self, dt):
        if self.season != "겨울" or self.tod >= CYCLE * B["bori.morning"]:
            return
        done = self.__dict__.setdefault("_bori_day", {})
        from .farming import planted
        for s in list(self.fields()):
            if not s.inv.get(GRAIN) or done.get(s.id) == self.day_no or s.inv.get("온실"):
                continue
            done[s.id] = self.day_no
            if self.rng.random() >= B["bori.heave"]:
                continue
            lv = int(s.inv.get("들뜸", 0))
            o = self.people.get(s.owner)
            if lv < 3:
                s.inv["들뜸"] = lv + 1
                if o and o.active and not o.bot and lv + 1 >= 2:
                    o.out.append({"k": "warn", "m": "밤새 언 땅이 부풀어 보리 뿌리가 떴다. 보리밭을 꾹꾹 밟아 주자."})
            else:
                crop, n = planted(s)
                if n <= 1:
                    self._clear_field(s)
                else:
                    s.inv[GRAIN] = n - 1
                if o:
                    o.bori_lost = getattr(o, "bori_lost", 0) + 1
                    if o.active and not o.bot:
                        o.out.append({"k": "warn", "m": "들뜬 보리 한 포기가 뿌리째 말라 죽었다. 어서 밟아 주자."})
            self.structs_changed = True
