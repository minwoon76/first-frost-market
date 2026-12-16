"""거위 (육백열일곱째 장 "거위").

- 봄이면 강가 갈대 둑에 개리(들거위) 한 쌍이 둥지를 튼다 (goo_spot: 해마다 crc32 로 CAMP y±B["goo.span"] 서쪽·동쪽 둑).
  개리 알 꺼내기(goo_take): 봄, 둥지 B["goo.r"]m 안, 해마다 한 사람 한 번 "개리 알" 하나.
  어미가 날개를 퍼덕이며 쪼아 댄다 (체력 −B["goo.peck"]).
- 닭장에 앉히기(goo_set{id}): 내 닭장에 닭이 있으면 암탉이 거위 알을 품는다 (닭장 inv "거위날" = 깰 날, B["goo.days"]일 뒤).
  _step_geowi 가 날이 되면 깬다 → 닭장 inv "거위" (많아야 B["goo.max"]마리).
- 거위는 낯선 것을 보면 꽥꽥 요란하게 운다: 거위가 사는 닭장엔
  · 여우가 못 숨어든다 (yeou, 개가 짖을 때처럼 goo_honk),
  · 족제비도 달아난다 (jokjebi.jjok_raid 맨 앞).
- 봄이면 거위가 B["goo.lay"]일마다 큰 "거위알"을 낳는다 (닭장 inv "거위알", 꺼내기는 coop 꺼내기와 따로 goo_eggs{id}).
- 기록: goo_takes, goo_hatched, goo_honks, goo_eggs_n, goo_year.
"""
import zlib

from ..config import B
from ..terrain import CAMP, CYCLE, dist, river_w, river_x

COOP = "닭장"
EGG = "개리 알"
BIG = "거위알"


