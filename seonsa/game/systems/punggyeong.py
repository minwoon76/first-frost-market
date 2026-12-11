"""풍경 (사백마흔아홉째 장 "풍경").

- 청동 1, 끈 1, 나뭇가지 1로 불에 부어 만드는 작은 종. 추 끝에 물고기 모양 바람판이 달렸다 (절 처마 끝 그 풍경).
- 내 집 곁(B["pg.reach"]m)에서 쓰면(items._use) 처마 끝에 단다 (집 inv "풍경"). 집마다 하나.
- 바람을 읽는다: 하늘이 흐려지면, 풍경 단 집 B["pg.r"]m 안에 있는 주인은 풍경 소리로 앞일을 안다.
  거칠게 쨍그랑대면 **폭우**, 잔잔히 딸랑이면 그냥 비 (흐린 뒤 날씨를 미리 정해 둔다: weather.py 가 _ant_storm 을 따른다).
- 잡귀를 쫓는다: 풍경 단 집 B["pg.r"]m 안에선 도깨비불이 홀리지 못한다 (dokkaebi.py pg_ward).
- 맑은 낮, 집 곁에서 바람결 풍경 소리를 들으면 하루 한 번 B["pg.calm"] 확률로 마음이 놓인다 (joy).
- 태풍이 다가오면(typhoon 1) 풍경이 미친 듯 울어 주인에게 한 번 더 알린다.
- 기록: pg_made, pg_hung, pg_reads, pg_storms, pg_wards, pg_calms.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

PG = "풍경"


class PunggyeongSystem:
    def pg_made(self, p, name):
        if name == PG:
            p.pg_made = getattr(p, "pg_made", 0) + 1

    def _pg_homes(self):
        return [s for s in self.structs.values() if s.inv.get(PG) and struct_role(s.kind) == "shelter"]

    def pg_home_near(self, p, owner_only=False):
        for s in self._pg_homes():
            if (not owner_only or s.owner == p.id) and dist(s.x, s.y, p.x, p.y) <= B["pg.r"]:
                return s
        return None

    def pg_use(self, p):
        """items._use: 풍경을 내 집 처마에 단다."""
        if not p.has(PG):
            return
        home = None
        bd = B["pg.reach"]
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                d = dist(s.x, s.y, p.x, p.y)
                if d <= bd:
                    home, bd = s, d
        if home is None:
            return p.say("내 집 곁에서 처마 끝에 단다.")
        if home.inv.get(PG):
            return p.say("이 집 처마엔 벌써 풍경이 달려 있다.")
        p.take(PG)
        home.inv[PG] = 1
        self.structs_changed = True
        p.pg_hung = getattr(p, "pg_hung", 0) + 1
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 처마 끝에 풍경을 달았다. 딸랑~", p.x, p.y)
        p.say("처마 끝에 풍경을 달았다. 물고기 바람판이 돌며 딸랑, 딸랑. 바람이 바뀌면 소리도 바뀐다. 잡귀도 이 소리를 싫어한다지.", "good")
        return True

    def pg_ward(self, p):
        """dokkaebi: 풍경 소리 닿는 집 곁이면 홀리지 못한다."""
        if self.pg_home_near(p) is None:
            return False
        p.pg_wards = getattr(p, "pg_wards", 0) + 1
        if not p.bot:
            p.say("딸랑, 딸랑... 풍경 소리에 도깨비불이 움찔하더니 흩어진다.", "good")
        return True

    def _pg_listeners(self):
        out = []
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or p.downed:
                continue
            s = self.pg_home_near(p, owner_only=True) or self.pg_home_near(p)
            if s is not None:
                out.append(p)
        return out

    def _step_punggyeong(self, dt):
        self._pg_acc = getattr(self, "_pg_acc", 0.0) + dt
        if self._pg_acc < 3.0:
            return
        self._pg_acc = 0.0
        if not self._pg_homes():
            return
        # 흐린 하늘: 풍경 소리로 폭우인지 그냥 비인지 안다
        if self.weather == "cloudy":
            key = round(self.weather_until, 1)
            if getattr(self, "_pg_cloud", None) != key:
                ls = self._pg_listeners()
                if ls:
                    self._pg_cloud = key
                    if getattr(self, "_ant_storm", None) is None:
                        self._ant_storm = self.season != "겨울" and (self.halo_forced() == "storm" or self.rng.random() < B["weather.storm_chance"])
                    storm = bool(self._ant_storm)
                    for p in ls:
                        p.pg_reads = getattr(p, "pg_reads", 0) + 1
                        if storm:
                            p.pg_storms = getattr(p, "pg_storms", 0) + 1
                            p.say("쨍그랑! 쨍그랑! 풍경이 미친 듯 운다. 바람이 거세다. **폭우**가 온다. 강가와 풀 천막을 피하고 불을 지붕 밑으로!", "danger")
                        else:
                            p.say("딸랑... 딸랑... 풍경이 잔잔히 운다. 바람이 순하다. 그냥 " + ("눈이" if self.season == "겨울" else "비가") + " 오겠다.", "weather")
        # 태풍이 다가온다
        if self.typhoon_state() == 1:
            key = round(self.taepung_at or 0, 1)
            if getattr(self, "_pg_typh", None) != key:
                ls = self._pg_listeners()
                if ls:
                    self._pg_typh = key
                    for p in ls:
                        p.say("풍경이 쉬지 않고 쨍그랑댄다. 물고기 바람판이 빙빙 돈다. 큰 바람이 온다. 지붕을 밧줄로 동여매자!", "danger")
        # 맑은 낮 바람결: 하루 한 번 마음이 놓인다
        if self.weather == "clear" and self.dark < 0.3:
            for p in self._pg_listeners():
                if getattr(p, "_pg_calm_day", -1) == self.day_no:
                    continue
                if self.rng.random() < B["pg.calm"] * 3.0 / 60.0:
                    p._pg_calm_day = self.day_no
                    p.pg_calms = getattr(p, "pg_calms", 0) + 1
                    p.joy = max(getattr(p, "joy", 0.0), B["pg.joy"])
                    p.say("딸랑~ 바람결에 처마 끝 풍경이 운다. 마음이 차분히 가라앉는다.", "good")
