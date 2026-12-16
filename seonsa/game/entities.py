"""세계에 있는 것들: 자원, 모닥불, 무덤·짐, 호랑이, 사람, 동물, 건물.

데이터만 들고 있다. 규칙(무엇을 할 수 있는가)은 systems/ 에 있다.
"""
from .config import B, JOBS, ANIMALS, RESOURCES, RECIPES


class Res:
    __slots__ = ("id", "kind", "x", "y", "amt", "max", "regrow_at")

    def __init__(self, id, kind, x, y):
        self.id, self.kind, self.x, self.y = id, kind, x, y
        self.max = RESOURCES[kind]["max"]
        self.amt = self.max
        self.regrow_at = None


class Fire:
    def __init__(self, id, x, y, builder):
        self.id, self.x, self.y = id, x, y
        self.fuel = B["fire.start_fuel"]   # 쌓은 가지
        self.lit = False
        self.pile = {}      # 옆 장작더미
        self.builder = builder

    @property
    def radius(self):
        if not self.lit:
            return 0.0
        full = B["fire.radius_full_fuel"]
        return B["fire.radius_min"] + B["fire.radius_extra"] * min(self.fuel, full) / full


class Grave:
    """무덤. 이름 없는 것(cause="drop")은 땅에 내려놓은 짐이나 사냥감."""

    def __init__(self, id, p, cause, t):
        self.id, self.x, self.y = id, p.x, p.y
        self.name, self.job = p.name, p.job
        self.lived = t - p.born
        self.cause = cause
        self.tended = t   # 마지막 벌초 때 (아흔여덟째 장 "성묘")
        self.inv = dict(p.inv)
        # 무덤 곁 나무에 새겨 둔 그림: 죽은 사람이 알던 발명. 찾아온 사람이 배울 수 있다.
        self.notes = sorted(r for r in getattr(p, "knows", ()) if RECIPES.get(r, {}).get("invent"))

    @classmethod
    def bundle(cls, id, x, y, inv):
        g = cls.__new__(cls)
        g.id, g.x, g.y = id, x, y
        g.name, g.job, g.lived, g.cause = None, None, 0, "drop"
        g.inv = inv
        g.notes = []
        return g


class Tiger:
    def __init__(self, id, x, y):
        self.id, self.x, self.y = id, x, y
        self.state = "prowl"
        self.target = None
        self.state_t = 0.0
        self.hp = B["tiger.hp"]
        self.wander = None
        self.facing = 0.0
        self.warned = set()
        self.cool = 0.0
        self.circle_dir = 1


class Person:
    def __init__(self, id, name, job, born, token=None):
        self.id, self.name, self.job, self.token = id, name, job, token
        spec = JOBS[job]
        self.clothes = spec["clothes"]
        self.color = spec["color"]
        self.x = self.y = 0.0
        self.mx = self.my = 0.0
        self.run = False
        self.facing = 0.0
        self.hp, self.hunger = B["person.start_hp"], B["person.start_hunger"]
        self.warmth, self.stamina = B["person.start_warmth"], 100.0
        self.inv = dict(spec["pocket"])
        self.torch = 0.0
        self.phone_on = False
        self.phone_batt = B["tools.phone_battery"] if "휴대폰" in self.inv else 0.0
        self.lighter = B["tools.lighter_uses"] if "라이터" in self.inv else 0
        self.whistle = B["tools.whistle_uses"] if "호루라기" in self.inv else 0
        self.alive = True
        self.downed = False
        self.downed_left = 0.0
        self.action = None
        self.known = set()
        self.held = set()   # 쥐어 본 앞 재료 (crafting.note_held)
        self.born = born
        self.bot = None
        self.connected = False
        self.waiting_train = False
        self.out = []          # 이 사람에게만 보낼 사건
        self.cause = None
        self.nights = 0
        self.last_move = born
        self.kills = 0

    # 돈(조가비)은 작은 끈에 꿰어 다녀서 짐 칸을 차지하지 않는다
    WEIGHTLESS = ("조가비", "말", "달구지", "매", "가마우지", "송아지", "소", "당나귀")

    def count(self):
        return sum(n for k, n in self.inv.items() if k not in self.WEIGHTLESS)

    def inv_cap(self):
        """들 수 있는 물건 수. 수레가 있으면 더 든다."""
        # int: balance 기본값이 6.0 처럼 실수면 (망태기 mt.cap) 가방 끝 칸에 든 짐 수가 실수가 되어 range() 가 깨졌다 (r34 콩 심기 TypeError 450번)
        return int(B["person.inv_limit"] + (B["tools.cart_bonus"] if self.inv.get("수레") else 0) + (B["cloth.sack"] if self.inv.get("삼베 자루") else 0) + (B["sled.cap"] if getattr(self, "sled_on", False) else 0) + (B["jige.cap"] if self.inv.get("지게") else 0) + (B["car.cap"] if self.inv.get("증기 자동차") else 0) + (B["mt.cap"] if self.inv.get("망태기") else 0) + (B["horse.cap"] if self.inv.get("말") else 0) + (B["cart.cap"] if self.inv.get("말") and self.inv.get("달구지") else 0) + (B["sdj.cap"] if self.inv.get("소") and self.inv.get("달구지") and not self.inv.get("말") else 0) + (B["dld.cap"] if getattr(self, "dld_done", False) else 0) + (B["dnk.cap"] if getattr(self, "dnk_load", False) and self.inv.get("당나귀") else 0))

    def add(self, item, n=1):
        if item not in self.WEIGHTLESS:
            n = min(n, int(self.inv_cap() - self.count()))
        if n > 0:
            self.inv[item] = self.inv.get(item, 0) + n
        return n

    def take(self, item, n=1):
        have = self.inv.get(item, 0)
        if have < n:
            return False
        if have == n:
            del self.inv[item]
        else:
            self.inv[item] = have - n
        return True

    def has(self, item, n=1):
        return self.inv.get(item, 0) >= n

    def perk(self, key):
        """밸런스 값. 직업 재능이 있으면 그 값 (예: 간호사의 일으키는 시간)."""
        return JOBS.get(self.job, {}).get("perks", {}).get(key, B[key])

    def perk_food(self, item):
        """직업 재능으로 더 차는 배부름 (요리사의 열매)."""
        return JOBS.get(self.job, {}).get("perks", {}).get("food_bonus", {}).get(item, 0)

    @property
    def present(self):
        """세계에 몸이 있는가. 접속이 끊긴 사람은 잠시 세계에서 빠진다 (끊긴 사이에 죽지 않게)."""
        return self.alive and not self.waiting_train and (self.connected or self.bot is not None)

    @property
    def active(self):
        return self.present and not self.downed

    def say(self, text, kind="info"):
        self.out.append({"k": kind, "m": text})
        if kind == "good":
            self.joy = max(getattr(self, "joy", 0.0), B["mood.joy_secs"])   # 좋은 일이 생기면 잠시 웃는다 (앞서 받은 긴 기쁨은 줄이지 않는다)


class Animal:
    def __init__(self, id, kind, x, y):
        self.id, self.kind, self.x, self.y = id, kind, x, y
        self.hp = ANIMALS[kind]["hp"]
        self.facing = 0.0
        self.flee_until = 0.0
        self.flee_dir = 0.0
        self.wander = None
        self.rest_until = 0.0


class Struct:
    def __init__(self, id, kind, x, y, owner):
        self.id, self.kind, self.x, self.y, self.owner = id, kind, x, y, owner
        self.inv = {}
        self.village = None
        self.name = None
        self.job = None   # 가판: 세운 사람의 직업 (파는 물건이 정해진다)
