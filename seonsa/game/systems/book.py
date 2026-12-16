"""책과 먹 (백서른째 장 "책").

- **먹**(숯 1, 물 토기 → 먹 2, 토기는 돌려받는다)과 **붓**(나뭇가지 1, 마른풀 1)을 만든다.
- **책꽂이**(Struct, place "library"): 마을 사람이 함께 쓰는 책 자리. 짐(inv)에 적힌 책 이름 = 레시피 이름 (값 = 쓴 사람 id).
- 책 쓰기(book_write{id, r}): 책꽂이 곁(B["book.reach"]m)에서, 손에 익힌(mastered) 것만. 한지 B["book.paper"]장, 먹 1, 붓(닳지 않음).
  B["book.write_time"]초 걸린다 (FINISH "bookwrite").
- 책 읽기(book_read{id, r}): 책꽂이 곁에서, 모르는 것을 B["book.read_time"]초 읽으면 만드는 법을 안다 (발명품도). 마주 가르치지 않아도 앎이 퍼진다.
  쓴 사람이 기뻐한다 (book_readers).
- 기록: books_written, books_read, book_readers.
"""
from ..config import B, RECIPES

SHELF = "책꽂이"


class BookSystem:
    COMMANDS = {
        "book_write": ("_cmd_book_write", True),
        "book_read": ("_cmd_book_read", True),
    }

    def _book_shelf(self, p, sid):
        s = self._struct_near(p, sid, B["book.reach"])
        return s if s and s.kind == SHELF else None

    def _cmd_book_write(self, p, msg):
        s, r = self._book_shelf(p, msg.get("id")), msg.get("r")
        if not s:
            return p.say("책꽂이 곁에서 쓴다.")
        if r not in RECIPES or r not in getattr(p, "mastered", set()):
            return p.say("손에 익힌 것만 글로 옮길 수 있다.")
        if r in s.inv:
            return p.say(f"'{r}' 책은 이미 꽂혀 있다.")
        need = int(B["book.paper"])
        if p.inv.get("한지", 0) < need or not p.has("먹") or (not p.has("붓") and not p.has("황모붓") and not self.tpw_has(p)):
            return p.say(f"한지 {need}장, 먹, 붓(또는 타자기)이 있어야 쓴다.")
        self._set_action(p, "bookwrite", B["book.write_time"] * self.tpw_book_time(p), {"sid": s.id, "r": r})   # 타자기 (tajagi.py)

    def _finish_bookwrite(self, p, a):
        s, r = self.structs.get(a["sid"]), a["r"]
        need = int(B["book.paper"])
        if not s or r in s.inv or p.inv.get("한지", 0) < need or not p.has("먹"):
            return
        p.take("한지", need)
        p.take("먹", 1)
        s.inv[r] = p.id
        self.structs_changed = True
        p.books_written = getattr(p, "books_written", 0) + 1
        self.tpw_book_done(p)   # 타자기 (tajagi.py)
        p.say(f"먹을 갈아 한지에 '{r}' 만드는 법을 그림과 글로 적어 엮었다. 책꽂이에 꽂아 두면 누구든 읽고 배운다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 책꽂이에 '{r}' 책을 꽂았다.", s.x, s.y)

    def _cmd_book_read(self, p, msg):
        s, r = self._book_shelf(p, msg.get("id")), msg.get("r")
        if not s:
            return p.say("책꽂이 곁에서 읽는다.")
        if r not in s.inv:
            return p.say("그런 책은 없다.")
        if r in p.knows:
            return p.say("이미 아는 것이다.")
        k = self.fly_read_k(p)
        self._set_action(p, "bookread", B["book.read_time"] * k, {"sid": s.id, "r": r, "fly": k < 1.0})

    def _finish_bookread(self, p, a):
        s, r = self.structs.get(a["sid"]), a["r"]
        if not s or r not in s.inv or r in p.knows:
            return
        p.knows.add(r)
        p.books_read = getattr(p, "books_read", 0) + 1
        p.say(f"'{r}' 책을 한 장 한 장 넘겼다. 그림이 또렷해 어떻게 만드는지 알겠다!", "good")
        self.fly_read_note(p, a)
        w = self.people.get(s.inv[r])
        if w is not None and w is not p:
            w.book_readers = getattr(w, "book_readers", 0) + 1
            if w.active and not w.bot:
                w.out.append({"k": "good", "m": f"{self.label_for(w, p)}이(가) 내가 쓴 '{r}' 책을 읽고 배웠다."})
