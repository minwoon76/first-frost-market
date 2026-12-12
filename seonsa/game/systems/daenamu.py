"""대나무와 죽순 (백일흔두째 장 "대숲").

- 어떤 나무 곁엔 대숲이 있다(그림과 같은 해시: is_daesup, 나무 일곱에 하나 꼴, 칡 감긴 나무와는 겹치지 않음).
  그 나무에서 가지를 주울 때 돌도끼가 있으면 B["daenamu.find"] 확률로 곧은 대나무를 벤다 (철을 가리지 않음).
- 봄엔 돌괭이로 죽순을 캔다 (B["daenamu.shoot"] 확률, 1~2개). 비가 와 땅이 젖어 있으면 (slide_rain > B["daenamu.wet"])
  확률이 B["daenamu.rain_k"]배: 우후죽순.
- 대통밥: 대나무 1, 쌀 1을 불에 쪄서 (레시피). 먹으면 배가 크게 차고 기운이 B["daenamu.stamina"] 오른다.
- 죽순나물: 죽순 2를 데쳐서. 봄나물처럼 산뜻하다 (food namul).
- 기록: daenamu_cut, juksun_dug, daetong_eaten.
"""
from ..config import B
from .solbang import js_hash
from .chik import is_chik


def is_daesup(r):
    return r.kind == "tree" and int(js_hash(r.id, 13) * 7) == 3 and not is_chik(r)


class DaenamuSystem:
    COMMANDS = {}

    def daenamu_find(self, p, r):
        if p.bot or not is_daesup(r):
            return False
        got = False
        if p.has("돌도끼") and self.rng.random() < B["daenamu.find"] and p.add("대나무"):
            p.daenamu_cut = getattr(p, "daenamu_cut", 0) + 1
            p.out.append({"k": "got", "m": "+대나무", "item": "대나무"})
            if p.daenamu_cut <= 2:
                p.say("돌도끼로 대숲에서 곧은 대나무 한 대를 베었다. 속이 비어 가볍고 질기다.", "good")
            got = True
        elif not p.has("돌도끼") and getattr(p, "daenamu_hint", 0) < 2:
            p.daenamu_hint = getattr(p, "daenamu_hint", 0) + 1
            p.say("나무 곁에 대숲이 있다. 곧은 대나무는 돌도끼가 있어야 벤다.", "info")
        if self.season == "봄" and p.has("돌괭이"):
            k = B["daenamu.rain_k"] if getattr(self, "slide_rain", 0.0) > B["daenamu.wet"] else 1.0
            if self.rng.random() < min(1.0, B["daenamu.shoot"] * k):
                n = 2 if k > 1 and self.rng.random() < 0.5 else 1
                n = sum(1 for _ in range(n) if p.add("죽순"))
                if n:
                    p.juksun_dug = getattr(p, "juksun_dug", 0) + n
                    p.out.append({"k": "got", "m": f"+죽순 {n}", "item": "죽순"})
                    if p.juksun_dug <= 3:
                        p.say("비 온 뒤 대숲 땅을 뚫고 죽순이 쑥쑥 올라왔다. 우후죽순이다!" if k > 1 else "대숲 발치에서 뾰족한 죽순을 캤다. 데치면 아삭하다.", "good")
                    got = True
        return got

    def daetong_eat(self, p):
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["daenamu.stamina"])
        p.daetong_eaten = getattr(p, "daetong_eaten", 0) + 1
