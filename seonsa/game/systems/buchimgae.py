"""비 오는 날 부침개 (오백스물아홉째 장 "부침개").

- 비가 오면 (rain·storm) 타는 불 곁(B["jeon.fire"]m)에서 부침개를 부칠 수 있다 (jeon_fry).
  가루 하나(메밀가루·도토리 가루) + 소 하나(배추·김치·감자·호박·버섯·표고·고사리·쑥) → 부침개 B["jeon.yield"]장.
  기름(기름·들기름)이 있으면 하나 써서 바삭하게 B["jeon.oil"]장 더.
- 지글지글 소리가 빗소리 같고, 고소한 냄새가 빗속으로 퍼진다:
  B["jeon.smell"]m 안의 아는 주민이 냄새를 맡고 B["jeon.time"]초 동안 내 곁으로 모여든다 (bot.listen_to, p.gather_until).
- 부친 부침개를 곁(B["jeon.r"]m)의 이웃에게 나눠 준다 (jeon_share{id}): 이웃마다 하루 한 번,
  helped + B["jeon.bond"], 둘 다 기쁨 B["jeon.joy"]초. 비 오는 날 나누면 정이 곱절.
- 기록: jeon_fried, jeon_shares, jeon_share_day{id: 날}.
"""
from ..config import B
from ..terrain import dist

FLOURS = ("메밀가루", "도토리 가루")
FILLS = ("김치", "배추", "감자", "호박", "버섯", "표고", "고사리", "쑥", "부추")
OILS = ("들기름", "기름")
RAINS = ("rain", "storm")


class BuchimgaeSystem:
    COMMANDS = {"jeon_fry": ("_cmd_jeon_fry", True), "jeon_share": ("_cmd_jeon_share", True)}

    def jeon_rain(self):
        return getattr(self, "weather", None) in RAINS

    def _jeon_pick(self, p, names):
        for n in names:
            if p.inv.get(n, 0) >= 1:
                return n
        return None

    def jeon_can(self, p):
        """0 못 함, 1 재료 모자람, 2 부칠 수 있음 (비 오고 불 곁일 때만 1·2)."""
        if p.bot or not self.jeon_rain() or not self.fire_at(p.x, p.y, B["jeon.fire"]):
            return 0
        return 2 if self._jeon_pick(p, FLOURS) and self._jeon_pick(p, FILLS) else 1

    def _cmd_jeon_fry(self, p, msg):
        if not self.jeon_rain():
            return p.say("부침개는 빗소리 들으며 부쳐야 제맛이다. 비 오는 날 부치자.", "info") or True
        if not self.fire_at(p.x, p.y, B["jeon.fire"]):
            return p.say("달군 돌판을 올릴 타는 불 곁으로 가자.", "info") or True
        fl, fi = self._jeon_pick(p, FLOURS), self._jeon_pick(p, FILLS)
        if not fl or not fi:
            return p.say("가루(메밀가루·도토리 가루) 하나와 넣을 소(김치·배추·감자·호박·버섯…) 하나가 있어야 한다.", "warn") or True
        oil = self._jeon_pick(p, OILS)
        for n in (fl, fi) + ((oil,) if oil else ()):
            p.inv[n] -= 1
            if p.inv[n] <= 0:
                del p.inv[n]
        n = int(B["jeon.yield"] + (B["jeon.oil"] if oil else 0))
        p.inv["부침개"] = p.inv.get("부침개", 0) + n
        p.jeon_fried = getattr(p, "jeon_fried", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["jeon.joy"] * 0.5)
        bits = [f"{fi} 넣은 반죽을 달군 돌판에 펴자 지글지글— 빗소리랑 똑같은 소리가 난다. 부침개 {n}장!"]
        if oil:
            bits.append(f"{oil}을(를) 둘러 가장자리가 바삭하다.")
        came = []
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if 5 < d <= B["jeon.smell"] and getattr(o.bot, "listen_to", None) in (None, p.id):
                o.bot.listen_to = p.id
                came.append(o.name)
        if came:
            p.gather_until = self.t + B["jeon.time"]
            p.gather_at = None
            bits.append(f"고소한 냄새가 빗속으로 퍼지자 {', '.join(came[:3])}이(가) 코를 킁킁대며 온다.")
        p.say(" ".join(bits), "good")
        return True

    def jeon_share_to(self, p):
        """부침개가 있으면 30m 안 가장 가까운, 오늘 아직 안 나눈 아는 이웃 (단추는 거리를 따로 본다)."""
        if p.bot or p.inv.get("부침개", 0) < 1:
            return None
        days = getattr(p, "jeon_share_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if o is p or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            if days.get(o.id) == self.day_no:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        return best

    def _cmd_jeon_share(self, p, msg):
        o = self.people.get(msg.get("id"))
        if p.inv.get("부침개", 0) < 1:
            return p.say("나눌 부침개가 없다.", "info") or True
        if not o or o is p or not o.alive or dist(o.x, o.y, p.x, p.y) > B["jeon.r"]:
            return p.say("곁으로 가서 건네자.", "info") or True
        days = p.__dict__.setdefault("jeon_share_day", {})
        if days.get(o.id) == self.day_no:
            return p.say(f"{o.name}은(는) 오늘 벌써 한 장 먹었다. 배불러한다.", "info") or True
        p.inv["부침개"] -= 1
        if p.inv["부침개"] <= 0:
            del p.inv["부침개"]
        days[o.id] = self.day_no
        p.jeon_shares = getattr(p, "jeon_shares", 0) + 1
        rain = self.jeon_rain()
        if o.bot:
            if isinstance(getattr(o.bot, "helped", None), dict):
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["jeon.bond"] * (2 if rain else 1))
            o.hunger = min(100.0, getattr(o, "hunger", 50.0) + 25)
        else:
            o.inv["부침개"] = o.inv.get("부침개", 0) + 1
            o.say(f"{p.name}이(가) 따끈한 부침개 한 장을 건넸다.", "good")
        for q in (p, o):
            q.joy = max(getattr(q, "joy", 0.0), B["jeon.joy"])
        line = "빗소리 들으며 나눠 먹으니 더 맛있다" if rain else "식었어도 고소하다"
        p.say(f"{o.name}에게 부침개 한 장을 건넸다. \"{line}!\" 하며 손으로 쭉 찢어 먹는다.", "good")
        return True

    def jeon_view(self, p):
        o = self.jeon_share_to(p)
        return [self.jeon_can(p), [o.id, o.name] if o else None, getattr(p, "jeon_fried", 0), getattr(p, "jeon_shares", 0)]
