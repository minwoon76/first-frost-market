"""부엉이 (이백여섯째 장 "부엉이").

- 부엉이 집(레시피, place "owlbox"): 장작 2와 끈 1로 속이 빈 상자를 짜서 기둥 위에 올린다 (돌도끼).
- 밤마다 B["owl.every"]초에 한 번, 빈 부엉이 집에 B["owl.move"] 확률로 부엉이가 깃든다 (inv "부엉이"). 낮엔 상자 속에서 잔다.
- 부엉이가 깃든 집에서 B["owl.guard"]m 안의 창고는 쥐가 덜 꾄다 (grainjar 확률 ×B["owl.mice"]). 밭 두더지도 덜 든다 (×B["owl.mole"]).
- 부엉이는 밤에 쥐를 잡아먹고 털과 뼈를 뭉쳐 토해 낸다: 밤마다 B["owl.every"]초에 B["owl.pellet"] 확률로 상자 밑에 "펠릿"이 쌓인다 (최대 B["owl.cap"]).
  주인이 owl_take{id}로 주워 풀면 펠릿 하나에 작은 뼈 1 (뼈바늘·뼈빗 재료)과, 처음엔 "쥐를 이만큼 잡았구나" 하는 앎.
- 밤에 부엉이 집 곁(B["owl.hear"]m)에 있으면 "부엉 부엉" 우는 소리가 들린다 (하룻밤 한 번, 기쁨 조금).
- 기록: owl_set, owl_in, owl_bones, owl_saves.
"""
from ..config import B
from ..terrain import dist

BOX = "부엉이 집"
OWL = "부엉이"
PELLET = "펠릿"


class BuheongSystem:
    COMMANDS = {
        "owl_take": ("_cmd_owl_take", True),
    }

    def owl_built(self, p, name):
        if name == BOX:
            p.owl_set = getattr(p, "owl_set", 0) + 1
            p.say("속이 빈 나무 상자를 짜서 기둥 위에 올렸다. 밤이 되면 부엉이가 깃들지도 모른다. 부엉이는 쥐를 잡는다.", "good")

    def _owl_boxes(self):
        return [s for s in self.structs.values() if s.kind == BOX and s.inv.get(OWL)]

    def owl_near(self, x, y, r):
        return any(dist(s.x, s.y, x, y) <= r for s in self._owl_boxes())

    def owl_mice(self, s):
        """grainjar 쥐 확률에 곱하는 몫"""
        if self.owl_near(s.x, s.y, B["owl.guard"]):
            o = self.people.get(s.owner)
            if o:
                o.owl_saves = getattr(o, "owl_saves", 0) + 1
            return B["owl.mice"]
        return 1.0

    def owl_mole(self, s):
        return B["owl.mole"] if self.owl_near(s.x, s.y, B["owl.guard"]) else 1.0

    def _cmd_owl_take(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != BOX or dist(p.x, p.y, s.x, s.y) > B["owl.reach"]:
            return p.say("부엉이 집 곁에 서야 한다.")
        if not self.may_use(p, s):
            return p.say("남의 부엉이 집이다.")
        n = int(s.inv.get(PELLET, 0))
        if n <= 0:
            return p.say("상자 밑에 아직 아무것도 없다." if s.inv.get(OWL) else "아직 부엉이가 안 깃들었다. 밤을 기다리자.")
        got = p.add("뼈", n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        s.inv[PELLET] = n - got
        if s.inv[PELLET] <= 0:
            s.inv.pop(PELLET, None)
        self.structs_changed = True
        first = not getattr(p, "owl_bones", 0)
        p.owl_bones = getattr(p, "owl_bones", 0) + got
        p.out.append({"k": "got", "m": f"+뼈 {got}", "item": "뼈"})
        p.say(f"상자 밑에 떨어진 잿빛 덩이 {got}개를 풀어 보니 쥐털 속에 작은 뼈가 가득하다."
              + (" 부엉이가 밤새 쥐를 이만큼 잡았구나! 뼈는 바늘이나 빗을 깎는 데 쓰자." if first else ""), "good")
        return True

    def _step_buheong(self, dt):
        self._owl_acc = getattr(self, "_owl_acc", 0.0) + dt
        if self._owl_acc < B["owl.every"]:
            return
        self._owl_acc = 0.0
        if not self.is_night:
            return
        for s in self.structs.values():
            if s.kind != BOX:
                continue
            o = self.people.get(s.owner)
            if not s.inv.get(OWL):
                if self.rng.random() < B["owl.move"]:
                    s.inv[OWL] = 1
                    self.structs_changed = True
                    if o:
                        o.owl_in = getattr(o, "owl_in", 0) + 1
                        if o.active and not o.bot:
                            o.out.append({"k": "good", "m": "어둠 속에서 \"부엉, 부엉\"... 내 부엉이 집에 부엉이가 깃들었다! 이제 창고 쥐가 덜 꾈 것이다."})
                continue
            if s.inv.get(PELLET, 0) < B["owl.cap"] and self.rng.random() < B["owl.pellet"]:
                s.inv[PELLET] = s.inv.get(PELLET, 0) + 1
                self.structs_changed = True
            for p in self.people.values():
                if p.alive and p.active and not p.bot and getattr(p, "owl_heard", None) != self.night_index and dist(p.x, p.y, s.x, s.y) <= B["owl.hear"]:
                    p.owl_heard = self.night_index
                    p.joy = max(getattr(p, "joy", 0.0), B["owl.joy"])
                    p.out.append({"k": "info", "m": "\"부엉, 부엉\"... 부엉이가 운다. 밤 숲이 덜 무섭다."})
