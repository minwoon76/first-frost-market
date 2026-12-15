"""복토 훔치기 (칠백일흔여섯째 장 "복토").

- 정월 열나흗날 밤(대보름 전날 밤, bto_night)엔 잘사는 집 마당 흙을 몰래 한 줌 떠다
  내 부뚜막에 바르면 그 집 복이 우리 집으로 온다고들 했다. 그래서 부잣집은 그 밤 마당을 지켰다.
- 흙 뜨기 (bto_take{id}): 그 밤, 남의 집(shelter, 주인이 나 아님) B["bto.reach"]m 안 → 복토 1 (한 해 한 번).
  집 주인이 깨어 있고 B["bto.watch"]m 안에 있으면 들킨다: "에끼, 남의 복을 퍼 가나!" (bto_caught, 흙은 못 뜸).
  마을에서 창고에 든 것이 가장 많은 집이면 "부잣집 흙" (사람 bto_rich = 그해).
- 부뚜막에 바르기 (bto_put): 복토를 들고 내 집 곁 내 불(_jwg_hearth, B["jwg.reach"]m)에서 → 집 inv "복토해" = 그해.
  그해 거두기마다 B["bto.bonus"]배, 부잣집 흙이면 B["bto.rich"]배 (bto_yield, 적어도 하나 더).
- 흙을 뺏긴 집 주인은 이튿날 아침 마당이 파인 걸 본다 (bto_lost, 해는 없음).
- 기록: bto_takes, bto_puts, bto_caught, bto_lost.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

SOIL = "복토"


class BoktoSystem:
    COMMANDS = {"bto_take": ("_cmd_bto_take", True), "bto_put": ("_cmd_bto_put", True)}

    def bto_night(self):
        """대보름 전날 밤 (해 진 뒤부터 이튿날 새벽까지)."""
        return self.season == "봄" and self.is_night and self.full_moon(self.day_no + 1)

    def _bto_wealth(self, owner):
        return sum(sum(v for v in s.inv.values() if isinstance(v, (int, float)))
                   for s in self.structs.values() if s.owner == owner and struct_role(s.kind) == "store")

    def _bto_houses(self, p):
        return [s for s in self.structs.values()
                if struct_role(s.kind) == "shelter" and s.owner is not None and s.owner != p.id]

    def _bto_rich_owner(self, p):
        """창고에 든 것이 가장 많은 남의 집 주인 (나 빼고)."""
        best = None
        for s in self._bto_houses(p):
            w = self._bto_wealth(s.owner)
            if best is None or w > best[0]:
                best = (w, s.owner)
        return best[1] if best else None

    def _bto_target(self, p):
        """안내할 집: 부잣집 가운데 나와 가장 가까운 것."""
        rich = self._bto_rich_owner(p)
        best = None
        for s in self._bto_houses(p):
            if s.owner != rich:
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if best is None or d < best[0]:
                best = (d, s)
        return best[1] if best else None

    def _bto_house_near(self, p, r):
        best = None
        for s in self._bto_houses(p):
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _bto_watcher(self, s):
        o = self.people.get(s.owner)
        if o is None or not o.connected or o.hp <= 0:
            return None
        if o.action and o.action.get("kind") == "sleep":
            return None
        return o if dist(o.x, o.y, s.x, s.y) <= B["bto.watch"] else None

    def bto_can_take(self, p):
        return bool(self.bto_night() and getattr(p, "bto_year", None) != self.seol_year()
                    and not p.has(SOIL) and self._bto_house_near(p, B["bto.reach"]))

    def _cmd_bto_take(self, p, msg):
        s = self.structs.get(msg.get("id")) if msg.get("id") is not None else None
        if s is None or s not in self._bto_houses(p) or dist(s.x, s.y, p.x, p.y) > B["bto.reach"]:
            s = self._bto_house_near(p, B["bto.reach"])
        if s is None:
            return p.say("남의 집 마당 곁으로 가야 흙을 뜬다.") or True
        if not self.bto_night():
            return p.say("복토는 정월 열나흗날 밤(대보름 전날 밤)에 몰래 뜬다.") or True
        if getattr(p, "bto_year", None) == self.seol_year() or p.has(SOIL):
            return p.say("올해 복토는 벌써 떠 왔다. 욕심내면 복이 달아난다.") or True
        o = self._bto_watcher(s)
        if o is not None:
            p.bto_caught = getattr(p, "bto_caught", 0) + 1
            o.out.append({"k": "info", "m": f"마당에서 바스락! {self.label_for(o, p)}이(가) 흙을 뜨려다 들켰다. \"에끼, 남의 복을 퍼 가나!\" 둘이 마주 보고 웃었다."})
            return p.say(f"\"에끼, 남의 복을 퍼 가나!\" 집주인 {self.label_for(p, o)}에게 들켰다. 머쓱하게 웃으며 물러났다. 주인 없는 틈을 노리자.", "warn") or True
        if p.add(SOIL, 1) <= 0:
            return p.say("가방이 꽉 차서 흙 한 줌 담을 데가 없다.") or True
        rich = s.owner == self._bto_rich_owner(p)
        p.bto_year = self.seol_year()
        p.bto_rich = self.seol_year() if rich else None
        p.bto_takes = getattr(p, "bto_takes", 0) + 1
        s.inv["복토뺏긴날"] = self.day_no
        self.structs_changed = True
        p.out.append({"k": "got", "m": f"+{SOIL} 1", "item": SOIL})
        if rich:
            p.say("마을에서 곳간이 가장 그득한 집 마당 흙을 한 줌 몰래 떴다. 부잣집 흙이다! 얼른 내 부뚜막에 바르자.", "good")
        else:
            p.say("남의 집 마당 흙을 한 줌 몰래 떴다. 복이 묻어 있으려나? 얼른 내 부뚜막에 바르자.", "good")
        return True

    def _bto_home(self, p):
        f = self._jwg_hearth(p)
        if f is None:
            return None, None
        homes = [s for s in self.structs.values() if s.owner == p.id and struct_role(s.kind) == "shelter"]
        h = min(homes, key=lambda s: dist(s.x, s.y, f.x, f.y)) if homes else None
        return f, h

    def bto_done(self, p):
        return any(s.owner == p.id and struct_role(s.kind) == "shelter" and s.inv.get("복토해") == self.seol_year()
                   for s in self.structs.values())

    def bto_can_put(self, p):
        f, h = self._bto_home(p)
        return bool(f and h and p.has(SOIL) and dist(f.x, f.y, p.x, p.y) <= B["jwg.reach"])

    def _cmd_bto_put(self, p, msg):
        if not p.has(SOIL):
            return p.say("바를 복토가 없다.") or True
        f, h = self._bto_home(p)
        if f is None or h is None:
            return p.say("내 집 곁 내 불(부뚜막)에 바르자.") or True
        if dist(f.x, f.y, p.x, p.y) > B["jwg.reach"]:
            return p.say("부뚜막 곁으로 가자.") or True
        p.take(SOIL)
        p.bto_puts = getattr(p, "bto_puts", 0) + 1
        h.inv["복토해"] = self.seol_year()
        h.inv["복토부자"] = 1 if getattr(p, "bto_rich", None) == self.seol_year() else 0
        self.structs_changed = True
        p.joy = max(getattr(p, "joy", 0.0), B["bto.joy"])
        p.say("떠 온 흙을 부뚜막에 꾹꾹 발랐다. \"이 집 복도 우리 집으로 오너라.\" 올해 농사가 잘되려나." + (" 부잣집 흙이니 더 그럴 테지!" if h.inv["복토부자"] else ""), "good")
        return True

    def bto_yield(self, p, n):
        """farming 거두기. (n, 덧붙일 글)."""
        if n <= 0 or p.bot:
            return n, ""
        yr = self.seol_year()
        hs = [s for s in self.structs.values() if s.owner == p.id and struct_role(s.kind) == "shelter" and s.inv.get("복토해") == yr]
        if not hs:
            return n, ""
        rich = any(s.inv.get("복토부자") for s in hs)
        m = max(n + 1, int(round(n * (B["bto.rich"] if rich else B["bto.bonus"]))))
        return m, " 부뚜막에 바른 복토 덕인가, 올해는 소출이 넉넉하다."

    def _step_bokto(self, dt):
        if self.is_night or self.tod > B["bto.tell"]:
            return
        for s in self.structs.values():
            d = s.inv.get("복토뺏긴날")
            if d is None or d >= self.day_no:
                continue
            s.inv.pop("복토뺏긴날", None)
            self.structs_changed = True
            o = self.people.get(s.owner)
            if o is None or o.bot:
                continue
            o.bto_lost = getattr(o, "bto_lost", 0) + 1
            o.out.append({"k": "info", "m": "아침에 나와 보니 마당 한구석 흙이 한 줌 파여 있다. 누가 간밤에 복토를 떠 갔구나! 우리 집이 잘산다는 소리겠지. 내년엔 마당을 지켜야지."})

    def bto_view(self, p):
        """[집 x, 집 y, 뜰 수 있나, 복토 있나, 불 x, 불 y, 바를 수 있나, 올해 발랐나, 오늘 밤인가] 또는 None."""
        if p.bot:
            return None
        night = 1 if self.bto_night() else 0
        has = 1 if p.has(SOIL) else 0
        done = 1 if self.bto_done(p) else 0
        if not night and not has and not done:
            return None
        s = self._bto_target(p) if night else None
        f, h = self._bto_home(p)
        return [round(s.x, 1) if s else None, round(s.y, 1) if s else None, 1 if self.bto_can_take(p) else 0, has,
                round(f.x, 1) if f else None, round(f.y, 1) if f else None, 1 if self.bto_can_put(p) else 0, done, night]
