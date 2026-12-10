"""한식 나무 심기 (이백쉰째 장 "한식").

- 봄에 나무를 하다 보면 B["sik.find"] 확률로 그루터기 곁에 돋은 묘목을 캔다 (gathering, sik_find).
- 어린 나무(레시피, 묘목 1, place "sapling"): 원하는 자리에 심는다. 날이 바뀔 때마다(겨울 빼고) 1씩 자라
  B["sik.days"]에 닿으면 다 큰 나무가 된다 (struct inv "자람", "다 큼"). 비 오는 날엔 하루치를 더 자란다.
- 한식(봄 B["sik.hansik"]일째): 아침에 소식이 돌고, 이날 심은 나무는 처음부터 B["sik.hansik_bonus"]만큼 자라 있다.
- 다 큰 나무는:
  - 그늘: 곁(B["sik.shade_r"]m)에선 더위가 B["sik.shade_k"]배 (heat, sik_shade).
  - 뿌리가 흙을 붙잡는다: 곁(B["sik.slide_r"]m) 건물은 산사태에 멀쩡하다 (sansatae, sik_roots).
  - 가지치기(명령 sik_prune{id}, 나무마다 하루 한 번): 나뭇가지 B["sik.twigs"], 장작 1.
- 기록: sik_found, sik_planted, sik_hansik, sik_grown, sik_prunes, sik_saved.
"""
from ..config import B
from ..terrain import dist

SEEDLING = "묘목"
SAP = "어린 나무"


class SikmokSystem:
    COMMANDS = {"sik_prune": ("_cmd_sik_prune", True)}

    def is_hansik(self):
        return self.season == "봄" and self.season_day()[0] == int(B["sik.hansik"])

    def sik_grown(self, s):
        return s.kind == SAP and bool(s.inv.get("다 큼"))

    def sik_find(self, p, r):
        """gathering 이 나무를 한 뒤 부른다."""
        if p.bot or r.kind != "tree" or self.season != "봄" or self.rng.random() >= B["sik.find"]:
            return False
        if p.add(SEEDLING, 1) <= 0:
            return False
        p.sik_found = getattr(p, "sik_found", 0) + 1
        p.out.append({"k": "got", "m": f"+{SEEDLING}", "item": SEEDLING})
        if p.sik_found <= 2:
            p.say("그루터기 곁에 뿌리째 돋은 어린 나무가 있다. 흙째 조심스레 떴다. 집 곁에 심어 키워 보자.", "good")
        return True

    def sik_built(self, p, name, s):
        """crafting 이 어린 나무를 심은 뒤 부른다."""
        if name != SAP or not s:
            return
        s.inv["자람"] = 0
        p.sik_planted = getattr(p, "sik_planted", 0) + 1
        if self.is_hansik():
            s.inv["자람"] = int(B["sik.hansik_bonus"])
            p.sik_hansik = getattr(p, "sik_hansik", 0) + 1
            p.say("한식날 심은 나무다. 이날 심으면 잘 산다더니 뿌리가 벌써 자리를 잡았다.", "good")
        else:
            p.say(f"구덩이를 파고 묘목을 심어 흙을 꾹꾹 밟았다. {int(B['sik.days'])}날쯤 지나면 그늘을 드리우는 나무가 된다.", "good")

    def _step_sikmok(self, dt):
        if getattr(self, "_sik_day", None) == self.day_no:
            return
        first = getattr(self, "_sik_day", None) is None
        self._sik_day = self.day_no
        if self.is_hansik() and not first:
            self.broadcast("한식이다. 찬 음식을 먹고 조상 산소를 돌보는 날. 이날 심은 나무는 잘 산다고들 한다.", "info")
        if first or self.season == "겨울":
            return
        rain = self.weather in ("rain", "storm")
        need = int(B["sik.days"])
        for s in self.structs.values():
            if s.kind != SAP or s.inv.get("다 큼"):
                continue
            s.inv["자람"] = min(need, s.inv.get("자람", 0) + (2 if rain else 1))
            self.structs_changed = True
            if s.inv["자람"] >= need:
                s.inv["다 큼"] = 1
                o = self.people.get(s.owner)
                if o:
                    o.sik_grown = getattr(o, "sik_grown", 0) + 1
                    if o.active:
                        o.say("심어 둔 나무가 훌쩍 자라 그늘을 드리운다. 뿌리가 흙을 붙잡고, 가지를 쳐 땔감도 얻는다.", "good")

    def _sik_near(self, x, y, r):
        for s in self.structs.values():
            if s.kind == SAP and s.inv.get("다 큼") and abs(s.x - x) <= r and abs(s.y - y) <= r and dist(s.x, s.y, x, y) <= r:
                return s
        return None

    def sik_shade(self, p):
        """heat 가 부른다."""
        return B["sik.shade_k"] if self._sik_near(p.x, p.y, B["sik.shade_r"]) else 1.0

    def sik_roots(self, s):
        """sansatae 가 부른다: 곁에 다 큰 나무가 있으면 산사태에 멀쩡."""
        if s.kind == SAP or not self._sik_near(s.x, s.y, B["sik.slide_r"]):
            return False
        o = self.people.get(s.owner)
        if o:
            o.sik_saved = getattr(o, "sik_saved", 0) + 1
        return True

    def _cmd_sik_prune(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != SAP or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("심은 나무 곁에서 가지를 친다.")
        if not s.inv.get("다 큼"):
            return p.say(f"아직 어린 나무다. 다 자라야 가지를 친다 ({s.inv.get('자람', 0)}/{int(B['sik.days'])}).")
        if s.inv.get("친 날") == self.day_no:
            return p.say("오늘은 벌써 가지를 쳤다.")
        s.inv["친 날"] = self.day_no
        self.structs_changed = True
        n = p.add("나뭇가지", int(B["sik.twigs"])) + p.add("장작", 1)
        p.sik_prunes = getattr(p, "sik_prunes", 0) + 1
        p.say(f"웃자란 곁가지를 쳐 주었다. 나무는 시원해지고 땔감이 {n}개 생겼다.", "good")
