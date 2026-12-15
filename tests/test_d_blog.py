"""keep.md D — 블로그."""

from .support import FeatureCase, feature, model, setUpModule  # noqa: F401


def post_links(doc):
    return [l for l in doc.links("main") if l[1] and l[1].startswith("/blog/") and "/tags/" not in l[1] and l[0]]


def tag_links(doc):
    return [l for l in doc.links("main") if l[1] and "/blog/tags/" in l[1]]


class BlogTests(FeatureCase):

    @feature("D01", "글 목록의 순서가 그대로이다(발행일 최신순)")
    def test_D01_order(self):
        d = self.doc("/blog/")
        self.expect("글 제목 순서", [h[1] for h in d.headings("main") if h[0] == "h2"])
        self.expect("글 링크 순서", [l[1] for l in post_links(d)])

    @feature("D02", "각 카드에 이미지, 제목, 소개 15단어 요약, 발행일, 저자(여럿이면 쉼표 구분)가 나온다")
    def test_D02_cards(self):
        d = self.doc("/blog/")
        self.expect("카드 글(제목 · 요약 · 발행일 · 저자)", post_links(d))
        self.expect("카드 이미지(가로·세로·alt)", d.imgs("main"))

    @feature("D03", "목록 위에 전체 태그 목록이 나온다",
             quirk="태그 링크가 끝 슬래시 없는 주소(/blog/tags/<태그>)라서 한 번 리다이렉트된 뒤에 열린다")
    def test_D03_tag_list(self):
        d = self.doc("/blog/")
        self.expect("태그 링크", tag_links(d))

    @feature("D04", "태그를 누르면 /blog/tags/<태그>/ 로 가서 해당 태그의 글만 남고 «Viewing all blog posts by <태그>» 가 나온다",
             quirk="태그 화면에는 페이지(page)가 넘어가지 않아 제목 · 소개 · 태그 목록이 비어 있다")
    def test_D04_tag_filter(self):
        tags = tag_links(self.doc("/blog/"))
        for text, href in tags:
            r = self.client.get(href)
            self.expect(f"{text} 링크 상태(끝 슬래시 없는 주소)", [r.status_code, r.get("Location")])
            d = self.doc(href, follow=True)
            self.expect(f"{text} 글 링크 순서", [l[1] for l in post_links(d)])
            self.expect(f"{text} 글 카드", post_links(d))
            self.expect(f"{text} 본문 글 앞부분", d.text("main")[:100])
            self.expect(f"{text} 탭 제목", d.page_title())
            self.expect(f"{text} 제목 줄", d.headings("main"))
            self.expect(f"{text} 태그 링크 수", len(tag_links(d)))

    @feature("D05", "없는 태그 주소는 안내와 함께 목록으로 되돌아간다")
    def test_D05_unknown_tag(self):
        r = self.client.get("/blog/tags/no-such-tag/", follow=True)
        self.expect("이동 경로", r.redirect_chain)
        self.expect("최종 상태", r.status_code)
        from .support import Doc
        d = Doc(r.content.decode("utf-8"))
        self.expect("안내 문구", d.text("alert"))
        self.expect("목록 글 수", len(post_links(d)))
        r = self.client.get("/blog/tags/", follow=True)
        self.expect("태그 없는 /tags/ 이동 경로", r.redirect_chain)
        self.expect("한 번 더 열면 안내 문구가 남는가", Doc(self.client.get("/blog/").content.decode("utf-8")).text("alert"))

    @feature("D06", "글이 없으면 «Oh, snap…» 안내 문구가 나온다")
    def test_D06_empty(self):
        model("blog.BlogPage").objects.update(live=False)
        d = self.doc("/blog/")
        self.expect("본문 글", d.text("main"))
        self.expect("태그 링크", tag_links(d))
        d = self.doc("/blog/tags/yeast/")
        self.expect("글이 없을 때 태그 화면 글", d.text("main"))

    @feature("D07", "글 상세에서 제목, 부제, 본문, 저자, 태그가 나오고 태그를 누르면 태그 목록으로 간다")
    def test_D07_detail(self):
        for text, href in post_links(self.doc("/blog/")):
            d = self.doc(href)
            self.expect(f"{href} 탭 제목", d.page_title())
            self.expect(f"{href} 제목 줄", d.headings("main"))
            self.expect(f"{href} 본문 글", d.text("main"))
            self.expect(f"{href} 태그 링크", tag_links(d))
            self.expect(f"{href} 저자 이미지(가로·세로·alt)", d.imgs("main"))
            self.expect(f"{href} 브레드크럼", d.links("breadcrumb"))
