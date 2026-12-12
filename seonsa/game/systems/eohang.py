"""어항 (사백일흔아홉째 장 "어항").

- **어항**(Struct, place "fishbowl": 유리 2 + 토기 1): 가마에서 녹인 유리로 빚은 둥근 물그릇. 집 곁에 둔다.
- 물 붓기(aq_put{id}, 물 토기 1 → 토기): 물이 B["aq.water"]만큼 찬다. 날마다 B["aq.dirty"]씩 흐려진다 (갈아 주면 다시 맑아진다).
- 물고기 넣기(aq_put{id} 물이 있을 때, 물고기 1): 잡은 물고기 가운데 작은 놈을 살려 넣는다 (B["aq.max"]마리까지).
- 먹이 주기(aq_feed{id}): 지렁이·조·쌀·보리·열매 가운데 하나. 하루 한 번.
  - B["aq.starve"]일 넘게 굶기거나 물이 다 흐려지면 한 마리씩 배를 뒤집는다.
- 물고기가 노니는 어항 곁(B["aq.r"]m):
  - 주인은 하루 한 번 기쁨 B["aq.joy"]초 (마리 수만큼 더 오래). 혼자 사는 외로움도 덜다 (lonely_ease).
  - 지나가던 주민이 하루 한 번 들여다보고 신기해한다 (helped, 하루 B["aq.admire"]명까지).
- 겨울엔 불 곁(B["aq.fire"]m)이 아니면 물이 얼어 물고기가 위험하다 (날마다 B["aq.freeze"] 확률로 한 마리).
- 모니터 속 물고기 화면보호기 대신, 진짜 물고기.
- 기록: aq_built, aq_put_n, aq_feeds, aq_lost, aq_views, aq_admired.
"""
from ..config import B
from ..terrain import dist

BOWL = "어항"
FISH = "물고기"
WATER = "물 토기"
FOODS = ("지렁이", "조", "쌀", "보리", "열매")


