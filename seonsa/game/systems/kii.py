"""키질 (삼백째 장 "키질").

- 키(레시피, 나뭇가지 3 + 끈 1 + 마른풀 2): 버들·싸리를 엮어 앞이 넓고 뒤가 오목한 곡식 까부는 그릇.
- 쌀·조·보리·메밀·들깨 밭을 거둘 때 가방에 키가 있으면 바람에 대고 까불러 쭉정이와 검불을 날린다.
  알곡만 남아 B["kii.yield"]배로 거두고(최소 1 더), 날린 검불은 마른풀 B["kii.chaff"]개로 챙긴다 (불쏘시개).
  비가 오면 검불이 젖어 안 날아가니 키질 덕이 없다.
- 오줌싸개 소금 얻기: 아침(B["kii.morning"] 하루 몫 전)에 키를 머리에 쓰고 곁(B["kii.r"]m) 이웃을 찾아가면 (명령 kii_salt{id})
  이웃이 부지깽이로 키를 탁 치며 "다시는 오줌 싸지 마라!" 소금 한 줌을 준다 (이웃에게 소금이 있으면). 둘 다 웃는다.
  B["kii.salt_days"]일에 한 번.
- 기록: kii_made, kii_winnows(키질한 수), kii_salts(소금 얻은 수).
"""
from ..config import B
from ..terrain import CYCLE, dist

KII = "키"
CROPS = ("볍씨", "씨앗", "보리", "메밀", "들깨")


class KiiSystem:
    COMMANDS = {"kii_salt": ("_cmd_kii_salt", True)}

    def kii_made(self, p, name):
        if name != KII:
            return
        p.kii_made = getattr(p, "kii_made", 0) + 1
        if p.kii_made <= 1:
            p.say("싸리를 엮어 키를 결었다. 쌀·조·보리·메밀·들깨를 거둘 때 바람에 까불러 쭉정이를 날리면 알곡만 남는다.", "good")

    def kii_yield(self, p, crop, n):
        """harvest 가 부른다."""
        if crop not in CROPS or not p.has(KII):
            return n, ""
        if self.weather in ("rain", "storm"):
            return n, " 비에 검불이 젖어 키질이 안 된다."
        p.kii_winnows = getattr(p, "kii_winnows", 0) + 1
        ch = p.add("마른풀", int(B["kii.chaff"]))
        if ch:
            p.out.append({"k": "got", "m": f"+마른풀 {ch}", "item": "마른풀"})
        return max(n + 1, round(n * B["kii.yield"])), " 키를 까부르니 쭉정이와 검불이 바람에 훨훨 날아가고 알곡만 소복이 남는다. 검불은 불쏘시개로 챙겼다."

    def _cmd_kii_salt(self, p, msg):
        if not p.has(KII):
            return p.say("머리에 쓸 키가 없다.")
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or not o.present or o.downed or (o.action and o.action.get("kind") == "sleep"):
            return p.say("찾아갈 이웃이 없다.")
        if dist(o.x, o.y, p.x, p.y) > B["kii.r"]:
            return p.say("더 가까이 가자.")
        if self.tod >= CYCLE * B["kii.morning"]:
            return p.say("소금 얻으러는 아침에 간다.")
        last = getattr(p, "kii_salt_day", None)
        if last is not None and self.day_no - last < int(B["kii.salt_days"]):
            return p.say("또 오줌을 쌌다고 하기엔 너무 잦다. 며칠 뒤에.")
        p.kii_salt_day = self.day_no
        p.known.add(o.id)
        o.known.add(p.id)
        got = 0
        if o.inv.get("소금", 0) > 0:
            o.inv["소금"] -= 1
            if o.inv["소금"] <= 0:
                del o.inv["소금"]
            got = p.add("소금", 1)
            if got:
                p.out.append({"k": "got", "m": "+소금 1", "item": "소금"})
        p.kii_salts = getattr(p, "kii_salts", 0) + 1
        j = B["kii.joy"]
        p.joy = max(getattr(p, "joy", 0.0), j)
        o.joy = max(getattr(o, "joy", 0.0), j)
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        nm = self.label_for(p, o)
        p.say(f"키를 머리에 쓰고 \"소금 좀 주세요…\" {nm}이(가) 부지깽이로 키를 탁 치며 \"다시는 오줌 싸지 마라!\""
              + (" 소금 한 줌을 쥐여 준다." if got else " 소금이 없다며 웃기만 한다.") + " 둘 다 웃음이 터졌다.", "good")
        if not o.bot:
            o.out.append({"k": "info", "m": f"{self.label_for(o, p)}이(가) 키를 쓰고 소금 얻으러 왔다. 키를 탁 쳐 주었다."})
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 키를 쓰고 소금 얻으러 다닌다. 간밤에 오줌을 쌌나 보다.", p.x, p.y, exclude=(o.id,))
        return True