class GeowiSystem:
    COMMANDS = {"goo_take": ("_cmd_goo_take", True), "goo_set": ("_cmd_goo_set", True),
                "goo_eggs": ("_cmd_goo_eggs", True)}

    def _goo_year(self):
        return ((self.day_no - 1) // 6 + 1) // 4

    def goo_spot(self, year=None):
        y0 = self._goo_year() if year is None else year
        h = zlib.crc32(f"goo:{y0}".encode())
        span = int(B["goo.span"])
        y = CAMP[1] + (h % (2 * span + 1)) - span
        side = 1 if (h >> 11) & 1 else -1
        x = river_x(y) + side * (river_w(y) / 2 + 2.5)
        return round(x, 1), round(float(y), 1)

    def _cmd_goo_take(self, p, msg):
        if self.season != "봄":
            return p.say("개리는 봄에 알을 낳는다.") or True
        x, y = self.goo_spot()
        if dist(x, y, p.x, p.y) > B["goo.r"]:
            return p.say("개리 둥지 곁으로 가자.") or True
        if getattr(p, "goo_year", None) == self._goo_year():
            return p.say("올해는 벌써 알을 꺼냈다. 나머지는 개리가 품게 두자.") or True
        if p.add(EGG) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.goo_year = self._goo_year()
        p.goo_takes = getattr(p, "goo_takes", 0) + 1
        p.hp = max(1.0, p.hp - B["goo.peck"])
        p.out.append({"k": "got", "m": "+" + EGG, "item": EGG})
        p.say("갈대 둥지에서 커다란 알을 하나 꺼냈다. 어미 개리가 목을 쭉 빼고 꽥꽥, 정강이를 콕콕 쪼았다. 아야! "
              "닭장 암탉에게 품게 하면 거위가 깬다.", "good")
        return True

    def _goo_coop(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != COOP or s.owner != p.id:
            p.say("내 닭장에서 해야 한다.")
            return None
        if dist(s.x, s.y, p.x, p.y) > B["goo.reach"]:
            p.say("닭장 곁으로 가자.")
            return None
        return s

    def _cmd_goo_set(self, p, msg):
        s = self._goo_coop(p, msg)
        if not s:
            return True
        if not p.has(EGG):
            return p.say("개리 알이 없다. 봄 강가 개리 둥지에서 꺼내자.") or True
        if int(s.inv.get("닭", 0)) < 1:
            return p.say("알을 품어 줄 암탉이 있어야 한다.") or True
        if s.inv.get("거위날") or int(s.inv.get("거위", 0)) >= B["goo.max"]:
            return p.say("이 닭장엔 더 앉힐 자리가 없다.") or True
        p.take(EGG, 1)
        s.inv["거위날"] = self.day_no + int(B["goo.days"])
        self.structs_changed = True
        p.say(f"암탉 품에 커다란 개리 알을 밀어 넣었다. 암탉이 갸웃하더니 꼭 품는다. {int(B['goo.days'])}일 뒤면 깬다.", "good")
        return True

    def _cmd_goo_eggs(self, p, msg):
        s = self._goo_coop(p, msg)
        if not s:
            return True
        n = int(s.inv.get(BIG, 0))
        if n <= 0:
            return p.say("거위알이 없다.") or True
        got = p.add(BIG, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        s.inv[BIG] = n - got
        if not s.inv[BIG]:
            del s.inv[BIG]
        self.structs_changed = True
        p.goo_eggs_n = getattr(p, "goo_eggs_n", 0) + got
        p.say(f"거위알 {got}개를 꺼냈다. 달걀 셋을 합친 만큼 크다. 거위가 꽥 하고 째려본다.", "good")
        return True

    def goo_honk(self, s, o, what):
        """여우·족제비가 닭장에 들려 할 때: 거위가 있으면 꽥꽥 울어 쫓는다 (True)."""
        if int(s.inv.get("거위", 0)) <= 0:
            return False
        if o:
            o.goo_honks = getattr(o, "goo_honks", 0) + 1
            if o.active:
                o.out.append({"k": "info", "m": f"한밤에 거위가 꽥꽥꽥 난리를 쳤다! 닭장에 숨어들던 {what}이(가) 혼비백산 달아났다."})
        return True

    def _step_geowi(self, dt):
        self._goo_acc = getattr(self, "_goo_acc", 0.0) + dt
        if self._goo_acc < 5.0:
            return
        self._goo_acc = 0.0
        for s in self.structs.values():
            if s.kind != COOP:
                continue
            due = s.inv.get("거위날")
            if due and self.day_no >= due:
                del s.inv["거위날"]
                s.inv["거위"] = min(int(B["goo.max"]), int(s.inv.get("거위", 0)) + 1)
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o:
                    o.goo_hatched = getattr(o, "goo_hatched", 0) + 1
                    if o.active:
                        o.say("닭장에서 노란 솜털 거위 새끼가 깼다! 암탉을 엄마인 줄 알고 졸졸 따라다닌다.", "good")
                    if o.goo_hatched == 1:
                        self.chr_add(f"{o.name}의 닭장에서 거위가 깼다")
            geese = int(s.inv.get("거위", 0))
            if geese and self.season == "봄" and s.inv.get("거위알날") != self.day_no and self.day_no % max(1, int(B["goo.lay"])) == 0:
                s.inv["거위알날"] = self.day_no
                s.inv[BIG] = min(6, int(s.inv.get(BIG, 0)) + geese)
                self.structs_changed = True

    def goo_view(self, p):
        """{nest: [x,y,꺼낼 수 있음] (봄, B["goo.show"]m 안), coops: [[id, 거위, 깰 날까지, 거위알]] 곁 내 닭장, egg: 거위 알 지님}."""
        if p.bot:
            return None
        out = {}
        if self.season == "봄":
            x, y = self.goo_spot()
            if dist(x, y, p.x, p.y) <= B["goo.show"]:
                out["nest"] = [x, y, 1 if getattr(p, "goo_year", None) != self._goo_year() else 0]
        coops = []
        for s in self.structs.values():
            if s.kind == COOP and s.owner == p.id and dist(s.x, s.y, p.x, p.y) <= B["goo.reach"]:
                due = s.inv.get("거위날")
                coops.append([s.id, int(s.inv.get("거위", 0)), max(0, int(due) - self.day_no) if due else -1,
                              int(s.inv.get(BIG, 0)), int(s.inv.get("닭", 0))])
        if coops:
            out["coops"] = coops
        if p.has(EGG):
            out["egg"] = 1
        return out or None
