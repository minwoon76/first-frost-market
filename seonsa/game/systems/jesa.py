"""기제사 (팔백마흔다섯째 장 "제사").

- 사람이 죽어 무덤(이름 있는 무덤)이 생기면 그날을 적어 둔다 (w.jsa_days {무덤 id: 날}, 세계 저장).
  이 장 전에 생긴 무덤은 죽은 이 기록(lives)에 같은 이름이 있으면 그날, 없으면 처음 본 날.
- 해마다(네 철, B["time.season_days"]×4일) 그날이 **기일**이다. 기일 아침, 곁(B["jsa.see"]m) 무덤의 기일이면 알려 준다.
- 기일 밤(어둠 ≥ B["jsa.dark"]) 그 무덤 곁(B["jsa.r"]m)에서 제사 지내기(jsa_hold{id}):
  서로 다른 먹을거리 B["jsa.foods"]가지를 하나씩 상에 올린다 (그 무덤엔 해마다 한 번).
  · 죽은 이가 어떻게 살다 갔는지 되새긴다 (몇 날을 살았고, 무엇 때문에 갔는지, 무엇을 알았는지).
  · 마음이 가라앉는다: 기쁨 B["jsa.joy"]초, 외로움 −B["jsa.lonely"] (oeroum.lonely_ease).
  · 음복: 곁(B["jsa.crowd"]m) 주민은 함께 제삿밥을 나눠 먹고 나를 한 번 더 고마워한다.
  · 무덤 곁 나무에 새겨진 발명(notes)이 있으면 하나를 마음에 새겨 배운다 (아직 모르는 것).
- 기록: jsa_n, jsa_seen, jsa_learned, jsa_last {무덤 id: 해}.
"""
from ..config import B, ITEMS
from ..terrain import dist


