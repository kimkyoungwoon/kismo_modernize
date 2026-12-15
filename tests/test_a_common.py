"""keep.md A — 공통 화면 요소(메뉴 · 브레드크럼 · 푸터 · 이미지 · 404/500 · 사이트맵)."""

import json
import re

from django.test import Client

from .support import FeatureCase, feature, model, setUpModule, static_sha256, frozen_now  # noqa: F401

PATHS = ["/", "/breads/", "/breads/anadama-bread/", "/locations/", "/blog/", "/gallery/",
         "/contact-us/", "/about/"]


class CommonTests(FeatureCase):

    @feature("A01", "로고 «The Wagtail Bakery»를 누르면 /(홈)로 간다")
    def test_A01_logo_goes_home(self):
        for path in PATHS:
            d = self.doc(path)
            self.expect(f"로고 {path}", d.links("header")[0])
        home = self.doc("/")
        self.expect("홈 탭 제목", home.page_title())
        self.expect("홈 제목", home.headings("main")[0])

    @feature("A02", "상단 메뉴에 in_menu 로 설정된 공개 페이지만 노출된다")
    def test_A02_menu_only_live_in_menu(self):
        self.expect("예제 데이터의 메뉴", self.doc("/").menu_links())
        self.add_page("Welcome to the Wagtail Bakery!", "base.StandardPage", title="Shown promo",
                      slug="shown-promo", show_in_menus=True, live=True, body="[]")
        self.add_page("Welcome to the Wagtail Bakery!", "base.StandardPage", title="Hidden draft",
                      slug="hidden-draft", show_in_menus=True, live=False, body="[]")
        self.add_page("Welcome to the Wagtail Bakery!", "base.StandardPage", title="Not in menu",
                      slug="not-in-menu", show_in_menus=False, live=True, body="[]")
        self.expect("공개·메뉴 표시 페이지만 더해진 메뉴", self.doc("/").menu_links())

    @feature("A03", "하위 메뉴가 있는 항목은 드롭다운이 열린다",
             quirk="드롭다운 여는 단추(caret)가 링크 안에 중첩된 링크(href 없음)로 나온다")
    def test_A03_dropdown(self):
        self.add_page("About", "base.StandardPage", title="Our team", slug="our-team",
                      show_in_menus=True, live=True, body="[]")
        self.add_page("About", "base.StandardPage", title="Draft sub", slug="draft-sub",
                      show_in_menus=True, live=False, body="[]")
        d = self.doc("/")
        self.expect("하위 메뉴가 붙은 메뉴", d.menu_links())
        self.expect("메뉴 글", d.text("menu"))
        self.expect("메뉴에 쓰는 태그", d.tags_in("menu"))

    @feature("A04", "현재 위치한 섹션 메뉴가 active 로 강조된다")
    def test_A04_active_section(self):
        for path in PATHS + ["/blog/tags/yeast/", "/search/?q=bread"]:
            active = [l[0] for l in self.doc(path).menu_links() if l[2]]
            self.expect(f"강조된 메뉴 {path}", active)

    @feature("A05", "좁은 화면에서 ☰ 단추를 누르면 메뉴가 펼쳐지고 다시 누르면 접힌다",
             quirk="누르는 동작 자체는 브라우저 JS 라서 이 테스트가 잡지 못한다. 단추 · 대상 메뉴 · JS 파일만 지킨다")
    def test_A05_hamburger(self):
        d = self.doc("/")
        self.expect("단추", [b for b in d.button_items if "navbar-toggle" in (b.get("class") or "")])
        self.expect("접히는 메뉴가 있다", "main-navigation" in d.ids)
        self.expect("스크립트", {s: static_sha256(s) for s in d.script_srcs if "/js/" in s})
        self.expect("읽는 사람용 글", [t for regs, t in d.texts if "sr-only" in t or "Toggle navigation" in t])

    @feature("A06", "브레드크럼이 홈을 제외한 하위 페이지에서 조상 경로로 표시된다")
    def test_A06_breadcrumbs(self):
        for path in PATHS + ["/blog/tags/yeast/"]:
            d = self.doc(path)
            self.expect(f"{path} 링크", d.links("breadcrumb"))
            self.expect(f"{path} 글", d.text("breadcrumb"))

    @feature("A07", "푸터 문구는 DB의 FooterText 내용이 서식 그대로 나온다")
    def test_A07_footer(self):
        for path in ["/", "/about/", "/blog/"]:
            d = self.doc(path)
            self.expect(f"{path} 푸터 글", d.text("footer"))
            self.expect(f"{path} 푸터 링크", d.links("footer"))
            self.expect(f"{path} 푸터 서식 태그", d.tags_in("footer"))
        FooterText = model("base.FooterText")
        FooterText.objects.update(body="<p>New <b>bold</b> and <i>italic</i> line</p>")
        d = self.doc("/")
        self.expect("바꾼 문구", d.text("footer"))
        self.expect("바꾼 문구 서식 태그", d.tags_in("footer"))

    @feature("A08", "이미지가 지정된 크기와 크롭(fill-…)으로 깨짐 없이 렌더링된다")
    def test_A08_image_sizes(self):
        breads = self.doc("/breads/")
        first_bread = [l[1] for l in breads.links("main") if l[1] and l[1].startswith("/breads/") and l[1] != "/breads/"][0]
        blog = self.doc("/blog/")
        first_post = [l[1] for l in blog.links("main") if l[1] and l[1].startswith("/blog/") and "/tags/" not in l[1]][0]
        for path in ["/", "/blog/", "/breads/", "/locations/", "/gallery/", "/about/", first_bread, first_post]:
            self.expect(f"{path} 이미지(가로·세로·alt)", self.doc(path).imgs("main"))

    @feature("A09", "없는 주소는 404 화면, 서버 오류는 500 화면이 나온다",
             quirk="500 은 위도·경도가 깨진 매장 페이지로 일으킨다(원본이 그 값을 그대로 쪼개다 오류가 난다)")
    def test_A09_404_and_500(self):
        response = self.client.get("/no-such-page/")
        d = self.doc("/no-such-page/", status=404)
        self.expect("404 상태", response.status_code)
        self.expect("404 탭 제목", d.page_title())
        self.expect("404 본문", d.text("main"))
        self.expect("404 메뉴", d.menu_links())
        broken = self.add_page("Locations", "locations.LocationPage", title="Broken place", slug="broken-place",
                               lat_long="1,2", address="x", body="[]")
        type(broken).objects.filter(pk=broken.pk).update(lat_long="not-a-coordinate")  # 검증을 피해 깨진 값을 넣는다
        client = Client(raise_request_exception=False)
        with frozen_now():
            r = client.get("/locations/broken-place/")
        self.expect("500 상태", r.status_code)
        body = r.content.decode("utf-8")
        self.expect("500 글", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip())

    @feature("A10", "/sitemap.xml 이 공개 페이지 URL을 담아 응답한다")
    def test_A10_sitemap(self):
        r = self.client.get("/sitemap.xml")
        self.expect("상태", r.status_code)
        self.expect("형식", r["Content-Type"])
        xml = r.content.decode("utf-8")
        self.expect("주소 목록", re.findall(r"<loc>(.*?)</loc>", xml))
        self.expect("수정일 목록", re.findall(r"<lastmod>(.*?)</lastmod>", xml))
        model("wagtailcore.Page").objects.filter(title="Gallery").update(live=False)
        xml = self.client.get("/sitemap.xml").content.decode("utf-8")
        self.expect("갤러리를 비공개로 바꾼 뒤 주소 목록", re.findall(r"<loc>(.*?)</loc>", xml))
