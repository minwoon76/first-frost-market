"""소화기 (삼백일흔셋째 장 "소화기").

- 발명(invent): 소화기(쇠 2 + 소금 2 + 숯 1 + 가죽 1, 돌도끼; 손에 드는 물건):
  쇠 통에 소금과 숯가루를 꾹꾹 채우고 가죽 마개로 막았다. 지하철 칸 문 곁에 서 있던 빨간 통 그것.
  만들 때 B["shk.uses"]번 뿜을 만큼 찬다.
- 쓰기(use "소화기"): B["shk.reach"] 안에서 타는 나무를 B["shk.max"]그루까지 한꺼번에 끈다.
  물 토기처럼 불길 곁(데는 거리)까지 다가갈 필요가 없다. 곁 건물의 그을림도 식는다.
  다 쓰면 소금 B["shk.salt"]개로 다시 채운다 (가방에 소금이 있으면 저절로).
- 기록: shk_made, shk_sprays, shk_out(끈 나무), shk_saves(남의 건물 곁 불), shk_refills, shk_left.
"""
from ..config import B
from ..terrain import dist
from .wildfire import burnable

EXT = "소화기"


class SohwaSystem:
    COMMANDS = {}

    def shk_made(self, p, name):
        if name != EXT:
            return
        p.shk_made = getattr(p, "shk_made", 0) + 1
        p.shk_left = max(getattr(p, "shk_left", 0), int(B["shk.uses"]))
        if p.shk_made <= 1 and not p.bot:
            p.say("쇠 통에 소금과 숯가루를 꾹꾹 채웠다. 객차 문 곁에 서 있던 빨간 통. 이제 산불이 나도 멀찍이서 끌 수 있다.", "good")

    def shk_use(self, p):
        if not p.inv.get(EXT):
            return False
        near = sorted(self.wildfire_near(p.x, p.y, B["shk.reach"]), key=lambda w: dist(w["x"], w["y"], p.x, p.y))
        if not near:
            return p.say(f"불이 보이지 않는다. 소화기는 타는 나무 {B['shk.reach']:.0f}m 안에서 뿜는다. (남은 {getattr(p, 'shk_left', 0)}번)")
        if getattr(p, "shk_left", 0) <= 0:
            salt = int(B["shk.salt"])
            if p.inv.get("소금", 0) < salt:
                return p.say(f"소화기가 비었다. 소금 {salt}개로 다시 채우자.")
            p.take("소금", salt)
            p.shk_left = int(B["shk.uses"])
            p.shk_refills = getattr(p, "shk_refills", 0) + 1
        p.shk_left -= 1
        out = near[:int(B["shk.max"])]
        saved = False
        for wf in out:
            self.wildfires.pop(wf["id"], None)
            if any(s.owner != p.id and burnable(s.kind) and dist(s.x, s.y, wf["x"], wf["y"]) < 12 for s in self.structs.values()):
                saved = True
        for s in self.structs.values():
            if s.inv.get("그을림") and dist(s.x, s.y, p.x, p.y) < B["shk.reach"] + 4:
                s.inv["그을림"] = 0
                self.structs_changed = True
        p.shk_sprays = getattr(p, "shk_sprays", 0) + 1
        p.shk_out = getattr(p, "shk_out", 0) + len(out)
        p.douses = getattr(p, "douses", 0) + len(out)
        if saved:
            p.shk_saves = getattr(p, "shk_saves", 0) + 1
            p.wildfire_saves = getattr(p, "wildfire_saves", 0) + 1
        left = len(self.wildfire_near(p.x, p.y, 30))
        self.broadcast("", "sound", p.x, p.y, 20, snd="spray")
        p.say(f"치이익- 하얀 가루 구름이 불길을 덮었다. {len(out)}그루가 한꺼번에 꺼졌다." + (f" 곁에 아직 {left}그루가 탄다!" if left else " 이 근처 불은 다 껐다.") + f" (남은 {p.shk_left}번)", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 빨간 통으로 하얀 가루를 뿜어 산불을 껐다!", p.x, p.y)
        for o in self.people.values():
            if o.bot and o is not p and dist(o.x, o.y, p.x, p.y) < 20:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        return True
