"""별자리 (오백여든셋째 장 "별자리").

- 맑은 밤(어둠 ≥ B["bjr.dark"], 비·눈·흐림 아님) 지붕 밖에서 밤하늘을 올려다보면 별자리를 하나씩 찾아낸다.
  북두칠성·닻별(W자)은 늘 보이고, 철마다 둘씩 더 보인다 (봄 사자자리·목동자리, 여름 견우와 직녀·전갈자리,
  가을 페가수스 네모·안드로메다, 겨울 삼태성·좀생이별). 모두 열 가지.
- 별자리 찾기 (bjr_look, 밤마다 한 번): 아직 못 찾은 것 가운데 지금 보이는 것 하나 → p.bjr 에 적는다 (화면 위에 별자리가 그려진다).
  처음 찾을 때마다 향수 -B["bjr.hyang"] (서울 하늘엔 없던 별). 다 찾았으면 아는 별을 하나하나 짚으며 마음을 쉰다 (향수 절반).
  곁(B["bjr.r"]m)의 아는 주민에게 짚어 주면 정 +1, 외로움 -B["bjr.chat"]. 열 가지를 다 찾으면 마을 이야기에 남는다.
- 이웃 이름 붙이기 (bjr_name{id}, 별자리 B["bjr.need"]개 넘게 안 뒤, 밤마다 한 번, 주민마다 평생 한 번):
  이름 없는 별 무리에 곁의 아는 주민 이름을 붙여 준다 ("○○자리"). 그 주민 정 +B["bjr.bond"], 마을 이야기에 남는다.
- 기록: bjr(찾은 이름 목록), bjr_night, bjr_named{주민 id: 날}, bjr_name_night, bjr_shares.
"""
import zlib

from ..config import B
from ..terrain import DAY_LEN, dist

ALWAYS = ("북두칠성", "닻별")
BY_SEASON = {"봄": ("사자자리", "목동자리"), "여름": ("견우와 직녀", "전갈자리"),
             "가을": ("페가수스 네모", "안드로메다"), "겨울": ("삼태성", "좀생이별")}
ORDER = ALWAYS + tuple(n for s in ("봄", "여름", "가을", "겨울") for n in BY_SEASON[s])   # 클라 BJR 와 같은 차례
LORE = {
    "북두칠성": "국자 모양 일곱 별. 할머니가 칠성님께 명을 빌던 별이다. 국자 끝 두 별을 다섯 배 늘이면 북극성.",
    "닻별": "W자로 꺾인 다섯 별. 배 닻을 닮아 닻별이라 했다. 북두칠성 건너편에서 밤새 북극성을 돈다.",
    "사자자리": "물음표를 거꾸로 한 낫 모양이 사자 머리, 뒤쪽 세모가 꼬리다. 봄밤의 주인.",
    "목동자리": "주황빛 큰 별 하나에 연 모양 별 무리. 옛사람은 큰 뿔별(대각성)이라 불렀다.",
    "견우와 직녀": "은하수 이쪽저쪽 밝은 두 별. 한 해에 한 번 칠석날에만 오작교에서 만난다.",
    "전갈자리": "남쪽 낮은 하늘에 갈고리처럼 휜 꼬리, 가운데 붉은 심장별이 깜빡인다.",
    "페가수스 네모": "가을 하늘 한가운데 커다란 네모. 날개 달린 말의 몸통이라 한다.",
    "안드로메다": "네모 한 귀퉁이에서 비스듬히 뻗은 별 줄. 그 곁에 뿌연 얼룩 같은 먼 별 무리가 있다.",
    "삼태성": "나란히 선 세 별. 사냥꾼 허리띠다. 삼태성이 기울면 겨울밤이 깊었다는 뜻.",
    "좀생이별": "자잘한 별이 한 줌 모여 있다. 좀생이별이 달 가까이 붙으면 풍년이 든다고 했다.",
}


