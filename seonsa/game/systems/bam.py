"""군밤 (백예순셋째 장 "군밤").

- 밤나무(나무 넷 중 하나, 그림과 같은 해시: is_bam)에서 가을에 나뭇가지를 주우면 B["bam.find"] 확률로 밤송이가 함께 떨어진다.
  가시가 따가워 털장갑이 없으면 체력 B["bam.prick"]을 잃는다.
- 밤송이를 발로 비벼 까면 밤 3 (레시피 "밤"). 날밤도 먹지만 조금 찬다.
- 불 곁에서 밤 3을 구우면 군밤 3 (레시피 "군밤", fire). 따끈해 몸이 녹고 기쁘다 (items food warmth).
  돌날로 칼집을 내지 않으면 B["bam.pop"] 확률로 하나가 "펑!" 터져 잃고, 튄 껍질에 체력 B["bam.pop_hurt"]을 잃는다.
- 기록: bam_found(밤송이), bam_pricks, bam_roasts(구운 번), bam_pops(터진 번).
"""
from ..config import B
from .solbang import js_hash

BURR = "밤송이"


def is_bam(r):
    return r.kind == "tree" and int(js_hash(r.id, 3) * 4) == 1


class BamSystem:
    COMMANDS = {}

    def bam_find(self, p, r):
        if p.bot or not is_bam(r) or self.season != "가을":
            return False
        if self.rng.random() >= B["bam.find"] or not p.add(BURR):
            return False
        p.bam_found = getattr(p, "bam_found", 0) + 1
        p.out.append({"k": "got", "m": "+밤송이", "item": BURR})
        if p.has("털장갑"):
            msg = "툭! 가지를 흔들자 밤송이가 떨어졌다. 털장갑 낀 손으로 가시 걱정 없이 주웠다."
        else:
            p.hp -= B["bam.prick"]
            p.bam_pricks = getattr(p, "bam_pricks", 0) + 1
            p.cause = "밤송이"
            msg = "툭! 밤송이가 떨어졌다. 줍다가 가시에 손을 찔렸다. 아야! 발로 비벼 까면 알밤이 나온다."
            if p.hp <= 0:
                self._down(p, "밤송이")
        if p.bam_found <= 3:
            p.say(msg, "good")
        return True

    def bam_roasted(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name != "군밤":
            return
        p.bam_roasts = getattr(p, "bam_roasts", 0) + 1
        if p.has("돌날"):
            if p.bam_roasts <= 2:
                p.say("돌날로 밤마다 칼집을 내 구웠다. 터지지 않고 노릇노릇 벌어졌다. 군밤 냄새가 고소하다.", "good")
            return
        if self.rng.random() < B["bam.pop"]:
            p.take("군밤", 1)
            p.hp -= B["bam.pop_hurt"]
            p.bam_pops = getattr(p, "bam_pops", 0) + 1
            p.cause = "군밤"
            p.say("펑! 칼집을 안 낸 밤 하나가 불 속에서 터져 껍질이 얼굴로 튀었다. 돌날로 칼집을 내고 굽자.", "warn")
            self.witness(p, lambda o: f"{self.label_for(o, p)}의 모닥불에서 밤이 펑 터졌다.", p.x, p.y)
            if p.hp <= 0:
                self._down(p, "군밤")
