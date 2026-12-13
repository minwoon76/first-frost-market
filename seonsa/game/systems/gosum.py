"""고슴도치 (오백예순다섯째 장 "고슴도치").

- 여름·가을 밤(어둠 ≥ 0.5), 덤불 곁(B["gsd.bush"]m)을 뒤지면 바스락거리던 고슴도치를 찾는다
  (gsd_find, 밤마다 B["gsd.tries"]번, 한 번에 B["gsd.find"] 확률) → 가방에 "고슴도치".
- 내 밭 곁(B["gsd.reach"]m)에 놓아주면 (gsd_free{id}) 밭에 눌러산다 (밭 inv "고슴도치" = 1).
  밤마다 밭 벌레를 잡아먹어, 메뚜기 떼가 그 밭에 오면 분마다 B["gsd.eat"]마리씩 줄인다 (locust.py).
  밤에 내 밭 곁(B["gsd.visit"]m)에 가면 킁킁거리며 다가와 외로움이 풀린다 (하루 한 번, lonely_ease B["gsd.ease"]).
- 겨울잠: 가을에 마른풀 B["gsd.hay"]단으로 밭 귀퉁이에 잠자리를 깔아 주면(gsd_bed{id}, 밭 inv "고슴도치집" = 1)
  겨울에 그 속에서 잠들고(= 2) 봄에 깨어 다시 밭을 지킨다. 잠자리가 없으면 첫 겨울날 떠난다.
- 기록: gsd_found, gsd_freed, gsd_eaten(잡아먹은 메뚜기), gsd_wintered(겨울잠 재운 번).
"""
from ..config import B
from ..terrain import dist

HOG, BED = "고슴도치", "고슴도치집"


