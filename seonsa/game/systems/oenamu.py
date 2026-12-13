"""외나무다리 (오백여든넷째 장 "외나무다리").

- 폭포 아래 강폭이 가장 좁은 목(ONB_Y)에 큰비에 쓰러진 통나무 하나가 이쪽 둑에서 저쪽 둑까지 걸쳐 있다.
  처음 B["onb.see"]m 안에 오면 알아본다. 물을 건너지 않고 강을 넘는 지름길이다.
- 외나무다리 건너기 (onb_cross, 어느 쪽 끝이든 B["onb.r"]m 안): 팔을 벌리고 한 발 한 발 —
  건널 확률 = B["onb.base"] + 건넌 번 × B["onb.skill"](많아야 B["onb.skill_max"]) + 지팡이 B["onb.stick"]
  − 짐이 가방 B["onb.heavy"] 넘게 찼으면 B["onb.load"] − 비·눈 B["onb.wet"] − 어둠 B["onb.dark"] − 겨울 B["onb.ice"].
  · 건너면 맞은편 둑으로 (처음이면 마을 이야기에 남는다).
  · 미끄러지면 풍덩! 헤엄쳐 떠난 둑으로 돌아온다: 체온 -B["onb.chill"], 체력 -B["onb.hurt"],
    B["onb.drop"] 확률로 두 개 넘게 든 것 하나가 떠내려간다. 곁(B["onb.see"]m)의 아는 주민은 배를 잡고 웃는다 (외로움 -B["onb.laugh"]).
- 강이 꽁꽁 얼었으면 통나무 대신 얼음 위로 걸어가면 된다 (그래도 건널 수는 있다).
- 기록: onb_seen, onb_crosses, onb_falls.
"""
from ..config import B
from ..terrain import dist, river_w, river_x

ONB_Y = 410.0


class OenamuSystem:
    COMMANDS = {"onb_cross": ("_cmd_onb_cross", True)}

    def onb_ends(self):
        x, hw = river_x(ONB_Y), river_w(ONB_Y) / 2 + 1.5
        return (round(x - hw, 1), ONB_Y), (round(x + hw, 1), ONB_Y)

    def _onb_side(self, p):
        a, b = self.onb_ends()
        da, db = dist(a[0], a[1], p.x, p.y), dist(b[0], b[1], p.x, p.y)
        if min(da, db) > B["onb.r"]:
            return 0
        return 1 if da <= db else 2

    def onb_chance(self, p):
        c = B["onb.base"] + min(B["onb.skill_max"], getattr(p, "onb_crosses", 0) * B["onb.skill"])
        if p.inv.get("지팡이", 0):
            c += B["onb.stick"]
        if p.count() > p.inv_cap() * B["onb.heavy"]:
            c -= B["onb.load"]
        if self.weather in ("rain", "storm", "snow"):
            c -= B["onb.wet"]
        if self.dark >= 0.5:
            c -= B["onb.dark"]
        if self.season == "겨울":
            c -= B["onb.ice"]
        return max(0.05, min(0.98, c))

    def _cmd_onb_cross(self, p, msg):
        side = self._onb_side(p)
        if not side:
            return p.say("외나무다리 끝으로 가야 건넌다.") or True
        a, b = self.onb_ends()
        there = b if side == 1 else a
        if getattr(self, "river_frozen", False):
            p.x, p.y = there
            p.onb_crosses = getattr(p, "onb_crosses", 0) + 1
            return p.say("강이 꽁꽁 얼었다. 통나무 옆 얼음 위로 미끄럼 타듯 건넜다.", "good") or True
        if self.rng.random() < self.onb_chance(p):
            p.x, p.y = there
            p.onb_crosses = getattr(p, "onb_crosses", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["onb.joy"])
            if p.onb_crosses == 1:
                self.chr_add(f"{p.name}이(가) 폭포 아래 외나무다리를 처음 건넜다")
                p.say("두 팔을 벌리고 한 발, 또 한 발... 발밑에서 물이 콸콸 흐른다. 건넜다! 다리가 후들거린다.", "good")
            else:
                p.say("통나무 위를 사뿐사뿐 건넜다. 이제 제법 익숙하다.", "good")
            return True
        p.onb_falls = getattr(p, "onb_falls", 0) + 1
        p.warmth = max(0.0, p.warmth - B["onb.chill"])
        p.hp = max(1.0, p.hp - B["onb.hurt"])
        p.out.append({"k": "alarm", "m": "풍덩! 외나무다리에서 미끄러졌다!", "snd": "splash"})
        lost = ""
        if self.rng.random() < B["onb.drop"]:
            heavy = sorted(((n, k) for k, n in p.inv.items() if n >= 2 and k not in p.WEIGHTLESS), reverse=True)
            if heavy:
                k = heavy[0][1]
                p.take(k, 1)
                lost = f" 허우적대다 {k} 하나가 떠내려갔다."
        mates = [o for o in self.people.values() if o is not p and o.alive and o.active and o.bot and o.id in p.known
                 and dist(o.x, o.y, p.x, p.y) <= B["onb.see"]]
        tail = ""
        if mates:
            self.lonely_ease(p, B["onb.laugh"])
            tail = f" {mates[0].name}이(가) 둑에서 배를 잡고 웃는다. \"괜찮아? 하하, 물고기인 줄 알았네!\" 같이 웃고 말았다."
        p.say(f"가운데쯤에서 발이 쭉 미끄러졌다. 풍덩! 찬물을 먹으며 떠난 둑으로 헤엄쳐 나왔다.{lost}{tail}", "warn")
        return True

    def _step_oenamu(self, dt):
        self._onb_acc = getattr(self, "_onb_acc", 0.0) + dt
        if self._onb_acc < 5.0:
            return
        self._onb_acc = 0.0
        a, b = self.onb_ends()
        mx = (a[0] + b[0]) / 2
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "onb_seen", None) or dist(mx, ONB_Y, p.x, p.y) > B["onb.see"]:
                continue
            p.onb_seen = self.day_no
            p.say("강폭이 좁아지는 목에 큰 통나무 하나가 둑에서 둑까지 걸쳐 있다. 외나무다리다. 건너 볼까?", "info")

    def onb_view(self, p):
        """[서쪽 끝 x, 동쪽 끝 x, y, 곁의 끝(0 없음·1 서·2 동), 건널 확률 %, 건넌 번]."""
        a, b = self.onb_ends()
        if p.bot or dist((a[0] + b[0]) / 2, ONB_Y, p.x, p.y) > 160:
            return None
        return [a[0], b[0], ONB_Y, self._onb_side(p), int(round(self.onb_chance(p) * 100)), getattr(p, "onb_crosses", 0)]
