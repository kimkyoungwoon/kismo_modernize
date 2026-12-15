"""keep.md H(검색) · I(문의 폼)."""

import json

from django.core import mail

from .support import Doc, FeatureCase, feature, model, model_any, setUpModule  # noqa: F401


def results(doc):
    return [l for l in doc.links("main")]


class SearchTests(FeatureCase):

    @feature("H01", "상단 검색창에서 검색하면 결과 화면으로 간다. 폼이 /search 로 가므로 리다이렉트가 정상 동작한다")
    def test_H01_search_box(self):
        d = self.doc("/")
        self.expect("검색 폼", [f for f in d.form_items if f["role"] == "search"])
        self.expect("검색 입력칸", [{k: i[k] for k in ("name", "type", "placeholder")}
                                   for i in d.input_items if "header" in i["regions"]])
        r = self.client.get("/search?q=bread")
        self.expect("슬래시 없는 주소 상태", r.status_code)
        self.expect("슬래시 없는 주소가 가는 곳", r.get("Location"))
        r = self.client.get("/search?q=bread", follow=True)
        self.expect("따라간 뒤 상태", r.status_code)
        self.expect("따라간 뒤 결과 글", Doc(r.content.decode("utf-8")).text("main"))

    @feature("H02", "검색하면 맞는 글 · 빵 · 매장이 나오고 «Blog post: / Location: / Bread» 라벨과 링크가 붙는다. "
                    "매장은 주소로도, 글 · 빵 · 매장은 본문으로도 검색된다")
    def test_H02_results(self):
        for q in ["bread", "Bread", "yeast", "Reykjavik", "Laugavegur", "Iceland", "soda", "sandwich", "Anadama",
                  "flatbread", "cake", "the", "wild yeast", "bread yeast"]:
            d = self.doc("/search/", data={"q": q})
            self.expect(f"{q} 결과 링크", results(d))
            self.expect(f"{q} 결과 글", d.text("main"))
            self.expect(f"{q} 탭 제목", d.page_title())

    @feature("H03", "공개(live) 페이지만 나온다")
    def test_H03_live_only(self):
        before = {q: results(self.doc("/search/", data={"q": q})) for q in ("bread", "Iceland")}
        self.expect("공개 전 bread", before["bread"])
        Page = model("wagtailcore.Page")
        Page.objects.filter(title__in=["Bread and Circuses", "Anadama", "Hof"]).update(live=False)
        for q in ("bread", "Iceland", "Anadama"):
            self.expect(f"비공개로 바꾼 뒤 {q}", results(self.doc("/search/", data={"q": q})))

    @feature("H04", "10개씩 페이지가 나뉘고 잘못된 ?page= 값은 오류 없이 처리된다")
    def test_H04_pagination(self):
        for i in range(12):
            self.add_page("Blog", "blog.BlogPage", title=f"Quokka loaf {i:02d}", slug=f"quokka-loaf-{i:02d}",
                          date_published="2019-05-01", body="[]")
        for page in ("", "1", "2", "3", "abc", "0", "-1", "99", ""):
            d = self.doc("/search/", data={"q": "quokka", "page": page} if page != "" else {"q": "quokka"})
            self.expect(f"page={page or '(없음)'} 결과", [l[0] for l in results(d)])
            self.expect(f"page={page or '(없음)'} 글", d.text("main")[-80:])

    @feature("H05", "결과가 없으면 «No results found», 검색어가 비어 있으면 «You didn't search for anything!» 이 나온다",
             quirk="공백만 넣은 검색어(q=%20)는 서버 오류(500)가 난다 — DB 검색이 빈 질의를 처리하지 못한다")
    def test_H05_empty(self):
        from django.test import Client
        client = Client(raise_request_exception=False)
        for label, data in {"없는 검색어": {"q": "zzzzqqqq"}, "검색어 없음": {}, "빈 검색어": {"q": ""},
                            "공백 검색어": {"q": " "}}.items():
            r = client.get("/search/", data=data)
            self.expect(f"{label} 상태", r.status_code)
            if r.status_code == 200:
                d = Doc(r.content.decode("utf-8"))
                self.expect(f"{label} 본문 글", d.text("main"))
                self.expect(f"{label} 탭 제목", d.page_title())

    @feature("H06", "검색 질의가 기록(Query hit)되는 동작이 유지된다")
    def test_H06_query_hit(self):
        Query = model_any("wagtailsearch.Query", "wagtailsearchpromotions.Query")
        Daily = model_any("wagtailsearch.QueryDailyHits", "wagtailsearchpromotions.QueryDailyHits")

        def state(q):
            rows = Query.objects.filter(query_string=q)
            return {"질의 수": rows.count(),
                    "조회 합": sum(h.hits for query in rows for h in Daily.objects.filter(query=query))}

        self.expect("검색 전 전체 질의 수", Query.objects.count())
        self.expect("검색 전 bread", state("bread"))
        self.doc("/search/", data={"q": "bread"})
        self.expect("한 번 검색한 뒤 bread", state("bread"))
        self.doc("/search/", data={"q": "bread"})
        self.expect("두 번 검색한 뒤 bread", state("bread"))
        self.doc("/search/", data={"q": "BREAD"})
        self.expect("대문자로 검색한 뒤 bread", state("bread"))
        self.doc("/search/", data={"q": "zzzzqqqq"})
        self.expect("결과 없는 검색도 기록", state("zzzzqqqq"))
        self.doc("/search/")
        self.expect("검색어 없이 열면 기록하지 않는다", Query.objects.count())
        self.expect("기존 질의", sorted(Query.objects.values_list("query_string", flat=True)))


