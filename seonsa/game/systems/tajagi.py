"""타자기 (칠백여든한째 장 "타자기").

- 발명(invent): 타자기(쇠 1 + 구리 1 + 장작 1 + 한지 1, 돌도끼): 회사 서랍 속 키보드를 떠올려 쇠막대 끝에 구리 활자를 붙이고,
  먹 먹인 천 끈(리본)을 대어 탁탁 두드리면 한지에 또박또박 글자가 찍힌다. 가방에 넣고 다닌다.
- 책 쓰기(book.py): 타자기가 있으면 붓이 없어도 쓰고, 쓰는 시간이 B["tpw.book"]배. 회사원이면 손이 기억해 B["tpw.office"]배 더 빠르다.
- 신문 찍기(sinmun.py): 타자기가 있으면 원고를 쳐서 활자를 빨리 골라 신문이 B["tpw.news"]부 더 나온다.
- 기록: tpw_made(crafting), tpw_books, tpw_news.
"""
from ..config import B

TYPEWRITER = "타자기"


class TajagiSystem:
    COMMANDS = {}

    def tpw_has(self, p):
        return p.has(TYPEWRITER)

    def tpw_book_time(self, p):
        """book_write: 쓰는 시간 배율."""
        if not self.tpw_has(p):
            return 1.0
        k = B["tpw.book"]
        if getattr(p, "job", "") == "회사원":
            k *= B["tpw.office"]
        return k

    def tpw_book_done(self, p):
        """_finish_bookwrite 뒤: 타자기로 쓴 책을 센다."""
        if not self.tpw_has(p):
            return
        p.tpw_books = getattr(p, "tpw_books", 0) + 1
        if p.tpw_books <= 2:
            office = getattr(p, "job", "") == "회사원"
            p.say("타닥타닥 탁, 띵! 줄을 바꿔 가며 또박또박 쳐 내려갔다. "
                  + ("손가락이 아직 자판 자리를 기억한다. 야근하던 그 손이다." if office else "붓으로 쓰는 것보다 훨씬 빠르다."), "good")

    def tpw_news(self, p):
        """news_print: 더 찍는 부수."""
        if not self.tpw_has(p):
            return 0
        n = int(B["tpw.news"])
        p.tpw_news = getattr(p, "tpw_news", 0) + n
        return n
