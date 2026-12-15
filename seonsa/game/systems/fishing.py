"""물고기와 얼어붙은 강 (열째 장 "얼어붙은 강").

- 강에는 물고기가 산다. 낚싯대(나뭇가지·끈·뼈 낚싯바늘)를 들고 강가에서 낚는다.
- 겨울엔 강이 꽁꽁 언다. 얼음 위를 걸을 수 있고(물에 젖지 않는다), 낚시는 얼음에 구멍을 뚫어야 한다.
  얼음 구멍(Struct kind "얼음 구멍", inv {"남은": 다시 얼기까지 남은 초})은 시간이 지나면 다시 얼어붙는다.
  겨울 물고기는 숨 쉬러 구멍 밑으로 모여 입질이 잦다.
- 강을 25m 토막으로 나눠 토막마다 물고기 수가 있다. 한곳에서 너무 많이 낚으면 입질이 끊긴다 (다른 토막으로 옮기자).
- 물고기는 생고기처럼 상한다 (겨울엔 얼어서 멀쩡하다). 불에 구우면 든든하다.
"""
from ..config import B
from ..entities import Struct
from ..terrain import dist, river_x, river_w, WATER

HOLE = "얼음 구멍"
SEG = 25.0


class FishingSystem:
    COMMANDS = {
        "fish": ("_cmd_fish", True),
        "ice": ("_cmd_ice", True),
    }

    def init_fishing(self):
        self.fish_stock = {}     # 강 토막 번호 → 남은 물고기 수 (없으면 가득)
        self._fish_acc = 0.0

    @property
    def river_frozen(self):
        return self.season == "겨울"

    def holes(self):
        return [s for s in self.structs.values() if s.kind == HOLE]

    def _fish_seg(self, y):
        return int(y // SEG)

    def fish_left(self, y):
        return self.fish_stock.get(self._fish_seg(y), B["fish.stock"])

    def _near_hole(self, p, hid=None, rng=2.6):
        if hid is not None:
            s = self.structs.get(hid)
            if s and s.kind == HOLE and dist(p.x, p.y, s.x, s.y) <= rng:
                return s
        best = min(self.holes(), key=lambda s: dist(p.x, p.y, s.x, s.y), default=None)
        return best if best and dist(p.x, p.y, best.x, best.y) <= rng else None

    # ── 얼음 깨기 ──
    def _cmd_ice(self, p, msg):
        if not self.river_frozen:
            return p.say("강이 얼지 않았다. 그냥 강가에서 낚으면 된다.")
        if not self.near_river(p.x, p.y, B["fish.reach"]):
            return p.say("언 강 곁이나 얼음 위에서 구멍을 뚫을 수 있다.")
        if not (p.has("돌도끼") or p.has("구리 도끼") or p.has("쇠도끼") or p.has("돌창") or p.has("돌")):
            return p.say("얼음을 깰 것이 없다. 돌도끼나 돌창, 하다못해 돌이라도.")
        if self._near_hole(p, None, 2.0):
            return p.say("곁에 이미 구멍이 있다.")
        tool = "돌도끼" if (p.has("돌도끼") or p.has("구리 도끼") or p.has("쇠도끼")) else "돌창" if p.has("돌창") else "돌"
        dur = B["fish.ice_time"] * (1.0 if tool == "돌도끼" else 1.6 if tool == "돌창" else 2.5)
        self._set_action(p, "ice", dur, {"tool": tool})
        return True

    def _finish_ice(self, p, a):
        if not self.river_frozen:
            return
        # 구멍은 얼음(강) 위에: 사람이 강둑에 섰으면 강 쪽으로 한 걸음 들인다
        rx, half = river_x(p.y), river_w(p.y) / 2
        x = min(max(p.x, rx - half + 1.2), rx + half - 1.2)
        s = Struct(self.nid(), HOLE, round(x, 2), round(p.y, 2), p.id)
        s.inv = {"남은": float(B["fish.hole_life"])}
        self.structs[s.id] = s
        self.structs_changed = True
        p.ice_holes = getattr(p, "ice_holes", 0) + 1
        self.ice_blocks_from_hole(p)   # 도끼로 떠낸 얼음덩이 (icehouse.py)
        p.say("쩡! 얼음에 구멍이 뚫렸다. 검은 물이 출렁인다. 낚싯줄을 드리우자.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 언 강에 구멍을 뚫었다.", p.x, p.y)

    # ── 낚시 ──
    def _cmd_fish(self, p, msg):
        if not p.has("낚싯대"):
            return p.say("낚싯대가 없다. 나뭇가지에 끈을 매고 뼈로 바늘을 깎자.")
        hole = None
        if self.river_frozen:
            hole = self._near_hole(p, msg.get("id"))
            if not hole:
                return p.say("강이 꽁꽁 얼었다. 얼음에 구멍부터 뚫자.")
        elif not self.near_river(p.x, p.y, B["fish.reach"]):
            return p.say("강가에서 낚을 수 있다.")
        self._set_action(p, "fish", B["fish.time"], {"hole": hole.id if hole else None})
        return True

    def _finish_fish(self, p, a):
        y = p.y
        left = self.fish_left(y)
        k = left / max(1, B["fish.stock"])
        bite = B["fish.bite"] * (B["fish.winter_bite"] if self.river_frozen else 1.0) * (0.25 + 0.75 * k)
        if self.weather in ("rain", "storm") and not self.river_frozen:
            bite *= B["fish.rain_bite"]
        boat = not self.river_frozen and p.has("통나무배") and self.cell(p.x, p.y) == WATER   # 배를 띄워 강 한가운데 깊은 물에서
        if boat:
            bite *= B["canoe.bite"]
        bite *= self.fog_bite(p)   # 안개 낀 물가 (angae.py)
        bite *= self.maemi_bite(p)   # 매미 미끼 (maemi.py)
        worm = self.jiren_bite(p)   # 지렁이 미끼 (jireongi.py)
        bite *= worm
        grub = self.gub_bite(p)   # 굼벵이 미끼 (gumbeongi.py)
        bite *= grub
        live = self.sgs_bite(p)   # 송사리 산 미끼 (songsari.py)
        bite *= live
        pupa = self.pupa_bite(p)   # 번데기 떡밥 (beondegi.py)
        bite *= pupa
        bite *= self.yeoneo_bite()   # 연어 철 (yeoneo.py)
        bite *= self.jip_bite(p)   # 집어등 (jibeo.py)
        bite *= self.ksf_bite(p)   # 물총새 여울 (mulchongsae.py)
        bite *= self.hrs_bite(p)   # 하루살이 떼 (harusari.py)
        otter = self.otter_bite(p)   # 수달 노는 여울 (sudal.py)
        bite *= otter
        if left <= 0 or self.rng.random() >= bite:
            if self.bingeo_fish(p):   # 겨울 얼음 구멍 빙어 떼 (bingeo.py)
                return
            if left <= 1:
                return p.say("한참을 기다려도 입질이 없다. 이 언저리 물고기는 다 낚였나 보다. 다른 곳으로 옮기자.", "warn")
            return p.say("찌가 꼼짝도 않는다... 다시 드리워 보자.")
        if p.add("물고기") == 0:
            return p.say("물고기를 낚았지만 가방이 꽉 찼다. 놓아주었다.", "warn")
        self.fish_stock[self._fish_seg(y)] = left - 1
        p.fish_caught = getattr(p, "fish_caught", 0) + 1
        self.jiren_bait_used(p, worm)
        self.maemi_bait_used(p)
        self.gub_bait_used(p, grub)
        self.sgs_bait_used(p, live)
        self.pupa_bait_used(p, pupa)
        self.otter_fish(p, otter)
        self.jip_caught(p)   # 집어등 (jibeo.py)
        self.hrs_caught(p)   # 하루살이 떼 (harusari.py)
        self.ksf_fish(p)   # 물총새 여울 (mulchongsae.py)
        self.wc_catch(p, bool(worm))   # 월척 (wolcheok.py)
        if self.sgr_fish(p):   # 쏘가리 여울 (sogari.py)
            return
        if self.iny_fish(p):   # 잉어 (ingeo.py)
            return
        if self.yeoneo_fish(p):   # 연어 (yeoneo.py)
            return
        if self.megi_fish(p):   # 메기 (megi.py)
            return
        self.fog_fish_note(p)
        if boat:
            p.canoe_fish = getattr(p, "canoe_fish", 0) + 1
        if self.river_frozen:
            p.ice_fish = getattr(p, "ice_fish", 0) + 1
        p.out.append({"k": "got", "m": "+물고기", "item": "물고기"})
        p.say("파닥파닥! 물고기를 낚았다!" + (" 겨울엔 얼어서 상하지 않는다." if self.river_frozen else ""), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 물고기를 낚았다.", p.x, p.y)
        if self.rng.random() < B["fish.rod_break"]:
            p.take("낚싯대")
            p.say("뚝! 큰 놈이 낚싯줄을 끊고 달아났다. 낚싯대를 새로 만들어야 한다.", "warn")

    # ── 시간이 흐르며: 물고기는 다시 늘고, 얼음 구멍은 다시 언다 ──
    def _step_fishing(self, dt):
        self._fish_acc += dt
        if self._fish_acc < 2.0:
            return
        step, self._fish_acc = self._fish_acc, 0.0
        if self.fish_stock:
            grow = step / max(1.0, B["fish.regrow"])
            for seg in list(self.fish_stock):
                n = self.fish_stock[seg] + grow
                if n >= B["fish.stock"]:
                    del self.fish_stock[seg]
                else:
                    self.fish_stock[seg] = n
        for s in self.holes():
            if not self.river_frozen:     # 봄이 와 얼음이 녹았다
                del self.structs[s.id]
                self.structs_changed = True
                continue
            cold = 2.0 if self.dark > 0.45 else 1.0   # 밤엔 더 빨리 언다
            s.inv["남은"] = s.inv.get("남은", 0) - step * cold
            if s.inv["남은"] <= 0:
                del self.structs[s.id]
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and dist(o.x, o.y, s.x, s.y) < 30:
                    o.out.append({"k": "info", "m": "얼음 구멍이 다시 얼어붙었다."})
