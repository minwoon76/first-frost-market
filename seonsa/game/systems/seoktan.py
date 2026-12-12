"""석탄 (삼백스물여덟째 장 "석탄").

- 들의 바윗돌 가운데 해시 B["coal.share"]는 검은 바위다 (is_coal, 클라 isCoalRock: 까맣고 반짝이는 결).
  돌을 캐면(gathering) B["coal.chance"] 확률로 **석탄**이 함께 나온다 (coal_find). 처음 보면 "탄광 마을 박물관에서 본 그 돌".
- 석탄은 불에 넣으면 한 덩이로 장작 넷만큼 오래 탄다 (items fuel). 장작더미에 쌓아 두면 장작·나뭇가지가 다 떨어진 뒤
  한 덩이씩 무너져 들어간다 (fire.py 장작더미). 겨울 긴 밤에 불을 지키기 쉽다.
- 다만 매캐한 검은 연기: 석탄을 넣은 불 곁(B["coal.smoke_r"]m)에 있던 사람은 콜록, 기쁨이 조금 깎이고(joy 0) 누구나 알아챈다.
  집 안(지붕 아래)에서 석탄불을 쬐며 자면 연탄가스: sleep 때 체력 B["coal.gas_hurt"]를 잃고 깬다 (coal_gas).
- 가마(구리·청동)를 지필 때 장작 대신 석탄 하나가 장작 셋 몫 (charcoal.kiln_fuel).
- 기록: coal_found, coal_burns2, coal_gassed.
"""
import math

from ..config import B
from ..terrain import dist
from .solbang import js_hash

COAL = "석탄"


def is_coal(r):
    return r.kind == "stone" and js_hash(r.id, 17) < B["coal.share"]


class SeoktanSystem:
    COMMANDS = {}

    def coal_find(self, p, r, item):
        """gathering._finish_gather: 검은 바위에서 석탄."""
        if item != "돌" or not is_coal(r) or self.rng.random() >= B["coal.chance"]:
            return
        if not p.add(COAL):
            return
        p.coal_found = getattr(p, "coal_found", 0) + 1
        p.out.append({"k": "got", "m": f"+{COAL}", "item": COAL})
        if p.coal_found == 1 and not p.bot:
            p.say("돌 틈에서 까맣게 반짝이는 덩이가 떨어졌다. 석탄이다! 탄광 마을 박물관에서 본 그 돌. 장작보다 훨씬 오래 탄다.", "good")

    def coal_kiln(self, p, wood):
        n = math.ceil(wood / 3)
        return ((COAL, n), B["char.kiln_speed"]) if p.inv.get(COAL, 0) >= n else None

    def coal_lit(self, p, f, item):
        """불에 석탄이 들어갔다 (손으로든 장작더미에서든)."""
        if item != COAL:
            return
        f.coal_until = self.t + B["coal.smoke_secs"]
        if p:
            p.coal_burns2 = getattr(p, "coal_burns2", 0) + 1
        for o in self.people.values():
            if o.active and dist(o.x, o.y, f.x, f.y) <= B["coal.smoke_r"]:
                o.joy = 0.0
                if not o.bot:
                    o.out.append({"k": "", "m": "콜록콜록... 불에서 매캐한 검은 연기가 오른다. 석탄 연기다. 불은 오래 가겠지만 지붕 아래선 조심하자.", "x": f.x, "y": f.y})

    def coal_smoky(self, x, y):
        for f in self.fires.values():
            if f.lit and f.fuel > 0 and self.t < getattr(f, "coal_until", 0.0) and dist(x, y, f.x, f.y) <= B["coal.smoke_r"]:
                return f
        return None

    def coal_gas(self, p):
        """잠들 때: 지붕 아래에서 석탄불 곁이면 연탄가스. 참이면 깨운다."""
        if not (self.coal_smoky(p.x, p.y) or self.ytn_hot(p.x, p.y)) or not self.in_shelter(p.x, p.y) or self.t < getattr(p, "_coal_gas_t", -1e9) + 300:
            return False
        if self.gul_gas_safe(p):   # 굴뚝으로 연기가 빠진다 (gulttuk.py)
            return False
        if self.mask_gas_safe(p):   # 방독면 (bangdok.py)
            return False
        p._coal_gas_t = self.t
        p.hp = max(min(p.hp, 20.0), p.hp - B["coal.gas_hurt"])   # 깨우지만 죽이진 않는다
        p.coal_gassed = getattr(p, "coal_gassed", 0) + 1
        p.say("머리가 깨질 듯 아프고 속이 메스껍다... 연탄가스다! 석탄불을 지붕 아래 두고 자면 안 된다. 밖으로 나가 바람을 쐬자.", "warn")
        return True
