"""keep.md J(외부 연동 API) · K(데이터)."""

import json
import os
from urllib.parse import urlsplit

from django.conf import settings

from .support import Doc, FeatureCase, MEDIA_TMP, feature, model, setUpModule  # noqa: F401


class ApiTests(FeatureCase):

    def api(self, path, status=200):
        r = self.client.get(path)
        self.assertEqual(r.status_code, status, f"{path} → {r.status_code}")
        return json.loads(r.content.decode("utf-8"))

    def all_items(self, base):
        items, offset = [], 0
        while True:
            body = self.api(f"{base}{'&' if '?' in base else '?'}limit=20&offset={offset}")
            items += body["items"]
            offset += 20
            if offset >= body["meta"]["total_count"]:
                return items

    def api_any(self, path):
        r = self.client.get(path)
        try:
            body = json.loads(r.content.decode("utf-8"))
        except ValueError:
            body = Doc(r.content.decode("utf-8")).all_text()  # JSON 이 아닌 응답은 화면 글로
        return {"상태": r.status_code, "형식": r["Content-Type"], "본문": body}

    @feature("J01", "/api/v2/pages/ 는 200으로 응답하며 응답 JSON의 항목 이름(키)과 값이 그대로다")
    def test_J01_pages_list(self):
        r = self.client.get("/api/v2/pages/")
        self.expect("상태", r.status_code)
        self.expect("형식", r["Content-Type"])
        body = json.loads(r.content.decode("utf-8"))
        self.expect("전체 응답", body)
        self.expect("meta.total_count", body["meta"]["total_count"])
        self.expect("항목 키", sorted({k for item in body["items"] for k in item}))
        self.expect("항목 meta 키", sorted({k for item in body["items"] for k in item["meta"]}))

    @feature("J02", "목록 조회 파라미터가 동작한다: type · fields · limit · offset · order · search · child_of · slug")
    def test_J02_list_parameters(self):
        breads_id = self.api("/api/v2/pages/?slug=breads")["items"][0]["id"]
        queries = ["type=blog.BlogPage", "type=breads.BreadPage&fields=origin,bread_type",
                   "type=blog.BlogPage&fields=date_published,tags,introduction",
                   "fields=title,slug,search_description", "fields=*", "fields=_,title",
                   "limit=5", "limit=5&offset=5", "limit=5&offset=28", "limit=0", "limit=1000", "offset=40",
                   "order=title", "order=-title", "order=-id", "order=first_published_at",
                   "search=bread", "search=yeast&type=blog.BlogPage", "search=zzzzqqqq",
                   f"child_of={breads_id}", f"child_of={breads_id}&limit=3&order=title", "child_of=999999",
                   "slug=about", "slug=nope", "slug=wild-yeast&type=blog.BlogPage&fields=tags",
                   "type=nope.Nope", "foo=bar", "fields=nope", "order=nope", "locale=en", "show_in_menus=true",
                   "type=locations.LocationPage&fields=address,lat_long"]
        for q in queries:
            self.expect(q, self.api_any("/api/v2/pages/?" + q))

    @feature("J03", "상세 /api/v2/pages/<id>/ 가 같은 형태로 나온다(origin · bread_type · address · lat_long · 본문 블록 구조)")
    def test_J03_detail(self):
        listing = self.all_items("/api/v2/pages/")
        for item in listing:
            self.expect(f"{item['id']} {item['title']}", self.api_any(f"/api/v2/pages/{item['id']}/"))

    @feature("J04", "/api/v2/images/ 와 /api/v2/documents/ 두 엔드포인트도 동작한다. 이미지의 download_url 이 유효하다")
    def test_J04_images_documents(self):
        images = self.api("/api/v2/images/?limit=20")
        self.expect("이미지 목록 첫 쪽", images)
        image_items = self.all_items("/api/v2/images/")
        self.expect("이미지 전체 id · 제목", [[i["id"], i["title"]] for i in image_items])
        first = images["items"][0]["id"]
        detail = self.api(f"/api/v2/images/{first}/")
        self.expect("이미지 상세", detail)
        files = {}
        for item in image_items:
            d = self.api(f"/api/v2/images/{item['id']}/")
            path = urlsplit(d["meta"]["download_url"]).path
            rel = path[len(settings.MEDIA_URL):] if path.startswith(settings.MEDIA_URL) else path
            files[str(item["id"])] = [path, os.path.exists(os.path.join(MEDIA_TMP, rel))]
        self.expect("download_url 과 파일이 있는가", files)
        self.expect("이미지 필드 지정", self.api_any("/api/v2/images/?fields=width,height,tags&limit=3"))
        self.expect("문서 목록", self.api_any("/api/v2/documents/"))
        self.expect("문서 필드 지정", self.api_any("/api/v2/documents/?fields=title,tags"))

    @feature("J05", "없는 id 는 404 JSON 으로 응답한다")
    def test_J05_not_found(self):
        for path in ("/api/v2/pages/999999/", "/api/v2/images/999999/", "/api/v2/documents/999999/",
                     "/api/v2/pages/abc/", "/api/v2/nope/"):
            self.expect(path, self.api_any(path))

    @feature("J06", "detail_url · html_url 의 호스트 · 경로가 바뀌지 않는다")
    def test_J06_urls(self):
        listing = self.all_items("/api/v2/pages/")
        rows = {}
        for item in listing:
            m = item["meta"]
            rows[str(item["id"])] = {k: [urlsplit(m[k]).scheme, urlsplit(m[k]).netloc, urlsplit(m[k]).path]
                                     for k in ("detail_url", "html_url") if m.get(k)}
        self.expect("주소 조각", rows)
        img = self.api("/api/v2/images/?limit=1")["items"][0]["meta"]
        self.expect("이미지 detail_url 조각", [urlsplit(img["detail_url"]).netloc, urlsplit(img["detail_url"]).path])
        self.expect("host 헤더가 다를 때 detail_url", self.client.get("/api/v2/pages/?limit=1",
                    HTTP_HOST="shop.example.org").json()["items"][0]["meta"]["detail_url"])


