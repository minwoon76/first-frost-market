"""눈사람과 눈싸움 (백여든여섯째 장 "눈사람").

- 겨울, 지붕 밖 뭍에서 눈 굴리기(snow_roll, B["nunsaram.roll_time"]초): **눈뭉치** 하나. 겨울이 지나면 녹아 없어진다.
- **눈사람**(눈뭉치 3, 나뭇가지 2, 돌 2, place "snowman"): 마당에 세운다. 겨울이 지나면 녹는다.
  - 늑대는 눈사람을 사람으로 잘못 본다: 우리에서 B["nunsaram.wolf_r"]m 안 눈사람은 B["nunsaram.wolf"] 확률로
    늑대 떼를 물리친다 (wolf.wolf_guarded "눈사람").
  - 곁(B["nunsaram.joy_r"]m)을 지나는 사람은 하루 한 번 피식 웃는다 (기쁨).
- **눈싸움**(snow_throw{pid}): 눈뭉치를 B["nunsaram.throw_r"]m 안 사람에게 던진다. B["nunsaram.hit"] 확률로 맞는다.
  맞은 사람은 조금 차가워지지만(체온 -B["nunsaram.chill"]) 둘 다 깔깔 웃는다. 주민은 마음이 조금 다가온다.
- 기록: snow_rolled, snowmen, snow_throws, snow_hits, snow_hit_by, snowman_wolf.
"""
from ..config import B
from ..terrain import dist, WATER

BALL, MAN = "눈뭉치", "눈사람"


class NunsaramSystem:
    COMMANDS = {
        "snow_roll": ("_cmd_snow_roll", True),
        "snow_throw": ("_cmd_snow_throw", True),
    }

    def _cmd_snow_roll(self, p, msg):
        if self.season != "겨울":
            return p.say("눈이 없다. 겨울을 기다리자.")
        if self.in_shelter(p.x, p.y) or self.cell(p.x, p.y) == WATER:
            return p.say("눈이 쌓인 마당에서 굴리자.")
        self._set_action(p, "snowroll", B["nunsaram.roll_time"], {})

    def _finish_snowroll(self, p, a):
        if self.season != "겨울":
            return
        if p.add(BALL) <= 0:
            return p.say("가방이 꽉 찼다.")
        p.snow_rolled = getattr(p, "snow_rolled", 0) + 1
        p.warmth = max(0.0, p.warmth - 1.0)
        p.out.append({"k": "got", "m": "+눈뭉치", "item": BALL})
        if p.snow_rolled <= 2:
            p.say("뽀드득뽀드득, 눈을 꼭꼭 뭉쳐 굴렸다. 손이 시리다. 셋이면 눈사람, 하나면 눈싸움.", "good")

    def _cmd_snow_throw(self, p, msg):
        if not p.has(BALL):
            return p.say("던질 눈뭉치가 없다. 마당에서 눈을 굴리자.")
        o = self.people.get(msg.get("pid"))
        if not o or o is p or not o.alive or not o.present or dist(o.x, o.y, p.x, p.y) > B["nunsaram.throw_r"]:
            return p.say("눈뭉치를 맞힐 사람이 곁에 없다.")
        p.take(BALL)
        p.snow_throws = getattr(p, "snow_throws", 0) + 1
        p.facing = __import__("math").atan2(o.y - p.y, o.x - p.x)
        if self.rng.random() >= B["nunsaram.hit"]:
            p.say(f"휙! {self.label_for(p, o)}이(가) 고개를 숙여 피했다. 다시!")
            return True
        p.snow_hits = getattr(p, "snow_hits", 0) + 1
        o.snow_hit_by = getattr(o, "snow_hit_by", 0) + 1
        o.warmth = max(0.0, o.warmth - B["nunsaram.chill"])
        for q in (p, o):
            q.joy = max(getattr(q, "joy", 0.0), 90.0)
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        else:
            o.say(f"퍽! {self.label_for(o, p)}이(가) 던진 눈뭉치에 맞았다. 차갑다! 하하, 가만 안 둔다!", "info")
        p.say(f"퍽! 눈뭉치가 {self.label_for(p, o)}의 어깨에 맞았다. 둘 다 깔깔 웃었다. 출근길 지하철에선 한 번도 못 웃었는데.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}에게 눈뭉치를 던졌다.", p.x, p.y)
        return True

    def snowman_near(self, x, y, r):
        return any(s.kind == MAN and dist(s.x, s.y, x, y) <= r for s in self.structs.values())

    def snowman_guard(self, s):
        if self.snowman_near(s.x, s.y, B["nunsaram.wolf_r"]) and self.rng.random() < B["nunsaram.wolf"]:
            o = self.people.get(s.owner)
            if o:
                o.snowman_wolf = getattr(o, "snowman_wolf", 0) + 1
            return True
        return False

    def snowman_check(self, p, name):
        if name == MAN and self.season != "겨울":
            return "눈사람은 겨울에만 세울 수 있다. 녹아 버린다."
        return None

    def snowman_built(self, p, name):
        if name == MAN:
            p.snowmen = getattr(p, "snowmen", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), 100.0)
            p.say("숯 대신 돌로 눈을 박고 나뭇가지 팔을 꽂았다. 어설프지만 웃는 얼굴이다. 멀리서 보면 사람 같다.", "good")

    def _step_nunsaram(self, dt):
        self._nun_acc = getattr(self, "_nun_acc", 0.0) + dt
        if self._nun_acc < 3.0:
            return
        self._nun_acc = 0.0
        if self.season != "겨울":   # 녹는다
            for s in [s for s in self.structs.values() if s.kind == MAN]:
                self._remove_struct(s)
                self.structs_changed = True
            for p in self.people.values():
                if p.inv.get(BALL):
                    p.inv.pop(BALL, None)
                    if not p.bot:
                        p.out.append({"k": "info", "m": "날이 풀려 가방 속 눈뭉치가 녹아 물이 됐다."})
            return
        men = [s for s in self.structs.values() if s.kind == MAN]
        if not men:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or getattr(p, "snowman_smile", None) == self.day_no:
                continue
            if any(dist(s.x, s.y, p.x, p.y) <= B["nunsaram.joy_r"] for s in men):
                p.snowman_smile = self.day_no
                p.joy = max(getattr(p, "joy", 0.0), 60.0)
                p.out.append({"k": "good", "m": "마당의 눈사람이 삐뚤빼뚤 웃고 있다. 피식 웃음이 난다."})