class GosumSystem:
    COMMANDS = {"gsd_find": ("_cmd_gsd_find", True), "gsd_free": ("_cmd_gsd_free", True), "gsd_bed": ("_cmd_gsd_bed", True)}

    def gsd_can_find(self, p):
        if p.bot or self.season not in ("여름", "가을") or self.dark < 0.5:
            return False
        if getattr(p, "gsd_night", None) == self.day_no and getattr(p, "gsd_n", 0) >= B["gsd.tries"]:
            return False
        return bool(self.res_near(p.x, p.y, B["gsd.bush"], "bush", False))

    def _cmd_gsd_find(self, p, msg):
        if not self.gsd_can_find(p):
            return p.say("고슴도치는 여름·가을 밤에 덤불 밑을 바스락거린다. (밤마다 몇 번만)") or True
        if getattr(p, "gsd_night", None) != self.day_no:
            p.gsd_night, p.gsd_n = self.day_no, 0
        p.gsd_n += 1
        if self.rng.random() >= B["gsd.find"]:
            return p.say("덤불 밑을 살살 헤쳤다. 바스락… 소리만 나고 놓쳤다.", "info") or True
        if p.add(HOG, 1) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.gsd_found = getattr(p, "gsd_found", 0) + 1
        p.out.append({"k": "got", "m": f"+{HOG}", "item": HOG})
        p.say("낙엽 밑에서 밤톨만 한 가시 뭉치가 동그랗게 말렸다. 고슴도치다! 밭에 놓아주면 벌레를 잡아먹는다.", "good")
        return True

    def _gsd_my_field(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "밭" or s.owner != p.id or dist(s.x, s.y, p.x, p.y) > B["gsd.reach"]:
            p.say("내 밭 곁에 서야 한다.")
            return None
        return s

    def _cmd_gsd_free(self, p, msg):
        s = self._gsd_my_field(p, msg)
        if not s:
            return True
        if s.inv.get(HOG):
            return p.say("이 밭엔 벌써 고슴도치가 산다.") or True
        if not p.take(HOG, 1):
            return p.say("고슴도치가 없다. 여름·가을 밤 덤불 밑을 뒤져 보자.") or True
        s.inv[HOG] = 2 if self.season == "겨울" and s.inv.get(BED) else 1
        self.structs_changed = True
        p.gsd_freed = getattr(p, "gsd_freed", 0) + 1
        p.say("밭고랑에 내려놓으니 가시를 풀고 킁킁 냄새를 맡더니 이랑 사이로 쏙 들어갔다. 밤마다 벌레를 잡아먹을 것이다."
              + (" 가을이 깊으면 마른풀로 잠자리를 깔아 주자. 없으면 겨울에 떠난다." if not s.inv.get(BED) else ""), "good")
        return True

    def _cmd_gsd_bed(self, p, msg):
        s = self._gsd_my_field(p, msg)
        if not s:
            return True
        if s.inv.get(BED):
            return p.say("잠자리는 이미 깔아 두었다.") or True
        need = int(B["gsd.hay"])
        if p.inv.get("마른풀", 0) < need:
            return p.say(f"마른풀이 {need}단 있어야 폭신한 잠자리를 깐다.") or True
        p.take("마른풀", need)
        s.inv[BED] = 1
        self.structs_changed = True
        p.say("밭 귀퉁이에 마른풀을 두툼히 쌓아 굴을 만들었다. 겨우내 고슴도치가 이 속에서 잘 것이다.", "good")
        return True

    def gsd_locust(self, f):
        """locust.py: 메뚜기 떼가 노리는 밭에 깬 고슴도치가 있으면 분마다 잡아먹는 마리."""
        return B["gsd.eat"] if f.inv.get(HOG) == 1 else 0.0

    def _step_gosum(self, dt):
        self._gsd_acc = getattr(self, "_gsd_acc", 0.0) + dt
        if self._gsd_acc < 10.0:
            return
        self._gsd_acc = 0.0
        season = self.season
        prev = getattr(self, "_gsd_season", None)
        self._gsd_season = season
        if prev is not None and prev != season and season in ("겨울", "봄"):
            for s in list(self.structs.values()):
                if s.kind != "밭" or not s.inv.get(HOG):
                    continue
                o = self.people.get(s.owner)
                tell = o if o and o.active and not o.bot else None
                if season == "겨울" and s.inv[HOG] == 1:
                    if s.inv.get(BED):
                        s.inv[HOG] = 2
                        if o:
                            o.gsd_wintered = getattr(o, "gsd_wintered", 0) + 1
                        if tell:
                            tell.say("찬바람에 고슴도치가 마른풀 잠자리로 기어들어 동그랗게 말렸다. 봄까지 겨울잠이다.", "good")
                    else:
                        del s.inv[HOG]
                        if tell:
                            tell.say("첫추위에 고슴도치가 잘 곳을 찾아 밭을 떠났다… 마른풀 잠자리가 있었다면 머물렀을 텐데.", "warn")
                    self.structs_changed = True
                elif season == "봄" and s.inv[HOG] == 2:
                    s.inv[HOG] = 1
                    self.structs_changed = True
                    if tell:
                        tell.say("밭 귀퉁이 마른풀 더미가 들썩이더니 고슴도치가 부스스 나왔다. 올해도 밭을 지켜 준다.", "good")
        if self.dark < 0.5:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "gsd_visit_day", None) == self.day_no:
                continue
            for s in self.structs.values():
                if s.kind == "밭" and s.owner == p.id and s.inv.get(HOG) == 1 and dist(s.x, s.y, p.x, p.y) <= B["gsd.visit"]:
                    p.gsd_visit_day = self.day_no
                    self.lonely_ease(p, B["gsd.ease"])
                    p.say("고슴도치가 이랑에서 쪼르르 나와 발치에서 킁킁거린다. 마음이 놓인다.", "good")
                    break

    def gsd_view(self, p):
        if p.bot:
            return None
        fields = [s for s in self.structs.values() if s.kind == "밭" and s.owner == p.id and dist(s.x, s.y, p.x, p.y) <= 60]
        fields.sort(key=lambda s: dist(s.x, s.y, p.x, p.y))
        free = next(([s.id, round(s.x, 1), round(s.y, 1)] for s in fields if not s.inv.get(HOG)), None) if p.inv.get(HOG) else None
        bed = None
        if self.season == "가을":
            bed = next(([s.id, round(s.x, 1), round(s.y, 1)] for s in fields if s.inv.get(HOG) == 1 and not s.inv.get(BED)), None)
        find = self.gsd_can_find(p)
        if not (find or free or bed):
            return None
        return {"find": 1 if find else 0, "free": free, "bed": bed, "hay": int(B["gsd.hay"]), "own": 1 if fields else 0}
