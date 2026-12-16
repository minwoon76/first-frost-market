"""성냥 (삼백열여덟째 장 "성냥").

- 발명(invent): 성냥(유황 1 + 나뭇가지 1 + 송진 1 → 6개비): 얇은 나무 개비 끝에 송진을 바르고 유황을 묻힌다.
  할머니 댁 부엌 성냥통을 떠올린다.
- 라이터 가스가 다 된 뒤의 불씨: 불 붙이기·횃불 붙이기에 라이터 대신 한 개비씩 쓴다 (fire.py).
  불쏘시개가 없어도 붙고, 부싯돌처럼 오래 걸리거나 실패하지 않는다. 비가 와도 집 안·불 곁이면 된다.
- 기록: sn_made, sn_used.
"""
MATCH = "성냥"


class SeongnyangSystem:
    COMMANDS = {}

    def sn_made(self, p, name):
        if name != MATCH:
            return
        p.sn_made = getattr(p, "sn_made", 0) + 1
        if p.sn_made <= 1 and not p.bot:
            p.say("개비 끝을 돌에 그었더니 치익- 파란 불꽃이 확 인다. 성냥이다! 할머니 댁 부엌 성냥통 냄새가 난다.", "good")

    def sn_strike(self, p):
        """fire.py: 라이터가 없을 때 성냥 한 개비를 긋는다. 그었으면 True."""
        if not p.has(MATCH):
            return False
        p.take(MATCH)
        p.sn_used = getattr(p, "sn_used", 0) + 1
        if not p.has(MATCH):
            p.say("성냥이 다 떨어졌다. 유황과 송진으로 더 만들자.", "warn")
        return True
