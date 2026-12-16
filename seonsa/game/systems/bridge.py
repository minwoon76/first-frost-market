"""강을 건너는 다리 (스물한째 장 "강을 건너는 다리").

- 강가에서 **다리**(Struct "다리", place "bridge")를 놓으면 그 자리에서 강을 가로질러 건너편까지 널빤지가 깔린다.
  다리는 강 한가운데(river_x)에 놓이고, 강을 따라 B["bridge.half"]m 폭이다.
- 다리 위에서는 물에 젖지 않고 뭍처럼 걷는다 (빠르기·체온·횃불).
- 다리로 강을 건너면(한쪽 둑에서 다른 둑으로) 기록 bridge_crossings 가 는다. 남의 다리를 건너면 주인이 고마움을 듣는다.
- 큰물(flood > B["bridge.flood_level"])이 지나가면 B["bridge.flood_break"] 확률로 떠내려간다.
"""
from ..config import B
from ..terrain import river_x, river_w

BRIDGE = "다리"


class BridgeSystem:
    def init_bridge(self):
        self._bridge_side = {}

    def bridge_check_place(self, p, name=BRIDGE):
        edge = abs(p.x - river_x(p.y)) - river_w(p.y) / 2
        if edge > B["bridge.bank"]:
            return f"다리는 강가({int(B['bridge.bank'])}m 안)에서 놓는다. 물가로 가자."
        if name == "징검다리" and river_w(p.y) > B["jing.max_w"]:
            return f"징검다리는 강폭이 {int(B['jing.max_w'])}m 안인 얕은 여울에 놓는다. 강이 좁아지는 곳을 찾자."
        if river_w(p.y) > B["bridge.max_width"]:
            return "여기는 강폭이 너무 넓다. 강이 좁아지는 곳을 찾자."
        for s in self.structs.values():
            if s.kind in (BRIDGE, "징검다리") and abs(s.y - p.y) < B["bridge.gap"]:
                return "가까이에 이미 다리가 있다."
        return None

    def on_bridge(self, x, y):
        for s in self.structs.values():
            if s.kind in (BRIDGE, "징검다리") and abs(y - s.y) < B["bridge.half"] and abs(x - s.x) < river_w(s.y) / 2 + 2.5 and not self.jing_submerged(s):
                return s
        return None

    def place_bridge(self, s):
        """지어진 다리를 강 한가운데로 옮긴다 (crafting 이 지은 직후 부른다)"""
        s.x = river_x(s.y)

    def _step_bridge(self, dt):
        """다리로 건넌 사람 세기: 둑 한쪽에서 다리를 타고 다른 쪽 둑에 닿으면 한 번"""
        if self.flood < 0.5:
            for s in self.structs.values():
                if s.kind in (BRIDGE, "징검다리") and getattr(s, "flood_rolled", False):
                    s.flood_rolled = False
        for p in self.people.values():
            if not p.active:
                continue
            side = 1 if p.x > river_x(p.y) else -1
            edge = abs(p.x - river_x(p.y)) - river_w(p.y) / 2
            st = self._bridge_side.get(p.id)
            b = self.on_bridge(p.x, p.y)
            if b:
                if st is None or st[1] is None:
                    self._bridge_side[p.id] = (st[0] if st else side, b.id)
                continue
            if edge < 0:   # 다리 밖 물속
                self._bridge_side[p.id] = (side, None)
                continue
            if st and st[1] is not None and st[0] != side:
                b = self.structs.get(st[1])
                p.bridge_crossings = getattr(p, "bridge_crossings", 0) + 1
                self.dap_cross(p, b)   # 대보름 밤 다리밟기 (dapgyo.py)
                if b and b.owner != p.id:
                    o = self.people.get(b.owner)
                    if o and o.active and self.rng.random() < 0.3:
                        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 내가 놓은 다리로 강을 건넜다."})
                    if o:
                        o.bridge_users = getattr(o, "bridge_users", 0) + 1
            self._bridge_side[p.id] = (side, None)

    def bridge_flood(self, s):
        """큰물: 다리가 떠내려갈 수 있다. 남으면 True"""
        if self.flood < B["bridge.flood_level"] or getattr(s, "flood_rolled", False):
            return True
        s.flood_rolled = True   # 큰물 한 번에 한 번만 버티는지 본다
        if self.rng.random() >= B["bridge.flood_break"]:
            return True
        self._remove_struct(s)
        self.broadcast("불어난 강물이 다리를 쓸어 갔다!", "danger", s.x, s.y, 200)
        return False
