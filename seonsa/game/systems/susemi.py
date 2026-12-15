"""수세미 (팔백스물한째 장 "수세미").

- **수세미씨**: 봄·여름 풀을 뜯다 가끔 줍는다 (sse_find, gathering). 마른 수세미를 만들 때도 씨가 나온다.
- 심기(items._use "수세미씨" → sse_plant): 봄·여름, 내 집 곁(B["sse.home"]m)에서만. 덩굴이 집 벽을 타고 오른다.
  한 사람에 한 덩굴 (p.sse = {x, y, home, g, w, n, d}).
- 물 주기(sse_water): 물 토기. 비 오는 날은 저절로 물을 먹는다.
  · 아침마다, 어제 물을 먹었으면 한 마디(g) 자란다 (겨울 빼고). g ≥ B["sse.flower"]면 노란 꽃, 그 뒤 자랄 때마다 열매(n) 하나 (B["sse.max"]개까지).
  · 겨울이 오면 덩굴이 서리에 말라 죽는다 (딴 수세미는 남는다).
- 따기(sse_pick): 여름엔 **풋수세미**(나물처럼 볶아 먹는다), 가을엔 **늙은 수세미**.
  늙은 수세미 → 껍질을 벗기고 씨를 털면 그물 같은 **수세미** (레시피, 씨 둘이 돌아온다).
- 수세미(items._use → sse_scrub): 물가·우물·물 토기 곁에서 몸을 박박 문지른다.
  clean_until 이 B["sse.clean"]초 (비누 없이도), 검댕 지워지고 이 B["sse.lice"] 준다. B["sse.wear"]번 쓰면 닳는다.
- 기록: sse_found, sse_planted, sse_grown, sse_picked, sse_scrubs, sse_lost.
"""
from ..config import B
from ..terrain import dist

SEED = "수세미씨"
YOUNG = "풋수세미"
OLD = "늙은 수세미"
SCRUB = "수세미"
WATER = "물 토기"


