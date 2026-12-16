"""게임 데이터와 밸런스 값 관리 (라이브 튜닝).

게임 업계에서 흔히 쓰는 방식 그대로:
- 기본값은 저장소의 data/*.json 테이블에 있다 (코드와 분리, 버전 관리됨).
- 운영 중 바꾼 값은 서버 디스크의 덮어쓰기 파일(overrides)에 따로 저장된다. 기본값 파일은 건드리지 않는다.
- 바꿀 때마다 검증하고, 변경 이력(누가·언제·무엇을·왜)을 남기며, 어느 버전으로든 되돌릴 수 있다.
- 바뀐 값은 서버를 끄지 않고 바로 게임에 들어간다. (live=false 값만 다시 켜야 적용)

코드는 B["tiger.bite_damage"] 처럼 밸런스 값을, ITEMS / RECIPES / JOBS / ANIMALS / RESOURCES 로 테이블을 읽는다.
이 dict 들은 값이 바뀌면 같은 객체 안에서 내용만 바뀐다(어디서 import 했든 항상 최신 값).
"""
import copy
import json
import os
import time
import weakref
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TABLES = ("items", "recipes", "jobs", "animals", "resources", "world")
HISTORY_MAX = 300
ENV_OVERRIDES = (("SEONSA_TRAIN_EVERY", "time.train_every", float), ("SEONSA_DUSK_IN", "time.dusk_in", float),
                 ("SEONSA_SEASON_DAYS", "time.season_days", int))

# ── 게임 코드가 읽는 살아 있는 값들 (내용만 바뀌고 객체는 그대로) ──
B = {}            # 밸런스 값: "그룹.이름" -> 숫자
ITEMS = {}        # 물건
RECIPES = {}      # 제작 (발명 포함, 화면 표시 순서)
JOBS = {}         # 직업
ANIMALS = {}      # 동물
RESOURCES = {}    # 채집 자원
WORLD = {}        # 이름 목록 등
SUBSTITUTES = {}  # 재료 -> 대신 쓸 수 있는 물건 목록 (끈 -> [넥타이])
LISTENERS = []    # 값이 바뀌면 부를 메서드 (약한 참조: 세계가 사라지면 저절로 빠진다)


def listen(method):
    LISTENERS.append(weakref.WeakMethod(method))


_LIVE = {"items": ITEMS, "recipes": RECIPES, "jobs": JOBS, "animals": ANIMALS, "resources": RESOURCES, "world": WORLD}


