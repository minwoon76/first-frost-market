"""부추 (오백예순일곱째 장 "부추").

- 봄·여름 풀숲을 뒤지다 B["buc.find"] 확률로 **부추 뿌리**를 캔다 (gathering, buc_find).
- 내 밭 가장자리에 심는다 (buc_plant{id}, 곁 B["buc.reach"]m): 밭 inv "부추포기" +1 (B["buc.max"]포기까지), "부추벤날" = 벤 날.
  밭에 무엇을 심든 거두든 가장자리 부추는 그대로 남는다 (farming._clear_field 가 남김).
- 베어도 또 자란다: 겨울이 아니고 벤 지 B["buc.days"]일 지나면 다시 벨 수 있다 (buc_cut{id}) → 부추 포기 × B["buc.yield"].
  겨울엔 땅속에서 쉬었다가 봄에 다시 올라온다 (겨울에 지난 날은 셈하지 않는다: 봄이 오면 벤 날을 봄 첫날로 당긴다).
- 부추는 먹을거리이고, 비 오는 날 부침개 소(529장 FILLS)로 쓴다.
- 기록: buc_found, buc_planted, buc_cuts, buc_got.
"""
from ..config import B
from ..terrain import dist

ROOT, LEAF, CLUMP, CUT = "부추 뿌리", "부추", "부추포기", "부추벤날"


class BuchuSystem:
    COMMANDS = {"buc_plant": ("_cmd_buc_plant", True), "buc_cut": ("_cmd_buc_cut", True)}

    def buc_find(self, p, r):
        """gathering 이 풀숲을 뒤진 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season not in ("봄", "여름") or self.rng.random() >= B["buc.find"]:
            return False
        if p.add(ROOT, 1) <= 0:
            return False
        p.buc_found = getattr(p, "buc_found", 0) + 1
        p.out.append({"k": "got", "m": f"+{ROOT}", "item": ROOT})
        if p.buc_found <= 2:
            p.say("풀 사이에 가늘고 납작한 잎에서 알싸한 냄새가 난다. 부추다! 뿌리째 캐서 밭가에 심으면 베어도 베어도 또 자란다.", "good")
        return True

    def _buc_field(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "밭" or s.owner != p.id or dist(s.x, s.y, p.x, p.y) > B["buc.reach"]:
            p.say("내 밭 곁에 서야 한다.")
            return None
        return s

    def _cmd_buc_plant(self, p, msg):
        s = self._buc_field(p, msg)
        if not s:
            return True
        n = int(s.inv.get(CLUMP, 0))
        if n >= B["buc.max"]:
            return p.say(f"밭가에 부추가 {n}포기나 있다. 더는 자리가 없다.") or True
        if not p.take(ROOT, 1):
            return p.say("부추 뿌리가 없다. 봄·여름 풀숲을 뒤지다 보면 캔다.") or True
        s.inv[CLUMP] = n + 1
        if n == 0:
            s.inv[CUT] = self.day_no
        self.structs_changed = True
        p.buc_planted = getattr(p, "buc_planted", 0) + 1
        p.say(f"밭 가장자리에 부추 뿌리를 묻고 꾹꾹 눌렀다 ({n + 1}포기). {int(B['buc.days'])}일쯤 지나면 벨 만큼 자란다.", "good")
        return True

    def buc_ready(self, s):
        return (s.inv.get(CLUMP) and self.season != "겨울"
                and self.day_no - int(s.inv.get(CUT, self.day_no)) >= B["buc.days"])

    def _cmd_buc_cut(self, p, msg):
        s = self._buc_field(p, msg)
        if not s:
            return True
        if not s.inv.get(CLUMP):
            return p.say("이 밭엔 부추가 없다.") or True
        if not self.buc_ready(s):
            return p.say("부추가 아직 덜 자랐다." if self.season != "겨울" else "겨울이라 부추가 땅속에서 쉰다. 봄에 다시 올라온다.") or True
        n = int(s.inv[CLUMP] * B["buc.yield"])
        got = p.add(LEAF, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        s.inv[CUT] = self.day_no
        self.structs_changed = True
        p.buc_cuts = getattr(p, "buc_cuts", 0) + 1
        p.buc_got = getattr(p, "buc_got", 0) + got
        p.out.append({"k": "got", "m": f"+{LEAF} {got}", "item": LEAF})
        p.say(f"밑동을 한 뼘 남기고 싹둑 베었다. 부추 {got}줌. 며칠 지나면 또 자란다. 비 오는 날 부침개에 넣자.", "good")
        return True

    def _step_buchu(self, dt):
        """봄이 오면 겨울 동안 지난 날을 셈하지 않게, 벤 날을 봄 첫날로 당긴다."""
        season = self.season
        prev = getattr(self, "_buc_season", None)
        self._buc_season = season
        if prev == "겨울" and season == "봄":
            for s in self.structs.values():
                if s.kind == "밭" and s.inv.get(CLUMP):
                    s.inv[CUT] = self.day_no
                    self.structs_changed = True
                    o = self.people.get(s.owner)
                    if o and o.active and not o.bot:
                        o.say("언 땅을 뚫고 밭가 부추가 파릇파릇 올라왔다.", "good")

    def buc_view(self, p):
        if p.bot:
            return None
        out = []
        for s in self.structs.values():
            if s.kind == "밭" and s.owner == p.id and dist(s.x, s.y, p.x, p.y) <= B["buc.reach"]:
                n = int(s.inv.get(CLUMP, 0))
                canp = 1 if p.inv.get(ROOT) and n < B["buc.max"] else 0
                if n or canp:
                    left = max(0, int(B["buc.days"]) - (self.day_no - int(s.inv.get(CUT, self.day_no)))) if n else 0
                    out.append([s.id, round(s.x, 1), round(s.y, 1), n, 1 if self.buc_ready(s) else 0, canp, left])
        return out or None
