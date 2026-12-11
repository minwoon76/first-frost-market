"""오르골 (사백예순째 장 "오르골").

- **오르골**(레시피: 쇠 1, 구리 1, 장작 1, 불): 쇠를 두드려 늘인 태엽과 구리 판을 빗살로 오린 소리판, 장작을 깎은 작은 상자.
  책상 위에 두던 그 오르골. 태엽을 감으면 딩동댕 가락이 흐른다.
- 쓰면(items._use) 태엽을 감는다: B["org.secs"]초 동안 내 곁(B["org.r"]m)에 가락이 흐른다 (p.org_until, 닳지 않는다).
  · 곁 사람 모두 기쁘다 (joy B["org.joy"]초, 한 곡에 한 번). 처음 듣는 사람과는 서로 이름을 안다.
  · 곁에서 잠든 사람은 더 푹 잔다: 잠 기력 × B["org.sleep"] (sleep.py org_rest).
  · 곁 B["org.call"]m 안 주민이 모여들어 듣는다 (bots.listen_maybe: gather_until/gather_at).
- 태엽은 B["org.rest"]초 쉬었다 다시 감는다 (너무 감으면 끊어진다).
- 기록: org_made, org_plays, org_heard(내 오르골을 들은 사람 수).
"""
from ..config import B
from ..terrain import dist

ORGOL = "오르골"
TUNES = ("섬집 아기", "엘리제를 위하여", "학교 종이 땡땡땡", "반짝반짝 작은 별", "생일 축하 노래", "고향의 봄")


class OrgolSystem:
    def org_made(self, p, name):
        if name != ORGOL:
            return
        p.org_made = getattr(p, "org_made", 0) + 1
        if p.org_made <= 1 and not p.bot:
            p.say("쇠를 두드려 태엽을 감고, 구리 판을 빗살로 오려 소리판을 붙였다. 상자를 닫았다 열면 딩동댕... 책상 위에 두던 그 오르골.", "good")

    def org_playing(self, p):
        return self.t < getattr(p, "org_until", 0.0)

    def org_view(self):
        return [[o.id, round(o.x, 1), round(o.y, 1)] for o in self.people.values() if o.alive and o.present and self.org_playing(o)]

    def org_rest(self, p):
        """sleep: 곁에 오르골 가락이 흐르면 더 푹 잔다."""
        for o in self.people.values():
            if self.org_playing(o) and dist(o.x, o.y, p.x, p.y) <= B["org.r"]:
                return B["org.sleep"]
        return 1.0

    def org_wind(self, p):
        """items._use: 오르골 태엽 감기."""
        if not p.has(ORGOL) or p.downed:
            return
        if self.org_playing(p):
            return p.say("오르골이 아직 돌고 있다.")
        if self.t - getattr(p, "org_until", -1e9) < B["org.rest"]:
            return p.say("태엽을 좀 쉬게 하자. 너무 감으면 끊어진다.")
        tune = TUNES[int(self.rng.random() * len(TUNES)) % len(TUNES)]
        p.org_until = self.t + B["org.secs"]
        p.org_tune = tune
        p._org_heard = set()
        p.org_plays = getattr(p, "org_plays", 0) + 1
        p.gather_until, p.gather_at = p.org_until, (p.x, p.y)   # 주민이 듣고 모여든다
        for b in self.people.values():
            if b.bot and b.alive and b.present and not b.downed and not b.action and b.bot.role != "thief" \
                    and dist(b.x, b.y, p.x, p.y) < B["org.call"] and getattr(b.bot, "listen_to", None) is None:
                b.bot.listen_to = p.id
        self.broadcast(f"딩동댕... 어디선가 오르골 소리가 들린다. ({tune})", "sound", p.x, p.y, B["org.call"])
        return p.say(f"태엽을 끼릭끼릭 감았다. 딩동댕... '{tune}' 가락이 흐른다.", "good")

    def _step_orgol(self, dt):
        self._org_acc = getattr(self, "_org_acc", 0.0) + dt
        if self._org_acc < 1.0:
            return
        self._org_acc = 0.0
        for p in self.people.values():
            if not p.alive or not self.org_playing(p):
                continue
            heard = getattr(p, "_org_heard", None)
            if heard is None:
                heard = p._org_heard = set()
            for o in self.people.values():
                if o is p or o.id in heard or not o.alive or not o.present or dist(o.x, o.y, p.x, p.y) > B["org.r"]:
                    continue
                heard.add(o.id)
                o.joy = max(getattr(o, "joy", 0.0), B["org.joy"])
                o.known.add(p.id)
                p.known.add(o.id)
                p.org_heard = getattr(p, "org_heard", 0) + 1
                if o.bot:
                    o.bot.chat_maybe("orgol", 60)
                elif not (o.action and o.action.get("kind") == "sleep"):
                    o.say(f"{p.name}의 오르골에서 '{getattr(p, 'org_tune', '')}' 가락이 흐른다. 마음이 말랑해진다.", "good")
            if p.org_until - self.t <= 1.0 and not p.bot and getattr(p, "_org_end", None) != p.org_until:
                p._org_end = p.org_until
                p.say("오르골 태엽이 다 풀려 딩... 동... 하고 멈췄다.", "info")
            if not getattr(p, "_org_self", None) == p.org_until:
                p._org_self = p.org_until
                p.joy = max(getattr(p, "joy", 0.0), B["org.joy"])
