"""해바라기 (사백일흔여덟째 장 "해바라기").

- **해바라기씨**: 봄·여름 풀을 뜯다 B["sfl.find"] 확률로 풀숲에 떨어진 씨를 줍는다 (사람만, 처음 몇 번).
- 씨 심기(쓰기 "해바라기씨"): 봄·여름, 마른 땅에 한 알 심는다 (곁 B["sfl.gap"]m 안엔 하나만, 한 사람 B["sfl.max"]포기).
- 겨울이 아니면 B["sfl.grow_days"]일에 걸쳐 키가 자란다. 다 자라면 꽃이 핀다:
  - 낮엔 해를 따라 고개를 돌린다 (아침엔 동쪽, 저녁엔 서쪽, 밤엔 동쪽을 보고 해를 기다린다 — 그림).
  - 핀 해바라기 곁(B["sfl.r"]m)을 지나면 하루 한 번 기쁨 B["sfl.joy"]초 (누구 것이든).
- 핀 지 B["sfl.ripe_days"]일이 지나거나 가을이 오면 고개를 숙이고 씨가 여문다 (B["sfl.yield"]알).
  여문 해바라기는 곁에 사람도 허수아비도 없으면 참새가 B["sfl.peck"] 확률로 씨를 한 알씩 쪼아 간다.
- 씨 거두기(sfl_take{id}): 곁(B["sfl.reach"]m)에서 여문 꽃송이를 꺾는다. 씨는 다시 심거나, 불에 볶아(볶은 해바라기씨) 까먹는다.
- 겨울이 오면 거두지 않은 해바라기는 말라 쓰러진다.
- 지하철 역 화단 대신, 내 키보다 큰 꽃.
- 기록: sfl_found, sfl_planted, sfl_bloomed, sfl_seeds, sfl_lost, sfl_views.
"""
from ..config import B
from ..terrain import DAY_LEN, dist

SEED = "해바라기씨"


