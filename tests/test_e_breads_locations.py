"""keep.md E(빵) · F(매장) · G(갤러리)."""

import datetime as dt

from .support import Doc, FeatureCase, between, feature, frozen_now, model, setUpModule  # noqa: F401

OPEN = "This location is currently open"
CLOSED = "Sorry, this location is currently closed"


def bread_links(doc):
    return [l for l in doc.links("main") if l[1] and l[1].startswith("/breads/") and l[1] != "/breads/" and l[0]]


class BreadTests(FeatureCase):

    def _add_breads(self, n):
        for i in range(n):
            self.add_page("Breads", "breads.BreadPage", title=f"Zed bread {i}", slug=f"zed-bread-{i}",
                          introduction="extra", body="[]",
                          first_published_at=dt.datetime(2020, 1, 1 + i, 12, 0, tzinfo=dt.timezone.utc))

    @feature("E01", "빵 목록은 최초 발행일 최신순이고 12개씩 페이지가 나뉜다. 잘못된 ?page= 는 오류 없이 처리된다",
             quirk="쪽 이동 링크가 ?page=&page=N 모양이고, 쪽 표시는 빵이 둘 이상이면 항상 나온다(쪽 수가 아니라 빵 수로 센다)")
    def test_E01_list_order_and_pages(self):
        d = self.doc("/breads/")
        self.expect("예제 데이터 빵 순서", [h[1] for h in d.headings("main") if h[0] == "h2"])
        self.expect("예제 데이터 쪽 표시", [l for l in d.links("main") if "page" in (l[1] or "")])
        self.expect("예제 데이터 쪽 표시 글", d.text("main")[-40:])
        self._add_breads(2)
        for query in ("", "?page=1", "?page=2", "?page=abc", "?page=99", "?page=0", "?page=-1", "?page="):
            d = self.doc("/breads/" + query)
            self.expect(f"13개일 때 {query or '(없음)'} 빵 순서", [h[1] for h in d.headings("main") if h[0] == "h2"])
            self.expect(f"13개일 때 {query or '(없음)'} 쪽 링크", [l for l in d.links("main") if "page" in (l[1] or "")
                                                                or l[0] in ("previous", "next")])
            self.expect(f"13개일 때 {query or '(없음)'} 쪽 글", d.text("main")[-60:])

    @feature("E02", "빵 상세에 원산지, 종류, 재료 목록, 이미지, 소개, 본문이 나온다. 값이 없으면 해당 항목은 숨겨진다")
    def test_E02_detail(self):
        for text, href in bread_links(self.doc("/breads/")):
            d = self.doc(href)
            self.expect(f"{href} 제목 줄", d.headings("main"))
            self.expect(f"{href} 본문 글", d.text("main"))
            self.expect(f"{href} 이미지", d.imgs("main"))
        Ingredient = model("breads.BreadIngredient")
        flour, water = Ingredient.objects.create(name="Flour"), Ingredient.objects.create(name="Water")
        full = self.add_page("Breads", "breads.BreadPage", title="Full bread", slug="full-bread", body="[]",
                             introduction="has everything",
                             origin=model("breads.Country").objects.first(),
                             bread_type=model("breads.BreadType").objects.get(title="Flatbread"))
        full.ingredients.add(flour, water)
        full.save()
        bare = self.add_page("Breads", "breads.BreadPage", title="Bare bread", slug="bare-bread", body="[]")
        for page in (full, bare):
            d = self.doc(page.url)
            self.expect(f"값 {page.title} 본문 글", d.text("main"))
            self.expect(f"값 {page.title} 제목 줄", d.headings("main"))
        d = self.doc("/breads/")
        self.expect("목록의 값 있는/없는 빵", [l for l in d.links("main") if l[0] in ("Full bread", "Bare bread")
                                                  or l[0].startswith(("Full bread", "Bare bread"))])


