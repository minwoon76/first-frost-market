"""가야금 (팔백스무째 장 "가야금").

- **가야금**(레시피: 장작 2 + 명주실 3, 돌날): 오동나무 통에 명주실 열두 줄을 건 악기.
- 줄 고르기(gyg_tune, 하루 한 번): 명주실 줄은 하룻밤 새 풀린다. 안족(기러기발)을 옮겨 소리를 맞춘다.
- 가야금 타기(gyg_play{i}, B["gyg.rest"]초에 한 번): 솜씨(p.gyg_skill, 0~100)에 따라 탈 수 있는 곡이 는다 (PIECES).
  · 줄을 안 골랐으면 "띠잉~" 음이 다 틀린다: 듣는 이가 얼굴을 찡그린다 (기쁨 없음). 솜씨는 그래도 조금 는다.
  · 고른 줄이면 곁(B["gyg.range"]m) 사람·주민이 기쁘다 (B["gyg.joy"] × (0.5 + 솜씨/100)), 외로움도 가신다.
    아리랑을 타면 타는 이의 고향 생각이 B["gyg.hyang"] 가신다 — 듣는 이도 조금.
  · 타면 솜씨가 B["gyg.learn"] 는다. 스무 번 타면 별명 "가야금 명인" (byeolmyeong).
- 기록: gyg_plays, gyg_skill, gyg_tune_day, gyg_heard, gyg_listeners, gyg_sour.
"""
from ..config import B
from ..terrain import dist

HARP = "가야금"
PIECES = (("아리랑", 0), ("도라지 타령", 20), ("뱃노래", 40), ("가야금 산조", 70))


class GayageumSystem:
    COMMANDS = {"gyg_tune": ("_cmd_gyg_tune", True), "gyg_play": ("_cmd_gyg_play", True)}

    def _cmd_gyg_tune(self, p, msg):
        if not p.has(HARP):
            return p.say("가야금이 없다.") or True
        if getattr(p, "gyg_tune_day", None) == self.day_no:
            return p.say("줄은 오늘 골랐다. 팽팽하다.") or True
        p.gyg_tune_day = self.day_no
        p.say("안족을 하나하나 옮기며 줄을 튕겨 본다. 둥— 둥— 열두 줄 소리가 맑게 맞았다.", "good")
        return True

    def _cmd_gyg_play(self, p, msg):
        if not p.has(HARP):
            return p.say("가야금이 없다. 장작 통에 명주실 열두 줄을 걸어 만들자.") or True
        if self.t - getattr(p, "gyg_t", -1e9) < B["gyg.rest"]:
            return p.say("손끝이 얼얼하다. 조금 쉬었다 타자.") or True
        skill = getattr(p, "gyg_skill", 0.0)
        try:
            i = int(msg.get("i", 0))
        except (TypeError, ValueError):
            i = 0
        i = max(0, min(len(PIECES) - 1, i))
        name, need = PIECES[i]
        if skill < need:
            return p.say(f"{name}은(는) 아직 손이 안 따라간다 (솜씨 {int(skill)}/{need}).") or True
        p.gyg_t = self.t
        p.gyg_until = self.t + 20.0
        p.gyg_plays = getattr(p, "gyg_plays", 0) + 1
        p.gyg_skill = min(100.0, skill + B["gyg.learn"])
        near = [o for o in self.people.values() if o is not p and o.alive and not o.waiting_train and dist(o.x, o.y, p.x, p.y) <= B["gyg.range"]]
        if getattr(p, "gyg_tune_day", None) != self.day_no:
            p.gyg_sour = getattr(p, "gyg_sour", 0) + 1
            for o in near:
                if o.active and not o.bot:
                    o.out.append({"k": "info", "m": f"{self.label_for(o, p)}의 가야금 소리가 띠잉~ 띠잉~ 다 틀린다. 저절로 얼굴이 찡그려진다."})
            p.say(f"{name}을(를) 타려는데 띠잉~ 음이 다 틀린다! 줄이 밤새 풀렸다. 줄부터 고르자.", "warn")
            return True
        joy = B["gyg.joy"] * (0.5 + skill / 100.0)
        p.joy = max(getattr(p, "joy", 0.0), joy)
        if name == "아리랑" and getattr(p, "hyang", 0.0) > 0:
            self._hyang_cure(p, B["gyg.hyang"])   # 고향 생각 (gohyang.py)
        for o in near:
            o.joy = max(getattr(o, "joy", 0.0), joy)
            self.lonely_ease(o, B["gyg.lonely"])   # 외로움 (oeroum.py)
            if name == "아리랑" and getattr(o, "hyang", 0.0) > 0:
                self._hyang_cure(o, B["gyg.hyang"] * 0.5)
            o.gyg_heard = getattr(o, "gyg_heard", 0) + 1
            if o.active and not o.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 가야금으로 {name}을(를) 탄다. 둥기둥기 당— 하던 일을 멈추고 귀를 기울였다."})
        p.gyg_listeners = getattr(p, "gyg_listeners", 0) + len(near)
        lines = {"아리랑": "아리랑 아리랑 아라리요~ 줄을 뜯으니 두고 온 집이 아련하다.", "도라지 타령": "도라지 도라지 백도라지~ 흥겨운 가락이 통통 튄다.",
                 "뱃노래": "어기야 디여차~ 출렁출렁 물결 같은 가락.", "가야금 산조": "진양조에서 휘모리까지, 느리게 시작해 폭풍처럼 몰아친다. 손끝이 춤춘다."}
        p.say(f"가야금으로 {name}을(를) 탔다. " + lines[name] + (f" 곁의 {len(near)}명이 귀를 기울인다." if near else ""), "good")
        return True

    def gyg_view(self, p):
        if not p.has(HARP):
            return None
        skill = getattr(p, "gyg_skill", 0.0)
        return [1 if getattr(p, "gyg_tune_day", None) == self.day_no else 0, int(skill),
                [i for i, (_, need) in enumerate(PIECES) if skill >= need], 1 if getattr(p, "gyg_until", 0) > self.t else 0,
                getattr(p, "gyg_plays", 0), max(0, int(B["gyg.rest"] - (self.t - getattr(p, "gyg_t", -1e9))))]
