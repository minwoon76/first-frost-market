"""수박 (팔백서른넷째 장 "수박").

- **수박씨**: 여름 풀을 뜯다 가끔 줍는다 (sbk_find, gathering). 잘 익은 수박을 먹으면 씨가 나온다.
- 심기(items._use "수박씨" → sbk_plant): 봄·여름, 내 집 곁(B["sbk.home"]m) 양지바른 땅. 한 사람에 한 덩굴 (p.sbk).
- 물 주기(sbk_water): 물 토기. 비 오는 날은 저절로. 물 먹은 날 아침마다 덩굴이 자라고(g),
  g ≥ B["sbk.fruit"]면 수박이 하나 달린다. 그 뒤 물 먹은 아침마다 하루씩 익는다(r).
  · r == B["sbk.ripe"] ~ B["sbk.over"]-1: 잘 익음. r ≥ B["sbk.over"]: 너무 익어 쩍 갈라진다 (잃고 새 수박이 달린다).
  · 겉으로는 다 자란 수박이 덜 익은지 익은지 모른다 → **두드려 보기**(sbk_knock): 덜 익으면 "딱딱", 익으면 "통통!",
    너무 익으면 "퍽퍽". 두드릴수록 귀가 밝아진다 (sbk_ear, 셋 넘으면 얼마나 남았는지도 들린다).
- 따기(sbk_pick): 익었으면 **수박**, 아니면 **덜 익은 수박** (밍밍하다). 익은 수박을 먹으면 씨 둘.
- 강물·우물 곁에서 수박 쓰기(items._use "수박") → 찬물에 담갔다 건져 **시원한 수박** (더 시원하고 더 기쁘다).
- 쪼개 나누기(sbk_share): 수박·시원한 수박을 들고 곁(B["sbk.share_r"]m)에 이웃이 있으면 쩍 쪼개 둘레 모두와 나눈다:
  모두 배 B["sbk.share_food"], 기쁨, 주민은 정 +1.
- 겨울이 오면 덩굴이 말라 죽는다.
- 기록: sbk_found, sbk_planted, sbk_knocks, sbk_ripe(익은 것 딴 수), sbk_raw(덜 익은 것 딴 수), sbk_split, sbk_cooled, sbk_shared.
"""
import random

from ..config import B
from ..terrain import dist, WATER as WCELL

SEED = "수박씨"
MELON = "수박"
COOL = "시원한 수박"
RAW = "덜 익은 수박"
WATER = "물 토기"


