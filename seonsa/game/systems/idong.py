"""입동 (칠백스물여덟째 장 "입동").

- 겨울 1~B["idg.days"]일째는 입동 무렵. 그날 아침 한 번 알림: "겨울이 든다. 마을 어른께 치계미를 올리자."
- 치계미(雉鷄米): 입동 무렵 마을에서 가장 오래 산 이웃(어른, born 가장 이른 주민)에게
  든든한 음식(배 B["idg.hunger"] 넘게 채우는 것) 하나를 올린다 (idg_offer{id}, 겨울마다 한 번).
  · 어른은 고마워하고(마음 +B["idg.helped"]) "올겨울 무탈하거라" 덕담을 해 준다 →
    그 겨울 동안 추위가 B["idg.warm"]배 (weather_cold → idg_cold).
  · 곁(B["idg.r"]m)에 이웃이 B["idg.crowd"]명 넘게 있으면 어른이 음식을 나눠 모두 기쁘다 (joy B["idg.joy"]초).
- 기록: idg_offers, idg_feasts, idg_heard.
"""
from ..config import B, ITEMS
from ..terrain import dist


class IdongSystem:
    COMMANDS = {"idg_offer": ("_cmd_idg_offer", True)}

    def _idg_year(self):
        return (self.day_no - 1) // 24

    def idg_window(self):
        return self.season == "겨울" and self.season_day()[0] <= int(B["idg.days"])

    def _idg_elder(self):
        best = None
        for o in self.people.values():
            if not o.bot or not o.alive or getattr(o, "waiting_train", False):
                continue
            b = getattr(o, "born", None)
            b = 0.0 if b is None else float(b)
            if best is None or b < best[0] or (b == best[0] and o.id < best[1].id):
                best = (b, o)
        return best[1] if best else None

    def _idg_food(self, p):
        best = None
        for k, n in p.inv.items():
            if n <= 0:
                continue
            f = (ITEMS.get(k) or {}).get("food") or {}
            h = f.get("hunger", 0)
            if h >= B["idg.hunger"] and (best is None or h > best[0]):
                best = (h, k)
        return best[1] if best else None

    def idg_cold(self, p):
        """weather_cold: 치계미 올리고 덕담 받은 겨울."""
        if self.season != "겨울" or getattr(p, "idg_year", None) != self._idg_year():
            return 1.0
        return B["idg.warm"]

    def _step_idong(self, dt):
        if not self.idg_window() or self.dark >= 0.15:
            return
        y = self._idg_year()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "_idg_heard", None) == y:
                continue
            p._idg_heard = y
            p.idg_heard = getattr(p, "idg_heard", 0) + 1
            e = self._idg_elder()
            tail = f" 마을 어른 {e.name}께 든든한 음식을 올리자 (치계미)." if e else ""
            p.say("바람 끝이 맵다. 입동, 겨울이 든다. 입동 무렵엔 마을 어른께 음식을 차려 올려 겨울 무탈을 빈다." + tail, "info")

    def _cmd_idg_offer(self, p, msg):
        e = self._idg_elder()
        if e is None:
            return p.say("모실 마을 어른이 없다.") or True
        if not self.idg_window():
            return p.say("치계미는 입동 무렵에 올린다.") or True
        if getattr(p, "idg_year", None) == self._idg_year():
            return p.say("올겨울 치계미는 벌써 올렸다.") or True
        if dist(e.x, e.y, p.x, p.y) > B["idg.reach"]:
            return p.say(f"어른({e.name}) 곁으로 가자.") or True
        k = self._idg_food(p)
        if k is None:
            return p.say("든든한 음식이 있어야 한다. 떡이나 죽, 구운 고기 같은 것.") or True
        p.take(k)
        p.idg_year = self._idg_year()
        p.idg_offers = getattr(p, "idg_offers", 0) + 1
        e.bot.helped[p.id] = e.bot.helped.get(p.id, 0) + int(B["idg.helped"])
        e.joy = max(getattr(e, "joy", 0.0), B["idg.joy"])
        crowd = [o for o in self.people.values() if o.alive and o is not p and o is not e and dist(o.x, o.y, e.x, e.y) <= B["idg.r"]]
        msg_ = f"{e.name} 어른께 {k}을(를) 두 손으로 올렸다. \"허허, 고맙다. 올겨울 아프지 말고 무탈하거라.\" 덕담을 들으니 마음이 든든하다."
        if len(crowd) >= int(B["idg.crowd"]):
            p.idg_feasts = getattr(p, "idg_feasts", 0) + 1
            for o in crowd + [p]:
                o.joy = max(getattr(o, "joy", 0.0), B["idg.joy"])
            msg_ += " 어른이 둘러선 이웃들과 음식을 나누니 입동 잔치가 되었다!"
        p.say(msg_, "good")
        return True

    def idg_view(self, p):
        """입동 무렵 [어른 id, x, y, 올렸나, 올릴 음식 이름 또는 ""]."""
        if p.bot or not self.idg_window():
            return None
        e = self._idg_elder()
        if e is None:
            return None
        return [e.id, round(e.x, 1), round(e.y, 1), 1 if getattr(p, "idg_year", None) == self._idg_year() else 0, self._idg_food(p) or ""]