class ByeoljariSystem:
    COMMANDS = {"bjr_look": ("_cmd_bjr_look", True), "bjr_name": ("_cmd_bjr_name", True)}

    def _bjr_night(self):
        return self.day_no if self.tod >= DAY_LEN else self.day_no - 1

    def bjr_visible(self):
        return ALWAYS + BY_SEASON.get(self.season, ())

    def bjr_sky(self, p):
        return (self.dark >= B["bjr.dark"] and self.weather == "clear"
                and not self.in_shelter(p.x, p.y))

    def _bjr_mates(self, p):
        return [o for o in self.people.values() if o is not p and o.alive and o.active and o.bot and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["bjr.r"]]

    def _bjr_name_target(self, p):
        named = getattr(p, "bjr_named", None) or {}
        if len(getattr(p, "bjr", None) or []) < int(B["bjr.need"]) or getattr(p, "bjr_name_night", None) == self._bjr_night():
            return None
        ms = [o for o in self._bjr_mates(p) if str(o.id) not in named]
        return min(ms, key=lambda o: dist(o.x, o.y, p.x, p.y)) if ms else None

    def _cmd_bjr_look(self, p, msg):
        if not self.bjr_sky(p):
            return p.say("별이 안 보인다. 맑은 밤에 지붕 밖에서 올려다보자.") or True
        if getattr(p, "bjr_night", None) == self._bjr_night():
            return p.say("오늘 밤은 벌써 한참 올려다봤다. 목이 뻐근하다.") or True
        p.bjr_night = self._bjr_night()
        seen = list(getattr(p, "bjr", None) or [])
        new = next((n for n in self.bjr_visible() if n not in seen), None)
        p.joy = max(getattr(p, "joy", 0.0), B["bjr.joy"])
        if new:
            seen.append(new)
            p.bjr = seen
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["bjr.hyang"])
            p.out.append({"k": "bjr", "i": ORDER.index(new), "nm": new})
            line = f"밤하늘에서 {new}을(를) 찾았다! {LORE[new]}"
            if len(seen) == 1:
                line += " 서울 하늘엔 별이 몇 개 없었는데, 여긴 별이 쏟아진다."
            if len(seen) == len(ORDER):
                self.chr_add(f"{p.name}이(가) 사철 밤하늘의 별자리 {len(ORDER)}가지를 다 찾았다")
                line += f" 이제 사철 별자리 {len(ORDER)}가지를 다 안다."
        else:
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["bjr.hyang"] / 2)
            known = [n for n in self.bjr_visible() if n in seen]
            pick = known[zlib.crc32(f"bjr:{p.id}:{p.bjr_night}".encode()) % len(known)] if known else ORDER[0]
            p.out.append({"k": "bjr", "i": ORDER.index(pick), "nm": pick})
            line = f"아는 별자리를 하나하나 짚어 본다. 오늘은 {pick}이(가) 유난히 또렷하다."
        mates = self._bjr_mates(p)
        if mates:
            p.bjr_shares = getattr(p, "bjr_shares", 0) + 1
            self.lonely_ease(p, B["bjr.chat"])
            for o in mates:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            line += f" {', '.join(o.name for o in mates[:3])}에게 손가락으로 짚어 주니 \"우와, 정말 그렇네!\""
        p.say(line, "good")
        return True

    def _cmd_bjr_name(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not self.bjr_sky(p):
            return p.say("별이 보여야 이름을 붙이지. 맑은 밤에 하자.") or True
        if len(getattr(p, "bjr", None) or []) < int(B["bjr.need"]):
            return p.say(f"별자리를 {int(B['bjr.need'])}개는 알아야 이름 없는 별 무리가 눈에 들어온다.") or True
        if getattr(p, "bjr_name_night", None) == self._bjr_night():
            return p.say("오늘 밤은 벌써 별 하나에 이름을 붙였다.") or True
        if not o or o not in self._bjr_mates(p):
            return p.say("이름을 붙여 줄 이웃이 곁에 있어야 한다.") or True
        named = dict(getattr(p, "bjr_named", None) or {})
        if str(o.id) in named:
            return p.say(f"{o.name}자리는 벌써 있다.") or True
        named[str(o.id)] = self.day_no
        p.bjr_named = named
        p.bjr_name_night = self._bjr_night()
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["bjr.bond"])
        self.lonely_ease(p, B["bjr.chat"])
        p.out.append({"k": "bjr", "i": -1, "seed": zlib.crc32(str(o.id).encode()) % 100000, "nm": f"{o.name}자리"})
        self.chr_add(f"{p.name}이(가) 이름 없는 별 무리에 '{o.name}자리'라는 이름을 붙였다")
        p.say(f"이름 없는 별 다섯 개를 이어 보니 {o.name}을(를) 닮았다. \"저건 이제 {o.name}자리야.\" {o.name}이(가) 쑥스러워하면서도 한참 올려다본다.", "good")
        return True

    def bjr_view(self, p):
        """{look, n, tot, name:[id, 이름] | None} 맑은 밤 밖에 있을 때만."""
        if p.bot or not self.bjr_sky(p):
            return None
        tgt = self._bjr_name_target(p)
        return {"look": 1 if getattr(p, "bjr_night", None) != self._bjr_night() else 0,
                "n": len(getattr(p, "bjr", None) or []), "tot": len(ORDER),
                "name": [tgt.id, tgt.name] if tgt else None}