class SubakSystem:
    COMMANDS = {"sbk_water": ("_cmd_sbk_water", True), "sbk_knock": ("_cmd_sbk_knock", True), "sbk_pick": ("_cmd_sbk_pick", True),
                "sbk_share": ("_cmd_sbk_share", True)}

    def _sbk_rng(self):
        r = getattr(self, "_sbk_r", None)
        if r is None:
            r = self._sbk_r = random.Random(31)
        return r

    def sbk_find(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season != "여름":
            return False
        if getattr(p, "sbk", None) or p.inv.get(SEED) or getattr(p, "sbk_found", 0) >= B["sbk.find_max"]:
            return False
        if self._sbk_rng().random() >= B["sbk.find"]:
            return False
        got = p.add(SEED, 3)
        if got <= 0:
            return False
        p.sbk_found = getattr(p, "sbk_found", 0) + 1
        p.out.append({"k": "got", "m": f"+{SEED} {got}", "item": SEED})
        if p.sbk_found <= 1:
            p.say("풀숲에 누가 먹고 뱉었는지 까만 씨가 흩어져 있다. 수박씨다! 집 곁 양지에 심어 보자.", "good")
        return True

    def _sbk_near(self, p):
        v = getattr(p, "sbk", None)
        if v and dist(v["x"], v["y"], p.x, p.y) <= B["sbk.reach"]:
            return v
        return None

    def sbk_plant(self, p):
        if self.season not in ("봄", "여름"):
            return p.say("수박은 봄·여름에 심어야 볕을 받아 익는다. 씨는 아껴 두자.")
        if getattr(p, "sbk", None):
            return p.say("수박 덩굴은 벌써 하나 있다. 그걸 돌보자.")
        home = self.ng_home(p)
        if not home or dist(home.x, home.y, p.x, p.y) > B["sbk.home"]:
            return p.say("수박은 늘 들여다봐야 한다. 내 집 곁 양지에 심자.")
        p.take(SEED)
        p.sbk = {"x": round(home.x - 2.2, 2), "y": round(home.y + 2.0, 2), "home": home.id, "g": 0, "r": -1, "w": self.day_no, "d": self.day_no, "k": 0}
        p.sbk_planted = getattr(p, "sbk_planted", 0) + 1
        p.say("집 곁 볕 잘 드는 땅에 수박씨를 심었다. 물을 주면 아침마다 덩굴이 뻗는다.", "good")
        return True

    def _cmd_sbk_water(self, p, msg):
        v = self._sbk_near(p)
        if not v:
            return p.say("물 줄 수박 덩굴이 곁에 없다.") or True
        if v["w"] == self.day_no:
            return p.say("오늘은 벌써 물을 줬다.") or True
        if not p.inv.get(WATER):
            return p.say("물 토기가 있어야 물을 준다. 강물을 길어 오자.", "warn") or True
        p.take(WATER)
        p.add("토기", 1)
        v["w"] = self.day_no
        p.say("수박 덩굴 밑동에 물을 듬뿍 줬다. 수박은 물을 먹고 단다.", "info")
        return True

    def _cmd_sbk_knock(self, p, msg):
        v = self._sbk_near(p)
        if not v or v["r"] < 0:
            return p.say("두드려 볼 수박이 아직 없다.") or True
        if v.get("kd") == self.day_no and v.get("k"):
            return p.say("오늘은 벌써 두드려 봤다. 내일 또 들어 보자.") or True
        p.sbk_knocks = getattr(p, "sbk_knocks", 0) + 1
        ear = p.sbk_knocks >= 3
        r, ripe, over = v["r"], int(B["sbk.ripe"]), int(B["sbk.over"])
        v["kd"] = self.day_no
        if r < ripe:
            v["k"] = 1
            left = ripe - r
            p.say("똑똑— 딱딱, 맑고 높은 소리. 아직 덜 익었다." + (f" {left}날쯤 더 두면 되겠다." if ear else ""), "info")
        elif r < over:
            v["k"] = 2
            p.say("통통! 속이 꽉 찬 묵직한 소리. 잘 익었다! 지금 따자." + (" 하루 이틀 넘기면 터진다." if ear else ""), "good")
        else:
            v["k"] = 3
            p.say("퍽퍽, 둔한 소리. 너무 익었다. 얼른 따자.", "warn")
        return True

    def _cmd_sbk_pick(self, p, msg):
        v = self._sbk_near(p)
        if not v or v["r"] < 0:
            return p.say("딸 수박이 없다.") or True
        ripe = v["r"] >= B["sbk.ripe"]
        item = MELON if ripe else RAW
        got = p.add(item, 1)
        if got <= 0:
            return p.say("가방이 꽉 찼다.", "warn") or True
        v["r"], v["k"] = -1, 0
        v["g"] = max(0, int(B["sbk.fruit"]) - int(B["sbk.again"]))
        p.out.append({"k": "got", "m": f"+{item} {got}", "item": item})
        if ripe:
            p.sbk_ripe = getattr(p, "sbk_ripe", 0) + 1
            p.say("덩굴에서 묵직한 수박을 똑 땄다! 찬물에 담갔다 먹으면 더 시원하다. 이웃과 쪼개 나눠 먹자.", "good")
        else:
            p.sbk_raw = getattr(p, "sbk_raw", 0) + 1
            p.say("수박을 땄는데... 들어 보니 가볍다. 덜 익은 것 같다. 다음엔 두드려 보고 따자.", "info")
        return True

    def _sbk_cold_water(self, p):
        r = 2.5
        for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
            if self.cell(p.x + dx, p.y + dy) == WCELL:
                return "냇물"
        for s in self.structs.values():
            if s.kind == "우물" and dist(s.x, s.y, p.x, p.y) < 4:
                return "우물"
        return None

    def sbk_use(self, p):
        """items._use "수박": 찬물 곁이면 담가 시원하게, 아니면 먹는다 (False 를 돌려주면 먹기로)."""
        w = self._sbk_cold_water(p)
        if not w:
            return False
        p.take(MELON)
        p.add(COOL, 1)
        p.sbk_cooled = getattr(p, "sbk_cooled", 0) + 1
        p.say(f"수박을 {w}에 동동 띄워 두었다가 건졌다. 겉이 차갑게 이슬이 맺혔다. 시원한 수박!", "good")
        return True

    def sbk_ate(self, p, item):
        """items._eat: 익은 수박을 먹으면 씨."""
        if item in (MELON, COOL) and self._sbk_rng().random() < B["sbk.seed"]:
            p.add(SEED, 2)

    def _sbk_neighbors(self, p):
        return [o for o in self.people.values() if o is not p and o.alive and not o.downed and not getattr(o, "waiting_train", False)
                and (o.bot or o.active) and dist(o.x, o.y, p.x, p.y) <= B["sbk.share_r"]]

    def _cmd_sbk_share(self, p, msg):
        item = COOL if p.inv.get(COOL) else MELON if p.inv.get(MELON) else None
        if not item:
            return p.say("나눌 수박이 없다.") or True
        near = self._sbk_neighbors(p)
        if not near:
            return p.say("곁에 같이 먹을 이웃이 없다.") or True
        p.take(item)
        food = B["sbk.share_food"] * (1.3 if item == COOL else 1.0)
        joy = B["sbk.joy"] * (1.5 if item == COOL else 1.0)
        for q in [p] + near:
            q.hunger = min(100.0, q.hunger + food)
            q.joy = max(getattr(q, "joy", 0.0), joy)
            if item == COOL and hasattr(q, "heat"):
                q.heat = max(0.0, getattr(q, "heat", 0.0) - B["sbk.cool"])
            if q is not p:
                if q.bot:
                    q.bot.helped[p.id] = q.bot.helped.get(p.id, 0) + 1
                else:
                    q.say(f"{self.label_for(q, p)}이(가) 수박을 쩍 쪼개 한 조각 건넸다. {'이가 시리게 ' if item == COOL else ''}달다!", "good")
        p.sbk_shared = getattr(p, "sbk_shared", 0) + 1
        if self._sbk_rng().random() < B["sbk.seed"]:
            p.add(SEED, 2)
        names = ", ".join(self.label_for(p, q) for q in near[:3])
        p.say(f"{item}을 쩍 쪼갰다! 빨간 속이 드러나자 {names}이(가) 우르르 모여 한 조각씩 들고 씨를 퉤퉤 뱉는다.", "good")
        return True

    def _step_subak(self, dt):
        self._sbk_acc = getattr(self, "_sbk_acc", 0.0) + dt
        if self._sbk_acc < 5.0:
            return
        self._sbk_acc = 0.0
        day = self.day_no
        wet = self.weather in ("rain", "storm")
        for p in self.people.values():
            v = getattr(p, "sbk", None)
            if not v:
                continue
            if wet:
                v["w"] = day
            if v["d"] == day:
                continue
            v["d"] = day
            if self.season == "겨울" or not p.alive or v.get("home") not in self.structs:
                p.sbk = None
                if p.active and not p.bot:
                    p.say("수박 덩굴이 서리를 맞아 시들었다. 내년 여름에 다시 심자." if self.season == "겨울" else "수박 덩굴을 돌볼 집이 없어졌다.", "info")
                continue
            if v["w"] < day - 1:
                continue
            if v["r"] >= 0:
                v["r"] += 1
                if v["r"] >= B["sbk.over"] + 1:
                    v["r"], v["k"] = -1, 0
                    v["g"] = max(0, int(B["sbk.fruit"]) - int(B["sbk.again"]))
                    p.sbk_split = getattr(p, "sbk_split", 0) + 1
                    if p.active and not p.bot:
                        p.say("밤새 수박이 너무 익어 쩍 갈라졌다. 개미가 새까맣게 꼬였다. 아깝다... 두드려 보고 제때 따자.", "warn")
                continue
            v["g"] += 1
            if v["g"] >= B["sbk.fruit"]:
                v["r"], v["k"] = 0, 0
                if p.active and not p.bot:
                    p.say("수박 덩굴 노란 꽃 진 자리에 동그란 아기 수박이 달렸다! 물을 주면 날마다 굵어진다.", "good")

    def sbk_view(self, p):
        """[x, y, 덩굴 마디, 수박 크기(-1 없음, 0~1), 오늘 물 줬나, 두드린 소리(0 모름·1 덜·2 익음·3 너무), 오늘 두드렸나, 들고 있는 수박 나눌 이웃 있나]"""
        v = getattr(p, "sbk", None)
        has = p.inv.get(MELON) or p.inv.get(COOL)
        share = 1 if has and self._sbk_neighbors(p) else 0
        if not v:
            return [None, None, 0, -1, 0, 0, 0, share] if has else None
        size = -1 if v["r"] < 0 else round(min(1.0, (v["r"] + 1) / (B["sbk.ripe"] + 1)), 2)
        return [v["x"], v["y"], v["g"], size, 1 if v["w"] == self.day_no else 0, v.get("k", 0), 1 if v.get("kd") == self.day_no else 0, share]
