"""keep.md B(홈) · C(일반 페이지)."""

import hashlib
import json

from .support import FeatureCase, between, feature, model, setUpModule  # noqa: F401

PROMO_TITLE = "Our most excellent bread"


def card_titles(doc, prefix):
    return [t for t, href in doc.links("main") if href and href.startswith(prefix) and href != prefix and t]


class HomeTests(FeatureCase):

    @feature("B01", "히어로 영역에 배경 이미지, 제목, 소개 문구, CTA 문구가 나온다",
             quirk="배경 이미지는 CSS background 라서 글 · 링크로는 보이지 않는다. 제목 · 소개 · CTA 글자만 지킨다")
    def test_B01_hero(self):
        d = self.doc("/")
        self.expect("홈 제목", d.headings("main")[0])
        self.expect("히어로 글", between(d.text("main"), None, PROMO_TITLE))
        self.expect("탭 제목", d.page_title())

    @feature("B02", "CTA는 링크 페이지가 있으면 링크로, 없으면 텍스트로 나온다")
    def test_B02_cta_link_or_text(self):
        d = self.doc("/")
        self.expect("링크가 있을 때 CTA 링크", [l for l in d.links("main") if l[0].startswith("Learn more")])
        self.expect("링크가 있을 때 히어로 글", between(d.text("main"), None, PROMO_TITLE))
        model("base.HomePage").objects.update(hero_cta_link=None)
        d = self.doc("/")
        self.expect("링크가 없을 때 CTA 링크", [l for l in d.links("main") if l[0].startswith("Learn more")])
        self.expect("링크가 없을 때 히어로 글", between(d.text("main"), None, PROMO_TITLE))

    @feature("B03", "프로모 영역에 이미지, 제목, 본문이 나온다")
    def test_B03_promo(self):
        d = self.doc("/")
        first_card = card_titles(d, "/breads/")[0]
        self.expect("프로모 제목 줄", [h for h in d.headings("main") if h[1] == PROMO_TITLE])
        self.expect("프로모 글", between(d.text("main"), PROMO_TITLE, first_card))

    @feature("B04", "추천 섹션 1, 2, 3이 각각 제목과 하위 페이지 카드로 나온다(최대 4개, 3개, 6개)")
    def test_B04_featured_sections(self):
        d = self.doc("/")
        self.expect("섹션 제목", [h for h in d.headings("main") if h[0] == "h2"])
        for prefix in ("/breads/", "/locations/", "/blog/"):
            self.expect(f"{prefix} 카드 글", card_titles(d, prefix))
            self.expect(f"{prefix} 카드 링크", [l for l in d.links("main") if l[1] and l[1].startswith(prefix)
                                                  and l[1] != prefix])
        # 최대 개수를 보려면 글이 6개를 넘어야 한다
        for n in range(2):
            self.add_page("Blog", "blog.BlogPage", title=f"Extra post {n}", slug=f"extra-post-{n}",
                          date_published="2019-04-0%d" % (n + 1), body="[]")
        d = self.doc("/")
        self.expect("블로그 글 8개일 때 카드 글", card_titles(d, "/blog/"))

    @feature("B05", "홈 본문(StreamField)이 있으면 나온다")
    def test_B05_body(self):
        d = self.doc("/")
        text = d.text("main")
        last = card_titles(d, "/blog/")[-1]
        self.expect("마지막 블로그 카드", last)
        self.expect("마지막 카드 뒤의 글", text[text.rindex(last) + len(last):].strip())
        self.expect("본문 안의 링크", [l for l in d.links("main") if l[1] and not l[1].startswith(("/breads/", "/locations/", "/blog/"))])


class StandardPageTests(FeatureCase):

    @feature("C01", "일반 페이지(About)에 제목, 이미지, 소개, 본문 블록이 모두 나온다")
    def test_C01_about(self):
        d = self.doc("/about/")
        self.expect("탭 제목", d.page_title())
        self.expect("제목 줄", d.headings("main"))
        self.expect("본문 글", d.text("main"))
        self.expect("이미지(가로·세로·alt)", d.imgs("main"))

    @feature("C02", "본문 블록 5종이 기존과 같은 모양으로 나온다",
             quirk="제목 블록의 크기를 비워 두면 제목이 통째로 나오지 않는다(원본 템플릿의 if/elif 에 else 가 없다)")
    def test_C02_five_blocks(self):
        Embed = model("wagtailembeds.Embed")
        url = "https://www.youtube.com/watch?v=feature-test"
        Embed.objects.create(url=url, max_width=None, hash=hashlib.md5(url.encode()).hexdigest(),
                             type="video", html='<iframe src="https://embed.example/feature-test"></iframe>',
                             title="Feature test video")
        image = model("wagtailimages.Image").objects.order_by("id").first()
        body = [
            {"type": "heading_block", "value": {"heading_text": "Heading two", "size": "h2"}},
            {"type": "heading_block", "value": {"heading_text": "Heading three", "size": "h3"}},
            {"type": "heading_block", "value": {"heading_text": "Heading four", "size": "h4"}},
            {"type": "heading_block", "value": {"heading_text": "Heading without size", "size": ""}},
            {"type": "paragraph_block", "value": "<p>Plain <b>bold</b> and <i>italic</i> paragraph.</p>"},
            {"type": "image_block", "value": {"image": image.pk, "caption": "Cap text", "attribution": "Attr text"}},
            {"type": "block_quote", "value": {"text": "Quote text here", "attribute_name": "Mary Berry"}},
            {"type": "embed_block", "value": url},
        ]
        page = self.add_page("Welcome to the Wagtail Bakery!", "base.StandardPage", title="All blocks",
                             slug="all-blocks", introduction="Intro line", body=json.dumps(body))
        d = self.doc(page.url)
        self.expect("제목 줄", d.headings("main"))
        self.expect("본문 글", d.text("main"))
        self.expect("본문 서식 태그", d.tags_in("main"))
        self.expect("이미지(가로·세로·alt)", d.imgs("main"))
