"""상여 (삼백넷째 장 "상여").

- 죽으면 끝이다. 남은 사람들이 해 줄 수 있는 것은 보내는 일뿐.
- 이름 있는 무덤 곁(B["sangyeo.reach"]m)에서 곁(B["sangyeo.r"]m)에 이웃이 B["sangyeo.need"]명 넘게 모이면
  상엿소리를 메긴다 (명령 sangyeo{id}): "어허 어허 어이가리 넘자 어허…" 종이꽃 상여가 나가고 무덤에 꽃이 꽂힌다
  (g.funeral, 저장). 한 무덤에 한 번.
- 장례를 치른 무덤엔 까마귀가 꼬이지 않는다 (kkamagwi.crow_sites).
- 함께 보낸 사람들은 서로 이름을 알게 되고 마음이 가라앉으며 기쁘다(B["sangyeo.joy"], 슬픔을 나눈 뒤의 평온).
  주민은 소리를 메긴 사람을 고마워한다 (helped). 고인이 새겨 둔 그림(발명)을 다 함께 배운다.
- 기록: sangyeo_led(메긴 번), sangyeo_joined(따라 부른 번).
"""
from ..config import B
from ..terrain import dist


class SangyeoSystem:
    COMMANDS = {"sangyeo": ("_cmd_sangyeo", True), "gok": ("_cmd_gok", True)}

    def _cmd_gok(self, p, msg):
        """무덤 곁에서 곡을 한다: "아이고, 아이고…" 곁(B["sangyeo.call"]m) 주민이 상여를 메러 모여든다."""
        g = self.graves.get(msg.get("id"))
        if not g or not g.name or g.cause == "drop" or dist(g.x, g.y, p.x, p.y) > B["sangyeo.reach"]:
            return p.say("무덤 곁에 서야 한다.")
        if getattr(g, "funeral", 0):
            return p.say(f"{g.name}은(는) 벌써 꽃상여로 보냈다.")
        if self.dark > 0.6:
            return p.say("밤엔 아무도 오지 않는다. 날이 밝으면 곡을 하자.")
        if self.t < getattr(p, "gok_until", 0.0):
            return p.say("목이 멘다. 조금 있다가.")
        p.gok_until = self.t + B["sangyeo.gok_rest"]
        n = 0
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.present or o.downed or o.bot.role == "thief":
                continue
            if dist(o.x, o.y, g.x, g.y) <= B["sangyeo.call"]:
                o.gok_to = (g.id, self.t + B["sangyeo.gok_time"])
                n += 1
        p.gok_calls = getattr(p, "gok_calls", 0) + 1
        p.say(f"\"아이고, 아이고…\" {g.name}의 무덤 앞에서 곡을 했다." + (f" 곡소리를 듣고 이웃 {n}명이 모여든다." if n else " 곡소리가 들판에 흩어진다. 가까이 사는 이웃이 없나 보다."), "good" if n else "info")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {g.name}의 무덤 앞에서 곡을 한다.", g.x, g.y)
        return True

    def sangyeo_mourners(self, p, g):
        return [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                and dist(o.x, o.y, g.x, g.y) <= B["sangyeo.r"]]

    def _cmd_sangyeo(self, p, msg):
        g = self.graves.get(msg.get("id"))
        if not g or not g.name or g.cause == "drop" or dist(g.x, g.y, p.x, p.y) > B["sangyeo.reach"]:
            return p.say("무덤 곁에 서야 한다.")
        if getattr(g, "funeral", 0):
            return p.say(f"{g.name}은(는) 벌써 꽃상여로 보냈다.")
        ms = self.sangyeo_mourners(p, g)
        need = int(B["sangyeo.need"])
        if len(ms) < need:
            return p.say(f"혼자서는 상여를 멜 수 없다. 이웃이 곁에 {need}명은 있어야 한다 ({len(ms)}/{need}).")
        g.funeral = 1
        self.graves_changed = True
        j = B["sangyeo.joy"]
        p.sangyeo_led = getattr(p, "sangyeo_led", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), j)
        learned = 0
        for o in [p] + ms:   # 고인이 새겨 둔 그림을 다 함께 되새긴다 (gathering._read_grave)
            n0 = len(o.knows)
            self._read_grave(o, g)
            learned += len(o.knows) - n0
        for o in ms:
            o.sangyeo_joined = getattr(o, "sangyeo_joined", 0) + 1
            o.joy = max(getattr(o, "joy", 0.0), j)
            o.known.add(p.id)
            p.known.add(o.id)
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            else:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 상엿소리를 메긴다. \"어허 어허 어이가리 넘자 어허…\" 받는 소리를 하며 {g.name}을(를) 꽃상여로 보냈다."})
        old = self.t - getattr(g, "tended", 0.0) > B["sangyeo.late"]
        names = ", ".join(self.label_for(p, o) for o in ms[:4])
        p.say(f"\"어허 어허 어이가리 넘자 어허…\" 상엿소리를 메기니 {names}이(가) 받는다. 종이꽃 상여가 무덤을 한 바퀴 돌고 "
              f"{g.name}의 무덤에 꽃이 꽂혔다." + (" 늦었지만 이제야 제대로 보냈다." if old else " 잘 가시오.")
              + (" 고인이 무덤 곁에 새겨 둔 그림을 다 함께 되새겼다." if learned else ""), "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 상엿소리를 메기며 {g.name}을(를) 꽃상여로 보냈다.", g.x, g.y,
                     exclude=tuple(o.id for o in ms))
        return True