class ConfigError(ValueError):
    pass


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_atomic(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float("inf")


class Config:
    """기본 테이블 + 덮어쓰기 = 실제 게임 값."""

    def __init__(self, data_dir=DATA_DIR, overrides_path=None):
        self.data_dir = Path(data_dir)
        self.overrides_path = Path(overrides_path) if overrides_path else None
        self.history_path = self.overrides_path.with_name("balance_history.json") if self.overrides_path else None
        bal = _read(self.data_dir / "balance.json")
        self.groups = bal["groups"]
        self.schema = {}
        for g in self.groups:
            for it in g["items"]:
                self.schema[it["key"]] = it
        self.defaults_tables = {t: _read(self.data_dir / f"{t}.json")[t] for t in TABLES}
        self.overrides = {"balance": {}, "tables": {}}
        self.history = []
        self.version = 0
        if self.overrides_path and self.overrides_path.exists():
            try:
                self.overrides = self._clean(_read(self.overrides_path))
            except Exception as e:   # 깨진 덮어쓰기 파일 때문에 서버가 못 켜지면 안 된다
                print("밸런스 덮어쓰기 파일을 읽지 못해 기본값으로 시작합니다:", e)
                self.overrides_path.rename(self.overrides_path.with_suffix(".broken"))
        if self.history_path and self.history_path.exists():
            try:
                self.history = _read(self.history_path)
                self.version = self.history[-1]["v"] if self.history else 0
            except Exception:
                self.history = []
        errors = self.validate(self.overrides)
        if errors:
            print("밸런스 덮어쓰기에 문제가 있어 기본값으로 시작합니다:", errors[:5])
            self.overrides = {"balance": {}, "tables": {}}
        self.apply()

    # ── 합치기 ──
    @staticmethod
    def _clean(o):
        return {"balance": dict(o.get("balance") or {}), "tables": {t: dict(v) for t, v in (o.get("tables") or {}).items()}}

    def merged(self, overrides=None):
        o = self.overrides if overrides is None else overrides
        values = {k: it["default"] for k, it in self.schema.items()}
        values.update({k: v for k, v in o["balance"].items() if k in self.schema})
        tables = copy.deepcopy(self.defaults_tables)
        for t, entries in o["tables"].items():
            if t not in tables:
                continue
            for name, entry in entries.items():
                if entry is None:
                    continue
                if t == "world":
                    tables[t][name] = entry
                elif name in tables[t]:
                    tables[t][name] = _deep_merge(tables[t][name], entry)
        return values, tables

    def apply(self):
        """합친 값을 게임이 읽는 dict 들에 넣는다 (같은 객체, 내용만 교체)."""
        values, tables = self.merged()
        B.clear()
        B.update(values)
        for env, key, cast in ENV_OVERRIDES:   # 시험·개발용 환경 변수가 있으면 그 값이 이긴다
            if os.environ.get(env):
                B[key] = cast(os.environ[env])
        for t, live in _LIVE.items():
            live.clear()
            live.update(tables[t])
        SUBSTITUTES.clear()
        for name, it in ITEMS.items():
            if it.get("counts_as"):
                SUBSTITUTES.setdefault(it["counts_as"], []).append(name)
        for ref in list(LISTENERS):
            fn = ref()
            if fn is None:
                LISTENERS.remove(ref)
                continue
            try:
                fn()
            except Exception as e:
                print("밸런스 적용 중 오류:", type(e).__name__, e)

    # ── 검증 ──
    def validate(self, overrides):
        errs = []
        for k, v in overrides.get("balance", {}).items():
            it = self.schema.get(k)
            if not it:
                errs.append(f"모르는 밸런스 값: {k}")
                continue
            if not _is_num(v):
                errs.append(f"{it['label']}: 숫자가 아니다")
                continue
            if v < it["min"] or v > it["max"]:
                errs.append(f"{it['label']}: {it['min']}~{it['max']} 사이여야 한다 (지금 {v})")
            if isinstance(it["default"], int) and not isinstance(it["default"], bool) and v != int(v):
                errs.append(f"{it['label']}: 정수여야 한다")
        if errs:
            return errs
        values, tables = self.merged(overrides)
        if values["tiger.stalk_min"] > values["tiger.stalk_max"]:
            errs.append("호랑이 맴도는 시간: 최소가 최대보다 크다")
        items = tables["items"]
        for name, it in items.items():
            if not isinstance(it.get("desc", ""), str):
                errs.append(f"물건 {name}: 설명은 글자여야 한다")
            if "value" in it and (not _is_num(it["value"]) or it["value"] < 0):
                errs.append(f"물건 {name}: 값은 0 이상 숫자")
            for f in ("fuel", "heal"):
                if f in it and (not _is_num(it[f]) or it[f] < 0):
                    errs.append(f"물건 {name}: {f}는 0 이상 숫자")
            food = it.get("food")
            if food is not None:
                for f in ("hunger", "warmth", "sick_chance", "sick_damage"):
                    if f in food and (not _is_num(food[f]) or food[f] < 0):
                        errs.append(f"물건 {name}: 음식 {f}는 0 이상 숫자")
                if food.get("sick_chance", 0) > 1:
                    errs.append(f"물건 {name}: 배탈 확률은 0~1")
        for name, r in tables["recipes"].items():
            if not _is_num(r.get("time")) or r["time"] <= 0 or r["time"] > 600:
                errs.append(f"제작 {name}: 시간은 0~600초")
            if not isinstance(r.get("need"), dict) or not r["need"]:
                errs.append(f"제작 {name}: 재료가 없다")
                continue
            for item, n in list(r["need"].items()) + [(t, 1) for t in r.get("tools", [])]:
                if item not in items:
                    errs.append(f"제작 {name}: 없는 물건 '{item}'")
                if not isinstance(n, int) or isinstance(n, bool) or n < 1 or n > 99:
                    errs.append(f"제작 {name}: '{item}' 개수는 1~99 정수")
            y = r.get("yield", 1)
            if not isinstance(y, int) or y < 1 or y > 99:
                errs.append(f"제작 {name}: 나오는 개수는 1~99 정수")
            for item, n in r.get("upgrade_need", {}).items():
                if item not in items or not isinstance(n, int) or n < 1 or n > 99:
                    errs.append(f"제작 {name}: 고쳐 짓는 재료 '{item}'가 잘못됐다")
            if r.get("upgrade_from") and r["upgrade_from"] not in tables["recipes"]:
                errs.append(f"제작 {name}: 고쳐 지을 '{r['upgrade_from']}'가 없다")
            for f, lo, hi in (("radius", 0.5, 30), ("cold", 0, 2), ("sleep", 0, 10), ("storm_break", 0, 1)):
                v = r.get("home", {}).get(f)
                if v is not None and (not _is_num(v) or v < lo or v > hi):
                    errs.append(f"제작 {name}: 집 {f}는 {lo}~{hi}")
            if r.get("after") and r["after"] not in tables["recipes"] and r["after"] not in items:
                errs.append(f"제작 {name}: 먼저 알아야 하는 '{r['after']}'가 없다")
        for name, j in tables["jobs"].items():
            for item, n in j.get("pocket", {}).items():
                if item not in items:
                    errs.append(f"직업 {name}: 주머니에 없는 물건 '{item}'")
                if not isinstance(n, int) or n < 0 or n > 99:
                    errs.append(f"직업 {name}: 주머니 '{item}' 개수는 0~99 정수")
            for g in j.get("stall", {}).get("goods", []):
                if g != "*" and g not in items:
                    errs.append(f"직업 {name}: 가판 물건 '{g}'이 물건 테이블에 없다")
            for m in j.get("memories", []):
                if m not in tables["recipes"] or not tables["recipes"][m].get("invent"):
                    errs.append(f"직업 {name}: 발명 기억 '{m}'은 발명 레시피가 아니다")
            for k, v in j.get("perks", {}).items():
                if k == "food_bonus":
                    if not all(i in items and _is_num(x) for i, x in v.items()):
                        errs.append(f"직업 {name}: 음식 보너스가 잘못됐다")
                elif k not in self.schema or not _is_num(v):
                    errs.append(f"직업 {name}: 재능 '{k}'이(가) 잘못됐다")
                else:
                    it = self.schema[k]
                    if v < it["min"] or v > it["max"]:
                        errs.append(f"직업 {name}: 재능 {it['label']}은 {it['min']}~{it['max']}")
        for name, a in tables["animals"].items():
            for f in ("hp", "speed", "notice_walk", "notice_run", "meat", "hide", "pop"):
                if not _is_num(a.get(f)) or a[f] < 0:
                    errs.append(f"동물 {name}: {f}는 0 이상 숫자")
            if _is_num(a.get("pop")) and a["pop"] > 500:
                errs.append(f"동물 {name}: 수는 500 이하")
            if "bone" in a and (not isinstance(a["bone"], int) or a["bone"] < 0):
                errs.append(f"동물 {name}: bone은 0 이상 정수")
            for f in ("meat", "hide", "pop"):
                if f in a and not isinstance(a[f], int):
                    errs.append(f"동물 {name}: {f}는 정수")
        for name, r in tables["resources"].items():
            if r.get("item") not in items:
                errs.append(f"자원 {name}: 없는 물건 '{r.get('item')}'")
            for f in ("time", "regrow"):
                if not _is_num(r.get(f)) or r[f] <= 0:
                    errs.append(f"자원 {name}: {f}는 0보다 큰 숫자")
            if not isinstance(r.get("max"), int) or r["max"] < 1 or r["max"] > 99:
                errs.append(f"자원 {name}: 최대량은 1~99 정수")
        w = tables["world"]
        for item in w.get("extra_pocket", []):
            if item not in items:
                errs.append(f"덤 물건 '{item}'이 물건 테이블에 없다")
        return errs

    # ── 바꾸기 / 이력 / 되돌리기 ──
    def change(self, balance=None, tables=None, memo="", who="관리자", reset=None):
        """balance={key: 값 또는 None(기본값으로)}, tables={table: {name: 항목 또는 None}}.
        검증에 실패하면 ConfigError, 성공하면 새 버전 번호."""
        new = copy.deepcopy(self.overrides)
        for k, v in (balance or {}).items():
            if v is None or (k in self.schema and v == self.schema[k]["default"]):
                new["balance"].pop(k, None)
            else:
                new["balance"][k] = v
        for t, entries in (tables or {}).items():
            if t not in TABLES:
                raise ConfigError(f"모르는 테이블: {t}")
            for name, entry in entries.items():
                if t != "world" and name not in self.defaults_tables[t]:
                    raise ConfigError(f"{t}에 '{name}' 항목이 없다 (새 항목은 data 파일로 추가)")
                cur = new["tables"].setdefault(t, {})
                if entry is None:
                    cur.pop(name, None)
                else:
                    diff = entry if t == "world" else _diff(self.defaults_tables[t][name], entry)
                    if diff in ({}, None) or (t == "world" and entry == self.defaults_tables[t].get(name)):
                        cur.pop(name, None)
                    else:
                        cur[name] = diff
                if not cur:
                    new["tables"].pop(t, None)
        if reset == "all":
            new = {"balance": {}, "tables": {}}
        errs = self.validate(new)
        if errs:
            raise ConfigError("; ".join(errs[:8]))
        return self._commit(new, memo, who)

    def rollback(self, version, who="관리자"):
        if version == 0:
            target = {"balance": {}, "tables": {}}
        else:
            h = next((h for h in self.history if h["v"] == version), None)
            if not h:
                raise ConfigError(f"버전 {version}이 없다")
            target = self._clean(h["after"])
        errs = self.validate(target)
        if errs:
            raise ConfigError("그 버전은 지금 데이터와 맞지 않는다: " + "; ".join(errs[:5]))
        return self._commit(target, f"버전 {version}(으)로 되돌림", who, rollback_to=version)

    def _commit(self, new, memo, who, rollback_to=None):
        before_vals, before_tabs = self.merged()
        after_vals, after_tabs = self.merged(new)
        changes = []
        for k in self.schema:
            if before_vals[k] != after_vals[k]:
                changes.append({"path": k, "label": self.schema[k]["label"], "from": before_vals[k], "to": after_vals[k]})
        for t in TABLES:
            for name in set(before_tabs[t]) | set(after_tabs[t]):
                a, b = before_tabs[t].get(name), after_tabs[t].get(name)
                if a != b:
                    changes.append({"path": f"{t}/{name}", "label": f"{t}: {name}", "from": a, "to": b})
        if not changes:
            return self.version
        self.version += 1
        self.overrides = new
        self.history.append({"v": self.version, "at": time.strftime("%Y-%m-%d %H:%M:%S"), "ts": time.time(),
                             "who": who, "memo": str(memo or "")[:200], "changes": changes,
                             "after": copy.deepcopy(new), "rollback_to": rollback_to})
        del self.history[:-HISTORY_MAX]
        if self.overrides_path:
            _write_atomic(self.overrides_path, self.overrides)
            _write_atomic(self.history_path, self.history)
        self.apply()
        return self.version

    # ── 관리자 화면용 ──
    def describe(self):
        values, tables = self.merged()
        restart = [k for k, it in self.schema.items() if not it.get("live", True) and values[k] != _BOOT.get(k, values[k])]
        return {"version": self.version, "groups": self.groups, "values": values,
                "overridden": sorted(self.overrides["balance"]), "tables": tables, "defaults": self.defaults_tables,
                "table_overridden": {t: sorted(v) for t, v in self.overrides["tables"].items()},
                "needs_restart": restart}

    def export(self):
        values, tables = self.merged()
        return {"exported_at": time.strftime("%Y-%m-%d %H:%M:%S"), "version": self.version,
                "overrides": self.overrides, "balance": values, "tables": tables}


def _deep_merge(base, over):
    if not isinstance(base, dict) or not isinstance(over, dict):
        return copy.deepcopy(over)
    out = copy.deepcopy(base)
    for k, v in over.items():
        if v is None:
            out.pop(k, None)
        elif isinstance(v, dict) and isinstance(out.get(k), dict) and k not in ("need", "pocket", "food_bonus", "upgrade_need"):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _diff(base, new):
    """기본값과 다른 부분만 남긴다 (재료 목록 같은 dict 는 통째로)."""
    if not isinstance(base, dict) or not isinstance(new, dict):
        return None if base == new else copy.deepcopy(new)
    out = {}
    for k, v in new.items():
        if k not in base:
            out[k] = copy.deepcopy(v)
        elif base[k] != v:
            if isinstance(v, dict) and isinstance(base[k], dict) and k not in ("need", "pocket", "food_bonus", "upgrade_need"):
                out[k] = _diff(base[k], v)
            else:
                out[k] = copy.deepcopy(v)
    for k in base:
        if k not in new:
            out[k] = None
    return out


# ── 서버 전체가 함께 쓰는 설정 하나 ──
_BOOT = {}
CONFIG = None


def default_overrides_path():
    p = os.environ.get("SEONSA_BALANCE")
    if p is not None:
        return p or None        # 빈 값이면 덮어쓰기 없이 기본값만 (시험용)
    save = os.environ.get("SEONSA_SAVE")
    base = Path(save).parent if save else ROOT / "save"
    return str(base / "balance_overrides.json")


def load(overrides_path="default"):
    global CONFIG
    CONFIG = Config(DATA_DIR, default_overrides_path() if overrides_path == "default" else overrides_path)
    if not _BOOT:
        _BOOT.update(B)
    return CONFIG


load()
