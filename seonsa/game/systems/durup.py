"""두릅 (육백스물한째 장 "두릅").

- 덤불 가운데 몇은 가시 돋친 두릅나무다 (is_durup, js_hash(id, 97), 산딸기·들국화·개암·진달래와 안 겹친다).
  봄이면 가지 끝에 불그스름한 새순(두릅)이 붓끝처럼 솟는다 (그림).
- 두릅 따기(drp_pick{id}): 봄, 덤불 곁 B["drp.reach"]m, 나무마다 해마다 한 번 (w.drp_picked, 저장 안 함).
  봄 첫 B["drp.early"]일 "첫물"은 B["drp.n"]+1개, 늦으면 순이 펴져 B["drp.n"]개.
  가시가 많아 털장갑이 없으면 손이 찔린다 (체력 −B["drp.prick"]).
  첫순만 따고 곁순은 남긴다 — 나무는 내년에도 순을 낸다.
- 두릅 숙회(레시피: 두릅 3 + 물 토기 1, 불, 토기 돌려받음): 살짝 데친 두릅. 먹으면(drp_ate) 봄 나른함이 가신다:
  피로 −B["drp.rest"]. "봄 두릅은 금, 가을 두릅은 은"이라는 옛말.
- 곁에 아는 이웃이 있으면 두릅 하나를 나눠 준다 (봇마다 해마다 한 번, 정 +B["drp.bond"]).
- 기록: drp_picks, drp_pricks, drp_eaten, drp_shared.
"""
from ..config import B
from ..terrain import dist
from .solbang import js_hash
from .ddalgi import is_ddalgi
from .gukhwa import is_gukhwa
from .gaeam import is_gaeam
from .hwajeon import is_jindal

ITEM = "두릅"
DISH = "두릅 숙회"
GLOVE = "털장갑"


def is_durup(r):
    return (r.kind == "bush" and int(js_hash(r.id, 97) * 7) == 5 and not is_ddalgi(r) and not is_gukhwa(r)
            and not is_gaeam(r) and not is_jindal(r))


class DurupSystem:
    COMMANDS = {"drp_pick": ("_cmd_drp_pick", True)}

    def _drp_year(self):
        return ((self.day_no - 1) // 6 + 1) // 4

    def drp_picked(self, rid):
        return (rid, self._drp_year()) in getattr(self, "drp_picked_set", set())

    def _cmd_drp_pick(self, p, msg):
        r = self.res.get(msg.get("id"))
        if not r or not is_durup(r):
            return p.say("두릅나무가 아니다. 가시 돋친 가지 끝에 순이 솟은 덤불을 찾자.") or True
        if dist(p.x, p.y, r.x, r.y) > B["drp.reach"]:
            return p.say("두릅나무 곁으로 가자.") or True
        if self.season != "봄":
            return p.say("두릅은 봄에 순이 솟는다.") or True
        if self.drp_picked(r.id):
            return p.say("이 나무 첫순은 벌써 땄다. 곁순은 남겨 둬야 내년에도 난다.") or True
        n = int(B["drp.n"]) + (1 if self.season_day()[0] <= int(B["drp.early"]) else 0)
        got = p.add(ITEM, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        if not hasattr(self, "drp_picked_set"):
            self.drp_picked_set = set()
        self.drp_picked_set.add((r.id, self._drp_year()))
        p.drp_picks = getattr(p, "drp_picks", 0) + 1
        p.out.append({"k": "got", "m": f"+{ITEM} {got}", "item": ITEM})
        early = n > int(B["drp.n"])
        p.say(("첫물 두릅이다! 붓끝처럼 통통한 순을 똑똑 땄다." if early else "순이 조금 펴졌지만 아직 연하다. 똑똑 땄다.") + f" {got}개.", "good")
        if not p.has(GLOVE):
            p.hp = max(1.0, p.hp - B["drp.prick"])
            p.drp_pricks = getattr(p, "drp_pricks", 0) + 1
            p.say("앗, 가시! 두릅나무는 줄기까지 가시투성이다. 털장갑을 끼면 낫겠다.", "warn")
        if p.drp_picks == 1:
            self.chr_add(f"{p.name}이(가) 봄 두릅을 땄다")
        yr = self._drp_year()
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["drp.reach"] * 3:
                continue
            told = getattr(o, "drp_got_year", None)
            if told == yr or not p.has(ITEM):
                continue
            p.take(ITEM, 1)
            o.drp_got_year = yr
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + B["drp.bond"]
            p.drp_shared = getattr(p, "drp_shared", 0) + 1
            p.say(f"{o.name}에게 두릅 하나를 건넸다. \"어머, 올해 첫 두릅이네요! 데쳐서 초장 찍어 먹어야지.\"", "good")
            break
        return True

    def drp_ate(self, p, item):
        """items: 두릅 숙회를 먹었다."""
        if item != DISH:
            return
        p.drp_eaten = getattr(p, "drp_eaten", 0) + 1
        self._mom_set(p, getattr(p, "fatigue", 0.0) - B["drp.rest"])
        p.say("쌉싸름하고 향긋하다. 봄 나른함이 싹 가신다. 봄 두릅은 금이라더니!", "good")

    def drp_view(self, p):
        """[[id, x, y, 딴 것]] — 봄, B["drp.show"]m 안 두릅나무."""
        if p.bot or self.season != "봄":
            return None
        out = []
        for _, r in self.res_near(p.x, p.y, B["drp.show"], "bush", need_amt=False):
            if is_durup(r):
                out.append([r.id, round(r.x, 1), round(r.y, 1), 1 if self.drp_picked(r.id) else 0])
        return out or None
