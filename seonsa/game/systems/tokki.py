"""토끼몰이 (이백일흔다섯째 장 "토끼몰이").

- 겨울, 눈이 B["tk.snow"] 넘게 쌓인 낮, 곁(B["tk.r"]m)에 이웃이 B["tk.need"]명 넘게 있으면 함께 눈 덮인 덤불을 훑어 토끼를 몬다
  (명령 tokki_drive, 사람마다 B["tk.rest"]초에 한 번). 깊은 눈에 빠진 토끼는 멀리 못 뛴다: B["tk.chance"] 확률로 잡는다.
  잡으면 생고기·가죽, 함께 몬 이웃은 기쁘고 서로 이름을 안다. 혼자서는 몰 수 없다.
- 기록: tk_drives, tk_caught, tk_helped, tk_until.
"""
from ..config import B
from ..terrain import dist


class TokkiSystem:
    COMMANDS = {"tokki_drive": ("_cmd_tokki_drive", True)}

    def tk_open(self):
        return self.season == "겨울" and self.snow_depth() >= B["tk.snow"] and self.dark < 0.5

    def tk_pals(self, p):
        return [o for o in self.people.values() if o is not p and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["tk.r"]]

    def _cmd_tokki_drive(self, p, msg):
        if not self.tk_open():
            return p.say("토끼몰이는 눈이 푹푹 쌓인 겨울 낮에 한다. 깊은 눈에 빠진 토끼는 멀리 못 뛴다.", "info")
        if self.in_shelter(p.x, p.y):
            return p.say("밖으로 나가 눈밭을 훑자.", "info")
        if self.t < getattr(p, "tk_until", 0.0):
            return p.say("숨이 차다. 조금 쉬었다가 다시 몰자.", "info")
        pals = self.tk_pals(p)
        if len(pals) < int(B["tk.need"]):
            return p.say("혼자서는 토끼를 몰 수 없다. 이웃 곁에서 함께 몰자.", "info")
        p.tk_until = self.t + B["tk.rest"]
        p.tk_drives = getattr(p, "tk_drives", 0) + 1
        p.stamina = max(0.0, p.stamina - B["tk.stamina"])
        for o in pals:
            o.known.add(p.id)
            p.known.add(o.id)
            o.joy = max(getattr(o, "joy", 0.0), B["tk.joy"])
            o.tk_helped = getattr(o, "tk_helped", 0) + 1
            if not o.bot:
                o.out.append({"k": "info", "m": f"{self.label_for(o, p)}과(와) 소리치며 눈 덮인 덤불을 훑는다. \"워어이- 워이!\""})
        if self.rng.random() >= B["tk.chance"]:
            return p.say("\"워어이-!\" 덤불에서 토끼가 튀어나왔지만 눈을 박차고 숲으로 사라졌다. 다시 몰자.", "info")
        got = [f"{k} {p.add(k, n)}" for k, n in (("생고기", 1), ("가죽", 1)) if n]
        p.tk_caught = getattr(p, "tk_caught", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["tk.joy"])
        p.say(f"\"워어이-!\" 몰린 토끼가 깊은 눈에 빠져 허우적댄다. 덥석 잡았다! ({', '.join(got)}) {len(pals)}명과 함께 몬 덕이다.", "good")
        return True