class HaebaragiSystem:
    COMMANDS = {"sfl_take": ("_cmd_sfl_take", True)}

    def _suns(self):
        if not hasattr(self, "suns") or self.suns is None:
            self.suns = {}
        return self.suns

    def sfl_find(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season not in ("봄", "여름"):
            return False
        if getattr(p, "sfl_found", 0) >= B["sfl.find_max"] or p.inv.get(SEED):
            return False
        if self.rng.random() >= B["sfl.find"]:
            return False
        got = p.add(SEED, 2)
        if got <= 0:
            return False
        p.sfl_found = getattr(p, "sfl_found", 0) + 1
        p.out.append({"k": "got", "m": f"+{SEED} {got}", "item": SEED})
        if p.sfl_found <= 1:
            p.say("풀숲에서 줄무늬 씨앗을 주웠다. 해바라기씨다! 봄·여름에 마른 땅에 심으면 내 키보다 크게 자란다.", "good")
        return True

    def sfl_plant(self, p):
        if self.season not in ("봄", "여름"):
            return p.say("해바라기는 봄·여름에 심어야 가을 전에 핀다. 씨는 아껴 두자.")
        if self.cell(p.x, p.y) == "w":
            return p.say("물속엔 심을 수 없다.")
        suns = self._suns()
        if any(dist(s["x"], s["y"], p.x, p.y) < B["sfl.gap"] for s in suns.values()):
            return p.say("곁에 해바라기가 있다. 한 걸음 떨어져 심자.")
        if sum(1 for s in suns.values() if s["owner"] == p.id) >= B["sfl.max"]:
            return p.say("해바라기를 이미 넉넉히 심었다.")
        if not p.take(SEED):
            return
        sid = str(self.nid())
        suns[sid] = {"x": round(p.x + 0.5, 2), "y": round(p.y + 0.2, 2), "owner": p.id, "g": 0.0, "b": 0.0, "seeds": 0, "st": 0}
        p.sfl_planted = getattr(p, "sfl_planted", 0) + 1
        p.say("해바라기씨 한 알을 손가락으로 쿡 찔러 묻었다. 며칠이면 싹이 올라와 쑥쑥 자란다.", "good")
        return True

    def _cmd_sfl_take(self, p, msg):
        suns = self._suns()
        sid = str(msg.get("id", ""))
        s = suns.get(sid)
        if s is None:
            near = [(k, v) for k, v in suns.items() if dist(v["x"], v["y"], p.x, p.y) <= B["sfl.reach"] and v["st"] == 2]
            if near:
                sid, s = min(near, key=lambda kv: dist(kv[1]["x"], kv[1]["y"], p.x, p.y))
        if not s or dist(s["x"], s["y"], p.x, p.y) > B["sfl.reach"]:
            return p.say("해바라기 곁에서 거두자.")
        if s["st"] != 2:
            return p.say("아직 씨가 덜 여물었다. 꽃이 고개를 푹 숙이면 거두자.")
        n = int(s["seeds"])
        del suns[sid]
        got = p.add(SEED, n) if n > 0 else 0
        p.sfl_seeds = getattr(p, "sfl_seeds", 0) + got
        if got:
            p.out.append({"k": "got", "m": f"+{SEED} {got}", "item": SEED})
        p.say(f"고개 숙인 해바라기를 꺾어 씨를 털었다. 줄무늬 씨가 {got}알! 내년에 심고, 남으면 불에 볶아 까먹자." if got else "참새가 씨를 다 쪼아 갔다. 빈 꽃송이만 남았다.", "good" if got else "warn")
        return True

    def sfl_view(self):
        """해바라기마다 [id, x, y, 자람 0~1, 0 자람/1 핌/2 여묾, 씨] (그림)."""
        return [[k, s["x"], s["y"], round(s["g"], 2), s["st"], int(s["seeds"])] for k, s in self._suns().items()]

    def _step_haebaragi(self, dt):
        self._sfl_acc = getattr(self, "_sfl_acc", 0.0) + dt
        if self._sfl_acc < 2.0:
            return
        step, self._sfl_acc = self._sfl_acc, 0.0
        suns = self._suns()
        if not suns:
            return
        day = self.day_no
        for sid, s in list(suns.items()):
            o = self.people.get(s["owner"])
            if self.season == "겨울":   # 말라 쓰러진다
                del suns[sid]
                if o and o.active and not o.bot and s["st"] >= 1:
                    o.sfl_lost = getattr(o, "sfl_lost", 0) + 1
                    o.say("찬 바람에 거두지 못한 해바라기가 말라 쓰러졌다.", "warn")
                continue
            if s["st"] == 0:
                s["g"] = min(1.0, s["g"] + step / (B["sfl.grow_days"] * DAY_LEN))
                if s["g"] >= 1.0:
                    s["st"] = 1
                    if o:
                        o.sfl_bloomed = getattr(o, "sfl_bloomed", 0) + 1
                        if o.active and not o.bot:
                            o.say("내 키보다 큰 해바라기가 노랗게 피었다! 해를 따라 고개를 돌린다.", "good")
            elif s["st"] == 1:
                s["b"] += step / DAY_LEN
                if s["b"] >= B["sfl.ripe_days"] or self.season == "가을":
                    s["st"], s["seeds"] = 2, int(B["sfl.yield"])
                    if o and o.active and not o.bot and dist(o.x, o.y, s["x"], s["y"]) <= 60:
                        o.say("해바라기가 고개를 푹 숙였다. 씨가 여물었다! 참새가 오기 전에 거두자.", "info")
            elif s["seeds"] > 0:   # 여문 씨: 참새
                guard = any(q.alive and q.present and dist(q.x, q.y, s["x"], s["y"]) <= B["sfl.guard"] for q in self.people.values())
                if not guard and not self.scarecrow_near(s["x"], s["y"]) and not self.is_night() and self.rng.random() < B["sfl.peck"] * step / 30.0:
                    s["seeds"] -= 1
            if s["st"] == 1:   # 핀 꽃 곁: 하루 한 번 기쁨
                for q in self.people.values():
                    if q.bot or not q.alive or not q.present or dist(q.x, q.y, s["x"], s["y"]) > B["sfl.r"]:
                        continue
                    if getattr(q, "_sfl_day", None) == day:
                        continue
                    q._sfl_day = day
                    q.sfl_views = getattr(q, "sfl_views", 0) + 1
                    q.joy = max(getattr(q, "joy", 0.0), B["sfl.joy"])
                    q.say("해바라기가 해를 향해 활짝 웃고 있다. 나도 모르게 고개를 들어 해를 본다.", "good")