class EohangSystem:
    COMMANDS = {"aq_put": ("_cmd_aq_put", True), "aq_feed": ("_cmd_aq_feed", True)}

    def aq_built(self, p, name):
        if name != BOWL:
            return
        p.aq_built = getattr(p, "aq_built", 0) + 1
        if p.aq_built <= 1 and not p.bot:
            p.say("맑은 유리 어항이 생겼다! 물 토기로 물을 붓고, 잡은 물고기 중 작은 놈을 살려 넣자.", "good")

    def _aq_bowl(self, p, sid):
        s = self.structs.get(sid) if sid is not None else None
        if s is None:
            cands = [s for s in self.structs.values() if s.kind == BOWL and dist(s.x, s.y, p.x, p.y) <= B["aq.reach"]]
            s = min(cands, key=lambda s: dist(s.x, s.y, p.x, p.y)) if cands else None
        if not s or s.kind != BOWL or dist(s.x, s.y, p.x, p.y) > B["aq.reach"]:
            return None
        return s

    def _cmd_aq_put(self, p, msg):
        s = self._aq_bowl(p, msg.get("id"))
        if not s:
            return p.say("어항 곁에서 하자.")
        water = s.inv.get("물", 0)
        if water < B["aq.water"] * 0.5 and p.inv.get(WATER):   # 물이 적으면 먼저 물부터
            p.take(WATER)
            p.add("토기", 1)
            s.inv["물"] = B["aq.water"]
            self.structs_changed = True
            p.say("어항에 맑은 물을 찰랑찰랑 부었다." + (" 물고기들이 반겨 꼬리를 친다." if s.inv.get(FISH) else ""), "info")
            return True
        if water <= 0:
            return p.say("어항에 물부터 붓자 (물 토기).")
        if s.inv.get(FISH, 0) >= B["aq.max"]:
            return p.say("어항이 비좁다. 더 넣으면 숨이 막힌다.")
        if not p.inv.get(FISH):
            return p.say("넣을 물고기가 없다. 강에서 낚아 오자." if water >= B["aq.water"] * 0.5 else "물이 흐리다. 물 토기로 갈아 주자.")
        p.take(FISH)
        s.inv[FISH] = s.inv.get(FISH, 0) + 1
        s.inv.setdefault("먹인날", self.day_no)
        self.structs_changed = True
        p.aq_put_n = getattr(p, "aq_put_n", 0) + 1
        p.say(f"물고기를 살며시 어항에 놓아주었다. 파르르 몸을 떨더니 유리벽을 따라 헤엄친다 ({s.inv[FISH]}마리).", "good")
        return True

    def _cmd_aq_feed(self, p, msg):
        s = self._aq_bowl(p, msg.get("id"))
        if not s or not s.inv.get(FISH):
            return p.say("먹이 줄 물고기가 곁에 없다.")
        if s.inv.get("먹인날") == self.day_no and s.inv.get("먹임", 0) > 0:
            return p.say("오늘은 벌써 먹이를 줬다. 너무 주면 물이 흐려진다.")
        f = next((f for f in FOODS if p.inv.get(f)), None)
        if not f:
            return p.say("먹이(지렁이·조·쌀·보리·열매)가 없다.")
        p.take(f)
        s.inv["먹인날"], s.inv["먹임"] = self.day_no, 1
        self.structs_changed = True
        p.aq_feeds = getattr(p, "aq_feeds", 0) + 1
        p.say(f"{f}을(를) 조금 떼어 뿌렸다. 물고기들이 뻐끔뻐끔 다투어 받아먹는다.", "good")
        return True

    def aq_view(self):
        """어항마다 [id, 마리, 물 0~1, 오늘 먹였나] (그림)."""
        return [[s.id, int(s.inv.get(FISH, 0)), round(s.inv.get("물", 0) / max(1.0, B["aq.water"]), 2), 1 if s.inv.get("먹인날") == self.day_no and s.inv.get("먹임") else 0]
                for s in self.structs.values() if s.kind == BOWL]

    def _aq_die(self, s, why):
        s.inv[FISH] = s.inv.get(FISH, 0) - 1
        if s.inv[FISH] <= 0:
            s.inv.pop(FISH, None)
        self.structs_changed = True
        o = self.people.get(s.owner)
        if o:
            o.aq_lost = getattr(o, "aq_lost", 0) + 1
            if o.active and not o.bot:
                o.say(f"어항의 물고기 한 마리가 배를 뒤집었다. {why}", "warn")

    def _step_eohang(self, dt):
        self._aq_acc = getattr(self, "_aq_acc", 0.0) + dt
        if self._aq_acc < 2.0:
            return
        self._aq_acc = 0.0
        day = self.day_no
        for s in [s for s in self.structs.values() if s.kind == BOWL]:
            if s.inv.get("흐린날") != day and "흐린날" not in s.inv:   # 처음 본 날은 세기만
                s.inv["흐린날"] = day
            elif s.inv.get("흐린날") != day:   # 하루 한 번: 물 흐려짐·굶음·얼음
                s.inv["흐린날"] = day
                if s.inv.get("물", 0) > 0:
                    s.inv["물"] = max(0.0, s.inv["물"] - B["aq.dirty"])
                    self.structs_changed = True
                if s.inv.get("먹인날") != day:
                    s.inv["먹임"] = 0
                if s.inv.get(FISH):
                    if s.inv.get("물", 0) <= 0:
                        self._aq_die(s, "물이 흐려 숨을 못 쉬었다. 물을 자주 갈아 주자.")
                    elif day - s.inv.get("먹인날", day) > B["aq.starve"]:
                        self._aq_die(s, "며칠이나 굶었다. 날마다 먹이를 주자.")
                    elif self.season == "겨울" and not self.fire_at(s.x, s.y, B["aq.fire"]) and self.rng.random() < B["aq.freeze"]:
                        self._aq_die(s, "밤새 어항 물이 살얼음이 끼었다. 겨울엔 불 곁에 두자.")
            n = s.inv.get(FISH, 0)
            if not n:
                continue
            o = self.people.get(s.owner)
            for q in self.people.values():
                if not q.alive or not q.present or dist(q.x, q.y, s.x, s.y) > B["aq.r"]:
                    continue
                if q is o and not q.bot:
                    if getattr(q, "_aq_view_day", None) != day:
                        q._aq_view_day = day
                        q.aq_views = getattr(q, "aq_views", 0) + 1
                        q.joy = max(getattr(q, "joy", 0.0), B["aq.joy"] * (1 + 0.3 * (n - 1)))
                        self.lonely_ease(q, B["aq.lonely"])
                        q.say("어항 속 물고기가 유리벽에 코를 대고 나를 본다. 물방울 하나, 지느러미 한 번. 멍하니 보고 있게 된다.", "good")
                elif q.bot and o and q is not o:
                    key = f"{s.id}:{day}"
                    if getattr(q, "_aq_seen", None) == key:
                        continue
                    if sum(1 for b in self.people.values() if b.bot and getattr(b, "_aq_seen", None) == key) >= B["aq.admire"]:
                        continue
                    q._aq_seen = key
                    q.bot.helped[o.id] = q.bot.helped.get(o.id, 0) + 1
                    o.aq_admired = getattr(o, "aq_admired", 0) + 1
                    if o.active and not o.bot and dist(o.x, o.y, s.x, s.y) <= 30:
                        o.say(f"{q.name}이(가) 어항에 얼굴을 바싹 대고 들여다본다. \"물고기가 유리 속에서 헤엄치네! 이런 건 처음 봐요.\"", "info")