class LocationTests(FeatureCase):

    def _status(self, doc):
        text = doc.text("main")
        return OPEN if OPEN in text else CLOSED if CLOSED in text else "(문구 없음)"

    @feature("F01", "매장 목록이 제목순으로 나온다")
    def test_F01_list(self):
        with frozen_now():
            d = self.doc("/locations/")
        self.expect("매장 제목 순서", [h[1] for h in d.headings("main") if h[0] == "h1"])
        self.expect("목록 링크", d.links("main"))
        self.expect("목록 글", d.text("main"))
        self.expect("목록 이미지", d.imgs("main"))

    @feature("F02", "매장 상세에 요일별 영업시간이 나온다. 휴무일은 휴무, 시간이 있으면 «여는 시각 - 닫는 시각»")
    def test_F02_hours(self):
        with frozen_now():
            paths = [l[1] for l in self.doc("/locations/").links("main")
                     if l[1] and l[1].startswith("/locations/") and l[1] != "/locations/" and l[0]]
            for href in paths:
                d = self.doc(href)
                text = d.text("main")
                self.expect(f"{href} 영업시간 글", between(text, "Opening hours", "Address"))
                self.expect(f"{href} 제목 줄", d.headings("main"))

    @feature("F03", "영업 상태 문구(영업 중 / 영업 종료)가 현재 요일과 시각 기준으로 맞게 나온다",
             quirk="화요일 · 목요일은 하루 종일 «closed» 로 나온다(요일 선택값이 TUES · THUR 인데 비교는 TUE · THU)")
    def test_F03_open_status(self):
        with frozen_now():
            paths = [l[1] for l in self.doc("/locations/").links("main")
                     if l[1] and l[1].startswith("/locations/") and l[1] != "/locations/" and l[0]]
        moments = {
            "월 12:00": dt.datetime(2019, 4, 1, 12, 0),
            "월 06:30": dt.datetime(2019, 4, 1, 6, 30),
            "월 18:00(닫는 시각 정각)": dt.datetime(2019, 4, 1, 18, 0),
            "월 18:01": dt.datetime(2019, 4, 1, 18, 1),
            "월 08:00(여는 시각 정각)": dt.datetime(2019, 4, 1, 8, 0),
            "화 12:00": dt.datetime(2019, 4, 2, 12, 0),
            "수 07:00": dt.datetime(2019, 4, 3, 7, 0),
            "수 12:00": dt.datetime(2019, 4, 3, 12, 0),
            "목 10:00": dt.datetime(2019, 4, 4, 10, 0),
            "금 12:00": dt.datetime(2019, 4, 5, 12, 0),
            "토 10:00": dt.datetime(2019, 4, 6, 10, 0),
            "일 10:00": dt.datetime(2019, 4, 7, 10, 0),
            "일 23:59": dt.datetime(2019, 4, 7, 23, 59),
        }
        for label, moment in moments.items():
            with frozen_now(moment):
                self.expect(label, {h: self._status(self.doc(h)) for h in paths})

    @feature("F04", "주소가 나오고, 위도·경도로 Google 지도가 표시되며 지도 마커 제목이 매장명이다")
    def test_F04_address_and_map(self):
        with frozen_now():
            paths = [l[1] for l in self.doc("/locations/").links("main")
                     if l[1] and l[1].startswith("/locations/") and l[1] != "/locations/" and l[0]]
            for href in paths:
                response = self.client.get(href)
                d = Doc(response.content.decode("utf-8"))
                script = " ".join(" ".join(d.script_texts).split())
                self.expect(f"{href} 주소 글", between(d.text("main"), "Address", None))
                self.expect(f"{href} 지도 스크립트", script)
                self.expect(f"{href} 지도 불러오는 주소", [s for s in d.script_srcs if "maps.googleapis" in s])


class GalleryTests(FeatureCase):

    @feature("G01", "선택한 컬렉션의 이미지가 갤러리로 나온다. 컬렉션이 비어 있어도 오류가 나지 않는다",
             quirk="갤러리 템플릿의 반복문 끝에 빈 {{ image.title }} 이 있어 아무것도 안 나온다(화면에는 영향 없음)")
    def test_G01_gallery(self):
        d = self.doc("/gallery/")
        self.expect("제목 줄", d.headings("main"))
        self.expect("본문 글", d.text("main"))
        self.expect("이미지(가로·세로·alt)", d.imgs("main"))
        Collection = model("wagtailcore.Collection")
        empty = Collection.get_first_root_node().add_child(name="Empty shelf")
        model("base.GalleryPage").objects.update(collection=empty)
        r = self.client.get("/gallery/")
        self.expect("빈 컬렉션 상태", r.status_code)
        d = Doc(r.content.decode("utf-8"))
        self.expect("빈 컬렉션 본문 글", d.text("main"))
        self.expect("빈 컬렉션 이미지", d.imgs("main"))
        model("base.GalleryPage").objects.update(collection=None)
        r = self.client.get("/gallery/")
        self.expect("컬렉션 없음 상태", r.status_code)
        self.expect("컬렉션 없음 이미지", Doc(r.content.decode("utf-8")).imgs("main"))