class DataTests(FeatureCase):

    @feature("K01", "페이지 트리(제목 · 슬러그 · 경로 · 공개 상태 · 발행일)와 본문 블록이 그대로 있다")
    def test_K01_pages(self):
        Page = model("wagtailcore.Page")
        rows = []
        for p in Page.objects.order_by("path"):
            spec = p.specific
            body = getattr(spec, "body", None)
            rows.append([p.id, p.title, p.slug, p.path, p.depth, p.live, p.show_in_menus, p.url_path,
                         p.content_type.app_label + "." + p.content_type.model,
                         p.first_published_at.isoformat() if p.first_published_at else None,
                         _strip_ids(body.stream_block.get_prep_value(body)) if hasattr(body, "stream_block") else None])
        self.expect("페이지 수", len(rows))
        self.expect("종류별 수", {k: sum(1 for r in rows if r[8] == k) for k in sorted({r[8] for r in rows})})
        self.expect("페이지 행(id · 제목 · 슬러그 · 경로 · 깊이 · 공개 · 메뉴 · url_path · 종류 · 최초 발행 · 본문)", rows)

    @feature("K02", "이미지와 컬렉션, 렌디션이 그대로 보인다")
    def test_K02_images(self):
        Image, Collection = model("wagtailimages.Image"), model("wagtailcore.Collection")
        self.expect("이미지 수", Image.objects.count())
        self.expect("이미지 행(id · 제목 · 파일 · 크기 · 컬렉션 · 태그)",
                    [[i.id, i.title, i.file.name, i.width, i.height, i.collection.name,
                      sorted(t.name for t in i.tags.all())] for i in Image.objects.order_by("id")])
        self.expect("컬렉션", [[c.name, c.depth, Image.objects.filter(collection=c).count()]
                              for c in Collection.objects.order_by("path")])
        renditions = {}
        for image in Image.objects.order_by("id")[:5]:
            for spec in ("fill-1920x600", "fill-850x450-c50", "fill-180x180-c100", "width-500"):
                r = image.get_rendition(spec)
                renditions[f"{image.id} {spec}"] = [r.width, r.height, os.path.exists(os.path.join(MEDIA_TMP, r.file.name))]
        self.expect("렌디션(가로 · 세로 · 파일 있음)", renditions)

    @feature("K03", "태그, 저자, 원산지, 종류, 재료, 영업시간, 푸터 문구, 폼 제출 데이터가 유지된다")
    def test_K03_related_data(self):
        def rows(label, *fields):
            return list(model(label).objects.order_by("id").values_list(*fields))

        self.expect("태그", rows("taggit.Tag", "id", "name", "slug"))
        self.expect("저자", [[p.id, str(p), p.job_title] for p in model("base.People").objects.order_by("id")])
        self.expect("원산지", rows("breads.Country", "id", "title"))
        self.expect("빵 종류", rows("breads.BreadType", "id", "title"))
        self.expect("재료", rows("breads.BreadIngredient", "id", "name"))
        self.expect("영업시간", [[h.location.title, h.day, str(h.opening_time), str(h.closing_time), h.closed]
                              for h in model("locations.LocationOperatingHours").objects.order_by("id")])
        self.expect("푸터 문구", rows("base.FooterText", "id", "body"))
        self.expect("폼 제출", [[s.page.title, json.loads(s.form_data)] for s in
                              model("wagtailforms.FormSubmission").objects.order_by("id")])
        self.expect("폼 필드", [[f.page.title, f.label, f.field_type, f.required, f.choices]
                             for f in model("base.FormField").objects.order_by("id")])
        Query = _query_model()
        self.expect("검색 질의", sorted(Query.objects.values_list("query_string", flat=True)))

    @feature("K04", "업로드된 미디어 파일 경로가 그대로 유효하다")
    def test_K04_media_paths(self):
        Image = model("wagtailimages.Image")
        self.expect("이미지 파일 경로와 파일 있음", [[i.file.name, os.path.exists(os.path.join(MEDIA_TMP, i.file.name))]
                                                for i in Image.objects.order_by("id")])
        self.expect("이미지 주소", [i.file.url for i in Image.objects.order_by("id")[:3]])


def _strip_ids(value):
    """블록 id 는 저장된 값이 없으면 읽을 때마다 새로 만들어진다. 비교에서 뺀다."""
    if isinstance(value, list):
        return [_strip_ids(v) for v in value]
    if isinstance(value, dict):
        return {k: _strip_ids(v) for k, v in value.items() if k != "id"}
    return value


def _query_model():
    from .support import model_any
    return model_any("wagtailsearch.Query", "wagtailsearchpromotions.Query")
