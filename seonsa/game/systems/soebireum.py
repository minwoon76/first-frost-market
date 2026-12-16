"""쇠비름 (칠백열여섯째 장 "쇠비름").

- 여름·가을 밭 김을 매면(kimmae → sbm_pulled) 뽑은 김 가운데 쇠비름이 고랑에 남는다 (밭 짐 "쇠비름" = 줌, 최대 B["sbm.max"],
  "쇠비름날" = 둔 날). 쇠비름은 잎에 물을 머금어 뽑아 던져도 좀체 안 죽는다.
- 날이 바뀔 때(_step_soebireum): 둔 쇠비름에 비가 내렸으면(어제부터 last_rain) 다시 뿌리를 내려 밭 김이 줌만큼 도로 돋는다
  (B["kim.max"]까지). 비 없이 B["sbm.dry"]일 볕을 받으면 그제야 말라 죽는다.
- 걷어 내기 (sbm_gather{id}, 밭 곁 B["sbm.r"]m): 고랑의 쇠비름을 몽땅 걷어 "쇠비름"으로 챙긴다 — 다시 못 돋는다.
  걷은 쇠비름은 데쳐 쇠비름 나물(레시피)로 먹는다.
- 기록: sbm_gathered, sbm_back (비 맞고 도로 돋은 번), sbm_cooked.
"""
from ..config import B
from ..terrain import CYCLE, dist

KEY, DAYK, ITEM = "쇠비름", "쇠비름날", "쇠비름"


class SoebireumSystem:
    COMMANDS = {"sbm_gather": ("_cmd_sbm_gather", True)}

    def sbm_pulled(self, p, s, pull):
        """kimmae _finish_kim 훅: 뽑은 김 가운데 쇠비름이 고랑에 남는다. 덧붙일 글을 돌려준다."""
        if s.kind != "밭" or pull <= 0 or self.season not in ("여름", "가을"):
            return ""
        n = min(int(B["sbm.max"]), int(s.inv.get(KEY, 0) or 0) + pull)
        s.inv[KEY] = n
        s.inv[DAYK] = self.day_no
        self.structs_changed = True
        if getattr(p, "sbm_gathered", 0) <= 0 and not p.bot:
            return " 뽑은 풀 가운데 통통한 쇠비름이 고랑에 나뒹군다. 쇠비름은 뽑아 던져도 비만 오면 도로 산다던데..."
        return ""

    def _step_soebireum(self, dt):
        if getattr(self, "_sbm_day", None) == self.day_no:
            return
        self._sbm_day = self.day_no
        rained = self.t - getattr(self, "last_rain", -1e9) < CYCLE or self.weather in ("rain", "storm")
        for s in self.structs.values():
            n = int(s.inv.get(KEY, 0) or 0)
            if s.kind != "밭" or n <= 0:
                continue
            o = self.people.get(s.owner)
            if rained:
                s.inv["김"] = min(int(B["kim.max"]), int(s.inv.get("김", 0) or 0) + n)
                s.inv.pop(KEY, None)
                s.inv.pop(DAYK, None)
                self.structs_changed = True
                if o:
                    o.sbm_back = getattr(o, "sbm_back", 0) + 1
                    if o.active and not o.bot:
                        o.out.append({"k": "warn", "m": "고랑에 던져 둔 쇠비름이 비를 맞고 도로 뿌리를 내렸다! 김이 다시 수북하다. 쇠비름은 뽑으면 바로 걷어 내야 한다."})
            elif self.day_no - int(s.inv.get(DAYK, self.day_no)) >= int(B["sbm.dry"]):
                s.inv.pop(KEY, None)
                s.inv.pop(DAYK, None)
                self.structs_changed = True

    def _cmd_sbm_gather(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if s is None or s.kind != "밭" or dist(s.x, s.y, p.x, p.y) > B["sbm.r"]:
            return p.say("밭 곁으로 가자.") or True
        n = int(s.inv.get(KEY, 0) or 0)
        if n <= 0:
            return p.say("고랑에 쇠비름이 없다.") or True
        got = p.add(ITEM, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        if got < n:
            s.inv[KEY] = n - got
        else:
            s.inv.pop(KEY, None)
            s.inv.pop(DAYK, None)
        self.structs_changed = True
        p.sbm_gathered = getattr(p, "sbm_gathered", 0) + got
        p.say(f"고랑에 나뒹구는 쇠비름 {got}줌을 싹 걷어 냈다. 이제 비가 와도 못 돋는다. 데쳐 무치면 나물이다.", "good")
        return True

    def sbm_made(self, p, name):
        if name == "쇠비름 나물":
            p.sbm_cooked = getattr(p, "sbm_cooked", 0) + 1

    def sbm_view(self, p):
        """[[밭 id, x, y, 줌, 마르기까지 남은 날]] 내 둘레 B["sbm.show"]m 안 쇠비름 둔 밭, 비 오나."""
        if p.bot:
            return None
        fs = []
        for s in self.structs.values():
            n = int(s.inv.get(KEY, 0) or 0)
            if s.kind == "밭" and n > 0 and dist(s.x, s.y, p.x, p.y) <= B["sbm.show"]:
                left = max(0, int(B["sbm.dry"]) - (self.day_no - int(s.inv.get(DAYK, self.day_no))))
                fs.append([s.id, round(s.x, 1), round(s.y, 1), n, left])
        if not fs:
            return None
        return [fs, 1 if self.weather in ("rain", "storm") else 0]