class JesaSystem:
    COMMANDS = {"jsa_hold": ("_cmd_jsa_hold", True)}

    def _jsa_year_len(self):
        return max(1, int(B["time.season_days"]) * 4)

    def _jsa_days(self):
        d = getattr(self, "jsa_days", None)
        if d is None:
            d = self.jsa_days = {}
        return d

    def _jsa_named(self, g):
        return g.name and g.cause != "drop"

    def jsa_kiil(self, g):
        """오늘이 이 무덤 기일인가."""
        d = self._jsa_days().get(str(g.id))
        if d is None or self.day_no <= d:
            return False
        return (self.day_no - d) % self._jsa_year_len() == 0

    def _jsa_today_near(self, p, r):
        best = None
        for g in self.graves.values():
            if not self._jsa_named(g) or not self.jsa_kiil(g):
                continue
            dd = dist(g.x, g.y, p.x, p.y)
            if dd <= r and (best is None or dd < best[0]):
                best = (dd, g)
        return best[1] if best else None

    def _jsa_foods(self, p):
        out = []
        for k, n in p.inv.items():
            f = (ITEMS.get(k) or {}).get("food")
            if n > 0 and f and not f.get("poison") and not f.get("sick_chance"):
                out.append(k)
        out.sort(key=lambda k: (ITEMS.get(k) or {}).get("value", 1))
        return out

    def _jsa_done(self, p, g):
        return (getattr(p, "jsa_last", None) or {}).get(str(g.id)) == self.day_no

    def _cmd_jsa_hold(self, p, msg):
        g = self.graves.get(msg.get("id"))
        if not g or not self._jsa_named(g) or dist(g.x, g.y, p.x, p.y) > B["jsa.r"]:
            return p.say("이름 있는 무덤 곁에서 제사를 지낸다.") or True
        if not self.jsa_kiil(g):
            return p.say(f"오늘은 {g.name}의 기일이 아니다.") or True
        if self.dark < B["jsa.dark"]:
            return p.say("제사는 밤이 깊어 지낸다. 해가 지면 상을 차리자.") or True
        if self._jsa_done(p, g):
            return p.say("오늘 제사는 이미 지냈다.") or True
        foods = self._jsa_foods(p)
        need = int(B["jsa.foods"])
        if len(foods) < need:
            return p.say(f"제사상에 올릴 먹을거리가 {need}가지는 있어야 한다 (지금 {len(foods)}가지).") or True
        used = foods[:need]
        for k in used:
            p.take(k, 1)
        last = dict(getattr(p, "jsa_last", None) or {})
        last[str(g.id)] = self.day_no
        p.jsa_last = last
        p.jsa_n = getattr(p, "jsa_n", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["jsa.joy"])
        self.lonely_ease(p, B["jsa.lonely"])
        days = int(max(0.0, g.lived) // 3600)
        cause = g.cause or "알 수 없는 까닭"
        p.say(f"{g.name}의 무덤 앞에 {', '.join(used)}을(를) 올리고 절을 두 번 했다. {g.job or '이름 모를 일'}을(를) 하던 이, {days}날을 살다 {cause}(으)로 갔다. "
              "촛불 대신 관솔불이 일렁인다. 마음이 차분히 가라앉는다.", "good")
        crowd = 0
        for o in self.people.values():
            if o is p or not o.alive or not o.bot or dist(o.x, o.y, g.x, g.y) > B["jsa.crowd"]:
                continue
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            o.joy = max(getattr(o, "joy", 0.0), B["jsa.joy"] * 0.5)
            crowd += 1
        if crowd:
            p.say(f"곁에 있던 이웃 {crowd}명과 제삿밥을 나눠 먹었다(음복). \"고인도 좋아하실 거요.\"", "info")
        notes = [r for r in (g.notes or []) if r not in p.knows]
        if notes:
            r = notes[0]
            p.knows.add(r)
            p.jsa_learned = getattr(p, "jsa_learned", 0) + 1
            p.say(f"무덤 곁 나무에 새겨진 그림을 오래 들여다보다 {r} 만드는 법을 깨쳤다. 앞서 간 이가 남긴 것이다.", "good")
        return True

    def _step_jesa(self, dt):
        self._jsa_acc = getattr(self, "_jsa_acc", 0.0) + dt
        if self._jsa_acc < 5.0:
            return
        self._jsa_acc = 0.0
        days = self._jsa_days()
        lives = None
        for g in self.graves.values():
            if str(g.id) in days or not self._jsa_named(g):
                continue
            if lives is None:
                lives = {}
                for e in getattr(self, "lives", []) or []:
                    lives.setdefault(e.get("name"), e.get("day"))
            d = lives.get(g.name)
            days[str(g.id)] = int(d) if d is not None and d <= self.day_no else self.day_no
        if self.dark >= 0.3:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "_jsa_seen", None) == self.day_no:
                continue
            g = self._jsa_today_near(p, B["jsa.see"])
            if not g:
                continue
            p._jsa_seen = self.day_no
            p.jsa_seen = getattr(p, "jsa_seen", 0) + 1
            n = (self.day_no - days[str(g.id)]) // self._jsa_year_len()
            p.say(f"오늘은 {g.name}이(가) 세상을 떠난 지 {n}해째 되는 기일이다. 밤이 깊으면 무덤에 제사상을 차려 드리자 (먹을거리 {int(B['jsa.foods'])}가지).", "info")

    def jsa_view(self, p):
        """[무덤 id, x, y, 이름, 밤인가, 먹을거리 가짓수, 곁인가, 오늘 지냈나, 필요 가짓수]"""
        if p is None or p.bot:
            return None
        g = self._jsa_today_near(p, B["jsa.see"])
        if not g:
            return None
        return [g.id, round(g.x, 1), round(g.y, 1), g.name, 1 if self.dark >= B["jsa.dark"] else 0, len(self._jsa_foods(p)),
                1 if dist(g.x, g.y, p.x, p.y) <= B["jsa.r"] else 0, 1 if self._jsa_done(p, g) else 0, int(B["jsa.foods"])]