class ContactFormTests(FeatureCase):

    GOOD = {"subject": "Hello bakery", "your_name": "Tester Kim", "your_email": "tester@example.com",
            "purpose": "Feedback", "body": "Nice bread."}

    def _form(self, d):
        return {
            "form": [f for f in d.form_items if f["role"] != "search"],
            "fields": [{k: i[k] for k in ("name", "type", "value")} for i in d.input_items
                       if "main" in i["regions"] and i["name"] != "csrfmiddlewaretoken"],
            "csrf": any(i["name"] == "csrfmiddlewaretoken" for i in d.input_items),
            "selects": d.select_items,
        }

    @feature("I01", "폼 화면에 설정된 필드가 모두 나오고 CSRF 토큰이 포함된다")
    def test_I01_form_fields(self):
        d = self.doc("/contact-us/")
        self.expect("폼", self._form(d))
        self.expect("라벨", [l["text"] for l in d.label_items])
        self.expect("본문 글", d.text("main"))
        self.expect("제목 줄", d.headings("main"))

    @feature("I02", "필수값을 비우고 보내면 오류 문구가 나오고 입력한 값은 유지된다",
             quirk="오류 문구는 «subject» 칸 것만 화면에 나온다(템플릿이 form.subject.errors 만 그린다). 다른 칸을 비우면 오류 문구 없이 다시 보인다")
    def test_I02_required_errors(self):
        cases = {"제목 비움": {**self.GOOD, "subject": ""}, "이름 비움": {**self.GOOD, "your_name": ""},
                 "메일 형식 틀림": {**self.GOOD, "your_email": "not-an-email"},
                 "목적 고르지 않음": {k: v for k, v in self.GOOD.items() if k != "purpose"},
                 "본문 비움": {**self.GOOD, "body": ""}, "모두 비움": {k: "" for k in self.GOOD}}
        before = model("wagtailforms.FormSubmission").objects.count()
        for label, data in cases.items():
            r = self.client.post("/contact-us/", data)
            d = Doc(r.content.decode("utf-8"))
            self.expect(f"{label} 상태", r.status_code)
            self.expect(f"{label} 오류 문구", d.text("alert"))
            self.expect(f"{label} 남은 값", [[i["name"], i["value"]] for i in d.input_items
                                              if "main" in i["regions"] and i["name"] != "csrfmiddlewaretoken"])
            self.expect(f"{label} 본문 글", d.text("main"))
        self.expect("오류일 때 저장 수 변화", model("wagtailforms.FormSubmission").objects.count() - before)
        self.expect("오류일 때 메일 수", len(mail.outbox))

    @feature("I03", "정상 제출하면 감사 화면(관리자가 입력한 감사 문구)이 나온다")
    def test_I03_thank_you(self):
        r = self.client.post("/contact-us/", self.GOOD)
        d = Doc(r.content.decode("utf-8"))
        self.expect("상태", r.status_code)
        self.expect("이동 주소", r.get("Location"))
        self.expect("감사 문구", d.text("main"))
        self.expect("탭 제목", d.page_title())
        self.expect("제목 줄", d.headings("main"))
        self.expect("감사 화면에 폼이 남아 있나", d.form_items and [f for f in d.form_items if f["role"] != "search"])

    @feature("I04", "제출 내용이 DB에 저장되고 설정된 주소로 이메일이 발송된다")
    def test_I04_saved_and_mailed(self):
        Submission = model("wagtailforms.FormSubmission")
        self.expect("제출 전 저장 수", Submission.objects.count())
        self.client.post("/contact-us/", self.GOOD)
        self.expect("제출 뒤 저장 수", Submission.objects.count())
        newest = Submission.objects.order_by("-id").first()
        self.expect("저장된 내용", json.loads(newest.form_data))
        self.expect("저장된 페이지", newest.page.title)
        self.expect("메일 수", len(mail.outbox))
        m = mail.outbox[0]
        self.expect("메일 받는 사람", m.to)
        self.expect("메일 제목", m.subject)
        self.expect("메일 보낸 사람", m.from_email)
        self.expect("메일 본문", m.body)
