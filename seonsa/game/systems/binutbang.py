"""비눗방울 (사백쉰째 장 "비눗방울").

- 비누 1, 마른풀 1 → 비눗물 3 (밀짚 대롱에 묻혀 분다). 비 오는 날엔 못 분다.
- 쓰면(items._use) 비눗방울이 바람 따라 둥실 떠오른다 (fx "bubble"). 기록 bub_blows.
- 곁 B["bub.r"]m 안 사람들(주민도)이 고개를 들고 웃는다: 모두 기쁘고(B["bub.joy"]) 서로 알게 된다. 처음 보는 이는 bub_watchers 로 센다.
- 맑은 낮이면 햇살에 무지갯빛이 돌아 기쁨이 곱절, 겨울 맑은 날엔 방울이 공중에서 얼어 **얼음 비눗방울**이 된다 (bub_frozen, 더 오래).
- 출근길 공원에서 아이들이 불던 그 비눗방울. 하루 일에 지친 마음이 가벼워진다: 부는 사람 기력 +B["bub.stamina"].
"""
from ..config import B
from ..terrain import dist

SOAPW = "비눗물"


class BinutbangSystem:
    def bub_made(self, p, name):
        if name == SOAPW:
            p.bub_made = getattr(p, "bub_made", 0) + 1

    def bub_blow(self, p):
        """items._use: 비눗물."""
        if not p.has(SOAPW):
            return
        if self.weather in ("rain", "storm"):
            return p.say("빗방울에 비눗방울이 다 터진다. 날이 개면 불자.")
        p.take(SOAPW)
        p.bub_blows = getattr(p, "bub_blows", 0) + 1
        sunny = self.weather == "clear" and self.dark < 0.3
        frozen = sunny and self.season == "겨울"
        mult = 2.0 if sunny else 1.0
        p.joy = max(getattr(p, "joy", 0.0), B["bub.joy"] * mult)
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["bub.stamina"])
        seen = set(getattr(p, "_bub_seen", None) or [])
        crowd = 0
        for o in self.people.values():
            if o is p or not o.alive or not o.present or o.downed or dist(o.x, o.y, p.x, p.y) > B["bub.r"]:
                continue
            if o.action and o.action.get("kind") == "sleep":
                continue
            crowd += 1
            o.joy = max(getattr(o, "joy", 0.0), B["bub.joy"] * mult)
            o.known.add(p.id)
            p.known.add(o.id)
            if o.id not in seen:
                seen.add(o.id)
                p.bub_watchers = getattr(p, "bub_watchers", 0) + 1
            if o.bot:
                o.bot.chat_maybe("bubble", 60)
            else:
                o.say(f"{self.label_for(o, p)}이(가) 비눗방울을 분다. 동글동글 떠오르는 방울에 저도 모르게 웃음이 난다.", "good")
        p._bub_seen = list(seen)[-50:]
        if frozen:
            p.bub_frozen = getattr(p, "bub_frozen", 0) + 1
        self.broadcast("", "fx", p.x, p.y, 80, fx="bubble", x=p.x, y=p.y, n=14, ice=1 if frozen else 0, sun=1 if sunny else 0)
        if frozen:
            msg = "후~ 찬 공기에 비눗방울이 둥실 뜨더니 바삭바삭 얼어붙는다. 서리꽃 무늬 얼음 방울이 햇살에 반짝인다!"
        elif sunny:
            msg = "후~ 비눗방울이 둥실둥실. 햇살에 무지갯빛이 돈다. 출근길 공원 아이들이 불던 그 방울이다."
        else:
            msg = "후~ 비눗방울이 바람 따라 둥실 떠오른다."
        p.say(msg + (f" 곁의 {crowd}명이 고개를 들고 웃는다." if crowd else ""), "good")
        return True
