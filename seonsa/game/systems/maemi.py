"""매미 (백여든째 장 "매미").

- 여름 낮, 매미 우는 나무(is_maemi: 나무 셋 가운데 하나, 대숲·칡나무 빼고. 그림 drawCicada와 같은 해시)가 있다.
- 그 나무에서 가지를 줍다 보면 B["maemi.shell"] 확률로 **매미 허물**을 줍는다 (maemi_find). 허물을 달여 먹으면
  열나는 병(고뿔·더위먹음·학질)이 낫는다 (food "maemi" → maemi_shell_eat). 다른 병엔 듣지 않는다.
- **매미채**(나뭇가지 2 + 끈 1)를 들고 매미 나무 곁에서 매미 잡기(maemi_catch, 낮에만, B["maemi.time"]초):
  B["maemi.catch"] 확률로 **매미** 한 마리. 놓치면 찌익 오줌을 맞는다 (하하). 매미채는 B["maemi.wear"] 확률로 찢어진다.
- 매미는 미끼: 가방에 매미가 있으면 (얼지 않은 강에서) 입질이 B["maemi.bite"]배, 낚으면 매미 하나를 쓴다.
- 기록: maemi_shells, maemi_cured, maemi_caught, maemi_miss, maemi_baits.
"""
from ..config import B
from ..terrain import dist
from .solbang import js_hash
from .chik import is_chik
from .daenamu import is_daesup

SHELL, BUG, NET = "매미 허물", "매미", "매미채"
FEVERS = ("고뿔", "더위먹음", "학질")


def is_maemi(r):
    return r.kind == "tree" and int(js_hash(r.id, 19) * 3) == 0 and not is_chik(r) and not is_daesup(r)


class MaemiSystem:
    COMMANDS = {
        "maemi_catch": ("_cmd_maemi_catch", True),
    }

    def maemi_season(self):
        return self.season == "여름" and not self.is_night

    def maemi_find(self, p, r):
        if p.bot or self.season != "여름" or not is_maemi(r) or self.rng.random() >= B["maemi.shell"]:
            return False
        if p.add(SHELL) <= 0:
            return False
        p.maemi_shells = getattr(p, "maemi_shells", 0) + 1
        p.out.append({"k": "got", "m": "+매미 허물", "item": SHELL})
        if p.maemi_shells <= 2:
            p.say("나무껍질에 매미가 벗어 놓은 허물이 붙어 있다. 등이 갈라진 빈 껍데기. 달여 먹으면 열을 내린다던데.", "good")
        return True

    def maemi_shell_eat(self, p):
        kind = getattr(p, "ill", "")
        if kind in FEVERS:
            self.cure(p)
            p.maemi_cured = getattr(p, "maemi_cured", 0) + 1
            p.say("매미 허물 달인 물을 마셨다. 끓던 열이 스르르 내린다.", "good")
        elif kind:
            p.say(f"매미 허물은 열을 내리는 약이다. {kind}엔 듣지 않는다.", "warn")
        else:
            p.say("매미 허물 달인 물을 마셨다. 아무 맛도 없다. 열이 날 때 먹을걸.")

    def _maemi_tree(self, p, rid=None):
        r = self.res.get(rid) if rid is not None else None
        if r and is_maemi(r) and dist(p.x, p.y, r.x, r.y) <= B["maemi.reach"]:
            return r
        for _, q in self.res_near(p.x, p.y, B["maemi.reach"], "tree", need_amt=False):
            if is_maemi(q):
                return q
        return None

    def _cmd_maemi_catch(self, p, msg):
        if not p.has(NET):
            return p.say("매미채가 없다. 나뭇가지 끝에 끈으로 고리를 매어 만들자.")
        if not self.maemi_season():
            return p.say("매미는 여름 낮에 운다. 지금은 조용하다.")
        r = self._maemi_tree(p, msg.get("id"))
        if not r:
            return p.say("맴맴 소리 나는 나무 곁으로 가자.")
        self._set_action(p, "maemi", B["maemi.time"], {"rid": r.id})

    def _finish_maemi(self, p, a):
        if not self.maemi_season():
            return p.say("매미가 울음을 그쳤다.")
        if self.rng.random() < B["maemi.catch"] + self.web_net(p):   # 거미줄 (geomi.py)
            if p.add(BUG) <= 0:
                return p.say("매미를 잡았지만 가방이 꽉 찼다. 놓아주었다.", "warn")
            p.maemi_caught = getattr(p, "maemi_caught", 0) + 1
            p.out.append({"k": "got", "m": "+매미", "item": BUG})
            p.say("살금살금... 휙! 매미채에 매미가 들었다. 맴맴 시끄럽게 운다. 물고기 미끼로 좋겠다.", "good")
        else:
            p.maemi_miss = getattr(p, "maemi_miss", 0) + 1
            p.say("휙! 놓쳤다. 매미가 찌익 오줌을 갈기고 날아갔다. 퉤퉤!")
        if self.rng.random() < B["maemi.wear"] and not self.web_mend(p):
            p.take(NET)
            p.say("매미채 고리가 찢어졌다. 새로 만들어야 한다.", "warn")

    def maemi_bite(self, p):
        """얼지 않은 강에서 매미 미끼가 있으면 입질 배율."""
        return B["maemi.bite"] if not self.river_frozen and (p.has(BUG) or p.has("잠자리")) else 1.0   # 잠자리도 미끼 (jamjari.py)

    def maemi_bait_used(self, p):
        if not self.river_frozen and (p.take(BUG, 1) or p.take("잠자리", 1)):
            p.maemi_baits = getattr(p, "maemi_baits", 0) + 1
            if p.maemi_baits <= 2:
                p.say("매미 미끼를 덥석 물었다! 매미 하나를 썼다.", "good")