class SusemiSystem:
    COMMANDS = {"sse_water": ("_cmd_sse_water", True), "sse_pick": ("_cmd_sse_pick", True)}

    def sse_find(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season not in ("봄", "여름"):
            return False
        if getattr(p, "sse", None) or p.inv.get(SEED) or getattr(p, "sse_found", 0) >= B["sse.find_max"]:
            return False
        if self.rng.random() >= B["sse.find"]:
            return False
        got = p.add(SEED, 2)
        if got <= 0:
            return False
        p.sse_found = getattr(p, "sse_found", 0) + 1
        p.out.append({"k": "got", "m": f"+{SEED} {got}", "item": SEED})
        if p.sse_found <= 1:
            p.say("풀숲에서 납작한 까만 씨앗을 주웠다. 수세미씨다! 집 곁에 심으면 덩굴이 벽을 타고 오른다.", "good")
        return True

    def _sse_near(self, p):
        v = getattr(p, "sse", None)
        if v and dist(v["x"], v["y"], p.x, p.y) <= B["sse.reach"]:
            return v
        return None

    def sse_plant(self, p):
        if self.season not in ("봄", "여름"):
            return p.say("수세미는 봄·여름에 심어야 가을 전에 열린다. 씨는 아껴 두자.")
        if getattr(p, "sse", None):
            return p.say("수세미 덩굴은 이미 집 곁에 하나 있다. 그걸 돌보자.")
        home = self.ng_home(p)
        if not home or dist(home.x, home.y, p.x, p.y) > B["sse.home"]:
            return p.say("수세미 덩굴은 타고 오를 벽이 있어야 한다. 내 집 곁에서 심자.")
        p.take(SEED)
        p.sse = {"x": round(home.x + 1.7, 2), "y": round(home.y + 0.5, 2), "home": home.id, "g": 0, "w": self.day_no, "n": 0, "d": self.day_no}
        p.sse_planted = getattr(p, "sse_planted", 0) + 1
        p.say("집 벽 밑에 수세미씨를 꾹 눌러 심었다. 물을 주면 아침마다 한 마디씩 벽을 타고 오른다.", "good")
        return True

    def _cmd_sse_water(self, p, msg):
        v = self._sse_near(p)
        if not v:
            return p.say("물 줄 수세미 덩굴이 곁에 없다.") or True
        if v["w"] == self.day_no:
            return p.say("오늘은 벌써 물을 줬다. 잎이 촉촉하다.") or True
        if not p.inv.get(WATER):
            return p.say("물 토기가 있어야 물을 준다. 강물을 길어 오자.", "warn") or True
        p.take(WATER)
        p.add("토기", 1)
        v["w"] = self.day_no
        p.say("수세미 덩굴 밑동에 물을 흠뻑 줬다. 넓은 잎이 기지개를 켠다.", "info")
        return True

    def _cmd_sse_pick(self, p, msg):
        v = self._sse_near(p)
        if not v or v["n"] <= 0:
            return p.say("딸 만한 수세미가 아직 없다.") or True
        item = OLD if self.season == "가을" else YOUNG
        got = p.add(item, 1)
        if got <= 0:
            return p.say("가방이 꽉 찼다.", "warn") or True
        v["n"] -= 1
        p.sse_picked = getattr(p, "sse_picked", 0) + 1
        p.out.append({"k": "got", "m": f"+{item} {got}", "item": item})
        if item == OLD:
            p.say("누렇게 늙어 가벼운 수세미를 똑 땄다. 껍질을 벗기고 씨를 털면 그물 같은 속이 나온다.", "good")
        else:
            p.say("길쭉한 풋수세미를 똑 땄다. 어릴 때 따면 볶아 먹는다. 가을까지 두면 늙어서 수세미가 된다.", "good")
        return True

    def sse_scrub(self, p):
        w = self.wash_water(p)   # 비누 (soap.py)
        if not w:
            return p.say("물가나 우물 곁, 아니면 물 토기가 있어야 문지른다.")
        if getattr(p, "clean_until", 0.0) - self.t > B["sse.clean"] * 0.5:
            return p.say("벌써 뽀득뽀득 깨끗하다. 너무 문지르면 살갗이 벗겨진다.")
        p.clean_until = max(getattr(p, "clean_until", 0.0), self.t + B["sse.clean"])
        sooty = getattr(p, "soot_until", 0.0) > self.t
        p.soot_until = 0.0
        if getattr(p, "lice", 0) > 0:
            p.lice = max(0.0, p.lice - B["sse.lice"])
        p.sse_scrubs = getattr(p, "sse_scrubs", 0) + 1
        p.sse_wear = getattr(p, "sse_wear", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["mood.joy_secs"])
        msg = f"{w}을 끼얹고 수세미로 팔다리를 박박 문질렀다. 때가 국수처럼 밀려 나온다! 개운하다."
        if sooty:
            msg += " 얼굴 검댕도 말끔히 지웠다."
        if p.sse_wear >= B["sse.wear"]:
            p.take(SCRUB)
            p.sse_wear = 0
            msg += " 수세미가 다 닳아 헤졌다."
        p.say(msg, "good")
        return True

    def _step_susemi(self, dt):
        self._sse_acc = getattr(self, "_sse_acc", 0.0) + dt
        if self._sse_acc < 5.0:
            return
        self._sse_acc = 0.0
        day = self.day_no
        wet = self.weather in ("rain", "storm")
        for p in self.people.values():
            v = getattr(p, "sse", None)
            if not v:
                continue
            if wet:
                v["w"] = day
            if v["d"] == day:
                continue
            v["d"] = day
            if self.season == "겨울" or not p.alive or v.get("home") not in self.structs:
                p.sse = None
                p.sse_lost = getattr(p, "sse_lost", 0) + 1
                if p.active and not p.bot:
                    p.say("수세미 덩굴이 서리를 맞아 누렇게 말라 버렸다. 봄에 다시 심자." if self.season == "겨울" else "수세미 덩굴이 타고 오를 벽을 잃고 쓰러졌다.", "info")
                continue
            if v["w"] < day - 1:
                continue
            v["g"] += 1
            p.sse_grown = getattr(p, "sse_grown", 0) + 1
            if v["g"] > B["sse.flower"] and v["n"] < B["sse.max"]:
                v["n"] += 1
            if p.active and not p.bot:
                if v["g"] == B["sse.flower"]:
                    p.say("수세미 덩굴이 지붕까지 타고 올라 노란 꽃을 활짝 피웠다! 벌이 붕붕 모여든다.", "good")
                elif v["g"] == B["sse.flower"] + 1:
                    p.say("수세미꽃 진 자리에 길쭉한 열매가 대롱대롱 달렸다.", "good")

    def sse_view(self, p):
        """[덩굴 x, y, 마디, 열매, 오늘 물 줬나, 가을인가, 문지른 번] — 덩굴 없으면 x·y 는 None."""
        v = getattr(p, "sse", None)
        if not v and not p.has(SCRUB) and not getattr(p, "sse_scrubs", 0):
            return None
        autumn = 1 if self.season == "가을" else 0
        if not v:
            return [None, None, 0, 0, 0, autumn, getattr(p, "sse_scrubs", 0)]
        return [v["x"], v["y"], v["g"], v["n"], 1 if v["w"] == self.day_no else 0, autumn, getattr(p, "sse_scrubs", 0)]
