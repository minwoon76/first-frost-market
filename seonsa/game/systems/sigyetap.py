"""시계탑 (사백셋째 장 "시계탑").

- 발명(invent): 시계탑(돌 8 + 장작 6 + 쇠 3 + 구리 2 + 유리 1, 돌도끼; Struct "시계탑", place "clocktower"):
  돌을 높이 쌓은 탑 꼭대기에 유리 덮은 둥근 시계판, 안에는 쇠 톱니와 추. 구리 종이 달렸다.
  출근길 역 광장 시계를 올려다보던 버릇.
- 시계판은 이 땅의 시각을 그대로 가리킨다 (클라이언트가 바늘을 그린다).
- 종이 하루 두 번 울린다 (B["ctw.r"]m 안 사람에게 들린다):
  · 해 지기 B["ctw.warn"]초 전: "해 지기 전에 불가로!" (밖에 있는 사람은 위험 알림, 불·집 안이면 그냥 알림).
  · 동틀 때: "날이 밝았다" — 곁(40m) 사람은 조금 기쁘다.
- 기록: ctw_built, ctw_rings(주인이 지은 탑이 울린 수), ctw_heard(종 소리를 들은 수).
"""
from ..config import B
from ..terrain import dist, DAY_LEN, FADE

TOWER = "시계탑"


class SigyetapSystem:
    COMMANDS = {}

    def ctw_built(self, p, name):
        if name != TOWER:
            return
        p.ctw_built = getattr(p, "ctw_built", 0) + 1
        if p.ctw_built <= 1 and not p.bot:
            p.say("돌을 높이 쌓고 꼭대기에 유리 덮은 시계판을 걸었다. 안에선 쇠 톱니가 째깍째깍. 역 광장 시계를 올려다보던 출근길이 떠오른다.", "good")

    def _step_sigyetap(self, dt):
        towers = [s for s in self.structs.values() if s.kind == TOWER]
        if not towers:
            self._ctw_last = self.tod
            return
        now = self.tod
        prev = getattr(self, "_ctw_last", None)
        if prev is None:
            prev = now
        self._ctw_last = now
        warn_at = max(0.0, DAY_LEN - FADE - B["ctw.warn"])

        def crossed(at):
            return (prev < at <= now) if prev <= now else (prev < at or at <= now)

        if crossed(warn_at):
            self._ctw_ring(towers, "dusk")
        elif prev > now and now < 60:   # 하루가 넘어갔다: 동틀 녘
            self._ctw_ring(towers, "dawn")

    def _ctw_ring(self, towers, kind):
        r = B["ctw.r"]
        heard = set()
        for s in towers:
            o = self.people.get(s.owner)
            if o is not None:
                o.ctw_rings = getattr(o, "ctw_rings", 0) + 1
            self.broadcast("", "sound", s.x, s.y, r, snd="bell")
            for p in self.people.values():
                if p.id in heard or not p.alive or not p.present or dist(p.x, p.y, s.x, s.y) > r:
                    continue
                heard.add(p.id)
                p.ctw_heard = getattr(p, "ctw_heard", 0) + 1
                if kind == "dusk":
                    inside = self.fire_at(p.x, p.y) or self.in_shelter(p.x, p.y)
                    if not p.bot:
                        p.out.append({"k": "info" if inside else "danger", "m": "댕- 댕- 시계탑 종이 울린다. 곧 해가 진다!" + ("" if inside else " 어두워지기 전에 불가나 집으로 돌아가자."), "x": s.x, "y": s.y})
                else:
                    if dist(p.x, p.y, s.x, s.y) <= 40:
                        p.joy = max(getattr(p, "joy", 0.0), B["ctw.joy"])
                    if not p.bot:
                        p.out.append({"k": "good", "m": "댕- 댕- 시계탑 종이 아침을 알린다. 밤을 넘겼다!", "x": s.x, "y": s.y})
