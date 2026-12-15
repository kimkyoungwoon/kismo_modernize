# 문제 기록 (초안) — Wagtail 8.1 · Django 6 · Python 3.12

`notes/gap.md`의 차이 분석 33줄 중 **올리기를 막는 줄**과 **`notes/keep.md`의 기능을 깨뜨릴 수 있는 줄**만 문제로 묶었다.
무엇을 올릴지는 고른다. 올릴 문제는 `[ ]`를 `[x]`로 바꾼다.

- 문제 17건(PR-01~PR-17)에 gap.md 줄 23개가 들어가고, 올리지 않은 줄이 10개다. 합쳐서 gap.md 33줄이 모두 어디에 속하는지 맨 아래 "줄 대응 확인"에 적었다.
- 확인은 gap.md의 구분을 따른다. **추측**은 직접 확인하지 못한 것이다.
- 확인 방법은 전부 사용자가 직접 해 보는 방법이다. 설치나 수정이 필요한 것은 "올린 뒤"에 한다고 적었다.
- 비교 기준: 올리기 **전에** `keep.md` 3부대로 API 응답, 각 화면 HTML, 검색 결과를 저장해 둔다. 아래 "기준 대비"는 이 저장본과 비교한다는 뜻이다. 기준 수치: 페이지 30(빵 11), 이미지 37, 문서 0, 검색 질의 3, 문의 제출 1.

## 함께 풀어야 하는 묶음

| 묶음 | 문제 | 이유 |
|---|---|---|
| A. 실행 환경 | PR-01, PR-02 | Python·Django·Wagtail는 서로 지원하는 범위가 겹쳐야 하고, 한 단계씩만 올릴 수 있다. 한쪽을 먼저 올리면 다른 쪽이 안 돈다. |
| B. Wagtail 5.0 단계 | PR-06, PR-07, PR-08, PR-09 | 5.0에서 한꺼번에 제거·이동되는 항목이다. 같은 단계에서 같이 고치지 않으면 기동이나 `migrate`가 실패한다. PR-06과 PR-09는 같은 마이그레이션 파일을 건드린다. |
| C. 6.0 단계의 관리자·검색 | PR-05, PR-10, PR-16 | modeladmin 제거(6.0), ES 백엔드 제거(6.0), 검색 설정 변경은 같은 단계의 검색·설정 변경이다. |
| D. 본문 렌더링 | PR-09, PR-11, PR-12 | 본문을 JSON으로 바꾼 뒤 `self` 템플릿이 값을 못 읽으면 본문이 사라진다. 변환 후 화면으로 같이 확인해야 한다. |
| E. 운영 배포 | PR-01, PR-14, PR-15, PR-16 | Dockerfile의 Python 판, 저장소 설정, 운영 패키지 핀이 한 번에 맞아야 컨테이너가 뜬다. |
| F. 기동 연쇄 | PR-03, PR-04, PR-05, PR-06, PR-07 | 하나라도 임포트에 실패하면 사이트 전체가 안 뜬다. 어느 줄이 원인인지 가리려면 한 단계에 하나씩 고쳐야 한다. |

---

## 실행 환경

### PR-01 · Python을 3.12로 올린다 — 막음
- [ ] 올림
- **내용**: 실행 환경이 3.9~3.10으로 고정이다. Wagtail 8.1.1은 3.11 이상, Django 6.0은 3.12 이상이어야 한다.
- **근거**: gap.md P1. `Dockerfile:1,33`(3.9), `runtime.txt:1`(3.10.2), venv 3.10.22(`pip list`와 실행 로그).
- **영향 기능**: 전부.
- **확인**: 확인(코드와 PyPI).
- **완료 상태**: `Dockerfile`, `runtime.txt`, 개발용 가상환경이 모두 3.12.x이고, 3.12에서 `manage.py check`가 통과한다.
- **확인 방법**: `py -3.12 --version`, `.\.venv\Scripts\python.exe --version`, `Dockerfile`의 `FROM`·`python3.9` 줄 검색, 올린 뒤 `.\.venv\Scripts\python.exe manage.py check`.
- **얽힘**: 묶음 A·E. 단계별로 3.10 → 3.11(Wagtail 5.0) → 3.12(Wagtail 6.0)로 올라가는 순서가 PR-02와 맞아야 한다.

### PR-02 · 패키지 핀 해제와 단계별 올림 경로 — 막음
- [ ] 올림
- **내용**: `wagtail>=2.16,<2.17`, `Django>=4.0,<4.1` 핀이 8.1을 막는다. 설치된 의존(modelcluster 5.3, taggit 2.1.0, treebeard 4.7.1, DRF 3.15.1, django-filter 21.1, Willow 1.4.1, draftjs_exporter 2.1.7, beautifulsoup4 4.9.3)이 모두 8.1.1 요구보다 낮다. 신규 의존 7개가 늘어난다. 지원표상 Wagtail 3.0 → 4.0 → 5.0 → 6.0 → 7.x → 8.x로 한 단계씩 올려야 하고, 읽지 못한 노트(4.1, 4.2, 5.1, 5.2, 6.1~6.4, 7.1~7.4, 8.0.x)의 변경은 이 기록에 없다.
- **근거**: gap.md P2, P3. `requirements/base.txt:1,3`, `pip list`, PyPI wagtail 8.1.1 `requires_dist`, Wagtail 지원표.
- **영향 기능**: 전부.
- **확인**: 확인(핀·요구 판) / 단계 순서는 표에서 도출한 것이고 실제로 돌려 보지 않았다.
- **완료 상태**: `requirements/`가 Wagtail 8.1.x와 Django 6.0.x를 허용하고, 설치 후 `pip check`가 충돌 없음을 낸다. 각 단계에서 `manage.py check`, `makemigrations --check`, `migrate`가 통과한다.
- **확인 방법**: 올린 뒤 `pip list`에서 판 번호, `pip check`, `python -c "import wagtail, django; print(wagtail.__version__, django.__version__)"`. 단계마다 `manage.py check`와 `migrate`.
- **얽힘**: 묶음 A·B. PR-01과 같이 풀어야 한다.

### PR-03 · django-debug-toolbar 핀 — 막음
- [ ] 올림
- **내용**: `django-debug-toolbar>=3.2,<4`(설치 3.8.1)가 걸려 있다. 최신 9.0.0은 `django>=5.2`를 요구한다. 툴바는 INSTALLED_APPS, MIDDLEWARE, URL에 무조건 들어 있고 production 설정도 base를 상속해서, 빠지면 기동이 안 된다. 3.8.1이 Django 6에서 도는지는 모른다.
- **근거**: gap.md P4. `requirements/base.txt:5`, `settings/base.py:66,78`, `urls.py:5,24`, `settings/production.py:9`.
- **영향 기능**: 전부(기동).
- **확인**: 요구는 확인 / 동작은 **추측**.
- **완료 상태**: 툴바가 Django 6.0 환경에서 로드되고 홈이 200으로 열린다. 또는 툴바를 개발 설정에서만 쓰도록 바꿨다는 결정이 기록되어 있다.
- **확인 방법**: 올린 뒤 `manage.py check`, 홈 `/` 열기, `urls.py`·`settings`에서 `debug_toolbar` 검색.
- **얽힘**: 묶음 F.

### PR-04 · wagtailfontawesome 호환과 아이콘 — 높음
- [ ] 올림
- **내용**: `wagtailfontawesome<1.2`(설치 1.1.4)는 마지막 릴리스가 2020-01-20이다. 실행 로그에 `pkg_resources` 경고가 이미 나온다. Python 3.12 가상환경은 setuptools를 기본 포함하지 않아 임포트 실패가 날 수 있다. 사용자 화면은 푸터 SNS 아이콘 3개와 브레드크럼 홈 아이콘이 이 패키지의 CSS에 달려 있다.
- **근거**: gap.md P5, F2. `requirements/base.txt:4`, 서버 로그(`wagtailfontawesome/wagtail_hooks.py:2`), `includes/head.html:30-31`, `includes/footer.html:9-27`, `tags/breadcrumbs.html:11`.
- **영향 기능**: 공통 화면(푸터·브레드크럼). 임포트가 실패하면 전부.
- **확인**: 경고와 의존 위치는 확인 / 3.12·Wagtail 8 동작과 파손 여부는 **추측**.
- **완료 상태**: 3.12에서 기동 시 `pkg_resources` 경고나 오류가 없고, 푸터 아이콘 3개와 브레드크럼 홈 아이콘이 기준과 같이 보인다. 대체했다면 같은 아이콘이 나온다.
- **확인 방법**: 올린 뒤 서버 로그에서 `pkg_resources`·`wagtailfontawesome` 검색, 아무 하위 페이지(예: `/blog/`)를 열어 푸터와 브레드크럼을 기준 화면과 비교.
- **얽힘**: 묶음 F. PR-01(3.12 venv에 setuptools가 있는지)과 연결된다.

### PR-05 · modeladmin 제거 — 막음
- [ ] 올림
- **내용**: `wagtail.contrib.modeladmin`이 6.0에서 제거된다. 대체인 `wagtail-modeladmin`(2.5.0, `Wagtail>=7.0`)이 requirements에 없다. 6.x 구간에 맞는 판은 모른다.
- **근거**: gap.md P6. `base/wagtail_hooks.py:1-2,71-72`, `settings/base.py:57`, Wagtail 6.0 노트, PyPI.
- **영향 기능**: 전부(임포트 실패 시 기동 불가). 관리자 메뉴 자체는 범위 밖이다.
- **확인**: 제거와 요구는 확인 / 6.x용 판은 **추측**.
- **완료 상태**: `base/wagtail_hooks.py`와 `INSTALLED_APPS`가 새 패키지(또는 대체 결정)로 정리되어 기동한다. 관리자의 Bread Categories·Bakery Misc 메뉴가 열린다.
- **확인 방법**: `grep -r "contrib.modeladmin" bakerydemo`, 올린 뒤 `manage.py check`, `/admin/` 로그인 후 사이드 메뉴 확인.
- **얽힘**: 묶음 C·F.

## Wagtail 5.0 단계 (함께 풀어야 한다)

### PR-06 · `wagtail.core` 임포트와 과거 마이그레이션 — 막음
- [ ] 올림
- **내용**: `wagtail.core` 임포트 12곳이 5.0에서 제거된다. 과거 마이그레이션 8개 파일 36곳도 `wagtail.core.*`를 직접 참조해서, 모듈이 사라지면 `migrate`가 이 파일을 읽다가 실패할 것으로 본다.
- **근거**: gap.md C1, D2. `base/models.py:16,17`, `base/blocks.py:3`, `blog/models.py:14,15`, `breads/models.py:10,11`, `locations/models.py:9,11`, `base/templatetags/navigation_tags.py:3`, `search/views.py:5`, `load_initial_data.py:8`, `urls.py:9`, `settings/base.py:60`, `*/migrations/0001·0002·0003`.
- **영향 기능**: 전부. 마이그레이션이 깨지면 데이터 전체.
- **확인**: 참조는 확인 / 마이그레이션 실패는 추론.
- **완료 상태**: `wagtail.core`를 가리키는 줄이 코드와 마이그레이션 어디에도 없고, 기존 DB 복사본에서 `migrate`가 오류 없이 끝난다.
- **확인 방법**: `grep -rn "wagtail\.core" bakerydemo`가 0건, `manage.py migrate --plan`과 DB 복사본에 `migrate`.
- **얽힘**: 묶음 B. PR-07·PR-08·PR-09와 같은 단계. PR-09와 같은 마이그레이션 파일을 건드린다.

### PR-07 · 편집 패널 임포트와 `classname="full"` — 막음
- [ ] 올림
- **내용**: `wagtail.admin.edit_handlers`, `ImageChooserPanel`, `StreamFieldPanel`, `SnippetChooserPanel`이 5.0에서 제거된다(`FieldPanel` 등으로 통합). `classname="full"` 13곳은 4.0에서 제거됐다.
- **근거**: gap.md C2. `base/models.py:8,14,19,128,254,319,359`, `blog/models.py:13,16,18,38,82,83`, `breads/models.py:7,14,127,128`, `locations/models.py:10,13,123,170`.
- **영향 기능**: 전부(임포트 실패 시 기동 불가).
- **확인**: 확인.
- **완료 상태**: 제거된 이름이 코드에 없고 기동하며, 관리자의 페이지 편집 화면이 열린다.
- **확인 방법**: `grep -rnE "edit_handlers|StreamFieldPanel|ImageChooserPanel|SnippetChooserPanel|classname=\"full\"" bakerydemo`가 0건, 올린 뒤 `manage.py check`.
- **얽힘**: 묶음 B·F.

### PR-08 · 검색 질의 기록(Query) 이동 — 막음
- [ ] 올림
- **내용**: `Query`가 5.0에서 `wagtail.contrib.search_promotions.models`로 옮겨졌다. 임포트를 안 고치면 검색 화면이 오류가 난다. 데이터는 `copy_daily_hits_from_wagtailsearch`로 옮겨야 하고, 안 하면 질의 기록이 빈다.
- **근거**: gap.md C3, D3. `search/views.py:6`, `search/views.py:38-41`, DB 조회(Query 3건, QueryDailyHits 3건).
- **영향 기능**: 검색(화면과 질의 기록).
- **확인**: 확인.
- **완료 상태**: `/search/?q=…`가 오류 없이 열리고, 검색하면 질의 기록이 쌓이며, 기존 3건이 새 위치에서 보인다.
- **확인 방법**: `/search/?q=bread` 열기, 올리기 전후 Query 건수 비교(`manage.py shell`에서 `Query.objects.count()`).
- **얽힘**: 묶음 B. PR-10(검색 설정)과 같이 보는 편이 안전하다.

### PR-09 · StreamField를 JSON으로 변환 — 높음
- [ ] 올림
- **내용**: StreamField 7곳에 `use_json_field`가 없고, 5.0에서는 필수다(6.0부터 불필요). 현재 본문 열은 `text` 타입이라 변환 마이그레이션이 모든 페이지 본문에 돌아간다. DB 파일이 git에 없어서 따로 백업해야 한다.
- **근거**: gap.md C4, D1. `grep use_json_field` 결과 없음, DB 조회(`base_homepage.body` → `text`), `.gitignore`(개발 DB `bakerydemodb`가 git에서 제외됨), Wagtail 5.0·6.0 노트.
- **영향 기능**: 홈·일반·블로그·빵·매장·문의 본문, 데이터(페이지).
- **확인**: 확인(본문 열 타입과 노트) / 변환 결과는 아직 보지 못했다.
- **완료 상태**: 변환 후 본문이 있는 모든 페이지의 본문 HTML이 기준과 같고, 페이지 수 30이 그대로다.
- **확인 방법**: 올리기 전 `/`, `/about/`, `/blog/wild-yeast/`, `/breads/anpan/`, `/locations/london/`, `/contact-us/` HTML 저장 → 올린 뒤 같은 주소와 비교.
- **얽힘**: 묶음 B·D. PR-06과 같은 마이그레이션 파일을 건드린다. PR-11·PR-12(본문 렌더링)와 같이 확인한다.

## 검색·API·화면

### PR-10 · 검색 설정 변경과 검색 결과 동일성 — 높음
- [ ] 올림
- **내용**: 검색 설정 `INDEX`가 8.0에서 `INDEX_PREFIX`로 바뀌었다. 8.1.1이 `modelsearch`를 새 의존으로 요구해서 검색 구현이 분리됐을 수 있다. `index.SearchField` 임포트 경로와 DB 검색 결과의 순서·범위가 같은지는 보지 못했다.
- **근거**: gap.md C6. `settings/base.py:182`, `blog/models.py:91-93`, `breads/models.py:143-145`, `locations/models.py:160-163`, `search/views.py:20-35`, PyPI wagtail 8.1.1.
- **영향 기능**: 검색(맞는 글·빵·매장이 나오는가, 매장 주소 검색, 공개 페이지만 나오는가).
- **확인**: `INDEX`는 확인 / 나머지는 **추측**.
- **완료 상태**: 올리기 전에 저장한 검색어별 결과(제목과 순서)가 같다. 글·빵·매장 각각 맞는 단어로 3종, 주소(예: 매장 주소의 도시 이름)로 1종을 포함한다.
- **확인 방법**: 올리기 전과 후에 같은 검색어 4개로 `/search/?q=…` 결과 제목 목록을 저장해 비교. 검색 결과 없음과 빈 검색어 문구도 확인.
- **얽힘**: 묶음 C. PR-08, PR-16과 같이 본다.

### PR-11 · 페이지 템플릿의 `self` — 높음
- [ ] 올림
- **내용**: 페이지 템플릿 곳곳이 `self`를 쓴다. 릴리스 노트에 `self` 제거 기록은 없었지만(`NOT FOUND`), 같은 동작인지 확인하지 못했다. 메뉴 활성 표시, 브레드크럼, 탭 제목, 메타 설명이 `self`에 달려 있다.
- **근거**: gap.md T1. `base.html:7,12`, `includes/head.html:16-23`, `blog/blog_page.html:6`, `base/gallery_page.html:5`, `locations/location_page.html:14`, `base/templatetags/navigation_tags.py`의 `breadcrumbs`.
- **영향 기능**: 메뉴(현재 섹션 강조), 브레드크럼, 브라우저 탭 제목, 메타 설명.
- **확인**: **추측**.
- **완료 상태**: 기준 HTML과 비교해 `<title>`, `<meta name="description">`, 메뉴의 `active` 클래스, 브레드크럼 항목이 같다.
- **확인 방법**: 올리기 전과 후에 `/`, `/blog/`, `/blog/wild-yeast/`, `/locations/london/`의 HTML을 저장해 `<title>`과 `class="… active"`를 비교. 블로그 글에서 "Blog" 메뉴가 강조되는지 눈으로도 본다.
- **얽힘**: 묶음 D. PR-12와 같은 뿌리(`self` 변수)다.

### PR-12 · 블록 템플릿의 `self` — 높음
- [ ] 올림
- **내용**: 블록 템플릿이 `self`로 값을 읽는다. 7.0에서 블록 `get_template`의 첫 인자가 `value`로 바뀐 것은 노트에 있지만 템플릿 쪽 `self`는 확인하지 못했다. 문단 블록은 `{{ self }}` 한 줄이라 `self`가 비면 본문이 통째로 사라진다.
- **근거**: gap.md T2. `blocks/paragraph_block.html:1`, `heading_block.html:6-13`, `blockquote.html:3-4`, `image_block.html:4-5`, `embed_block.html:3`.
- **영향 기능**: 모든 본문(제목·문단·이미지·인용·임베드 블록), 일반 페이지.
- **확인**: **추측**.
- **완료 상태**: 블록 5종이 기준과 같은 모양으로 나온다(제목 크기, 문단 서식, 이미지+캡션·출처, 인용+인용자, 임베드).
- **확인 방법**: 5종 블록이 모두 들어 있는 페이지를 올리기 전에 하나 골라 HTML을 저장(블로그 글·홈 본문 후보), 올린 뒤 같은 페이지와 본문 텍스트 길이와 블록 개수를 비교.
- **얽힘**: 묶음 D. PR-09(변환 후 본문)와 같이 확인한다.

### PR-13 · 외부 API 응답 동일성 — 높음
- [ ] 올림
- **내용**: `/api/v2/`는 8.1에서 바뀌지 않지만(8.2부터 경고, 9.0에서 제거·별도 패키지), 응답 필드의 이름과 값이 판마다 같은지는 노트에서 확인하지 못했다. 기준: `pages` 30건, `images` 37건, `documents` 0건, 기본 응답에 `meta.locale` 포함, `detail_url`의 호스트는 DB의 Site 설정(127.0.0.1:8000)이다.
- **근거**: gap.md C8. `api.py:7-15`, `urls.py:23`, Wagtail 8.1 노트, gap.md/keep.md J의 확인 결과.
- **영향 기능**: 외부 연동 API(요청 7번).
- **확인**: 정책은 확인 / 응답 동일성은 **추측**.
- **완료 상태**: 기준 대비 키와 값 차이가 0이거나, 차이가 있다면 사용자가 허용한 것만 있다.
- **확인 방법**: 올리기 전에 `curl "http://127.0.0.1:8000/api/v2/pages/?limit=100"`, `?type=breads.BreadPage&fields=*`, `/api/v2/pages/<id>/`, `/api/v2/images/`, `/api/v2/documents/`를 파일로 저장. 올린 뒤 같은 요청을 저장해 `diff`.
- **얽힘**: PR-09, PR-10 뒤에 확인해야 의미가 있다(본문 변환과 검색 설정이 응답에 영향을 줄 수 있다).

## 운영 배포

### PR-14 · 저장소 설정(STORAGES)과 정적 파일 — 막음(운영)
- [ ] 올림
- **내용**: `STATICFILES_STORAGE`와 `DEFAULT_FILE_STORAGE`가 Django 5.1에서 제거됐다(대체 `STORAGES`). 설정이 무시되면 운영에서 스타일·업로드가 깨질 수 있다. ☰ 메뉴는 로컬 Bootstrap/jQuery 정적 파일에 의존해서 정적 파일이 안 불러지면 함께 동작하지 않는다.
- **근거**: gap.md C5, F1. `settings/production.py:92,101,110`, `base.html:42-43`, `includes/header.html`(`data-toggle`), Django 5.1 노트.
- **영향 기능**: 전부(운영 스타일), 메뉴(☰ 동작).
- **확인**: 제거는 확인 / 증상은 **추측**.
- **완료 상태**: 운영 설정(DEBUG 끔)에서 `collectstatic`이 성공하고, `/static/css/main.css`와 jQuery·Bootstrap 파일이 200으로 나오며 ☰ 단추가 열린다.
- **확인 방법**: `Dockerfile:60`의 `collectstatic` 단계 통과 여부, 컨테이너에서 `/static/css/main.css`와 `/static/js/jquery-1.12.4.min.js` 요청, 좁은 화면에서 ☰ 열기.
- **얽힘**: 묶음 E. PR-15(whitenoise, django-storages 판)와 같이 풀어야 한다.

### PR-15 · 운영 패키지 핀 — 막음(운영)
- [ ] 올림
- **내용**: whitenoise `>=5.0,<5.1`, django-storages `<1.9`, django-redis `==5.2.0`, django_cache_url `==2.0.0`, dj-database-url `==0.4.1`, boto3 `==1.9.189`, botocore `<1.13`, google-cloud-storage `==1.20.0`이 Django 6·Python 3.12 이전 판이다. 최신 boto3(1.45)는 `botocore<1.46,>=1.45`가 필요해서 현재 botocore 핀과 충돌한다. django-storages 최신(1.14.6)에는 Django 6.0 분류가 없다.
- **근거**: gap.md P8. `requirements/production.txt:4,7-10,12,14,15`, PyPI 각 패키지.
- **영향 기능**: 운영 배포 전체(DB·캐시·정적·미디어 연결).
- **확인**: 선언과 충돌은 확인 / 구판이 3.12·Django 6에서 도는지는 **추측**.
- **완료 상태**: `requirements/production.txt`가 충돌 없이 풀리고, 운영 이미지가 빌드되어 홈이 200으로 열린다.
- **확인 방법**: 올린 뒤 `pip install --dry-run -r requirements/production.txt`(충돌 여부), Docker 빌드와 컨테이너에서 `/` 요청.
- **얽힘**: 묶음 E. PR-01·PR-14와 같이.

### PR-16 · 운영 검색(Elasticsearch) 백엔드 — 막음(운영)
- [ ] 올림
- **내용**: 운영은 `elasticsearch5` 백엔드와 `elasticsearch==5.5.3`을 쓰는데 ES5·6 백엔드는 Wagtail 6.0에서 제거됐다. 최신 `elasticsearch`(9.6.1)와 Wagtail 8.1의 호환 정보는 PyPI에 없다. `RequestsHttpConnection` 임포트가 새 클라이언트에 남아 있는지도 모른다.
- **근거**: gap.md P7. `requirements/production.txt:2`, `settings/production.py:51,54`, Wagtail 6.0 노트.
- **영향 기능**: 검색(운영에서 ES를 켠 경우).
- **확인**: 제거는 확인 / 대체와 임포트는 **추측**.
- **완료 상태**: 운영 검색이 동작하는 백엔드가 정해지고(ES 새 백엔드 또는 DB 검색), PR-10의 검색어 4종이 운영 환경에서도 기준과 같은 결과를 낸다. ES를 쓰지 않기로 했다면 그 결정이 기록되어 있다.
- **확인 방법**: `ELASTICSEARCH_ENDPOINT` 환경변수가 설정된 환경에서 기동, `/search/?q=…` 4종 비교. 환경변수가 없을 때(DB 검색)도 같은 4종 확인.
- **얽힘**: 묶음 C·E. PR-10과 같이.

### PR-17 · 초기 데이터로 새 환경을 만들 수 있는가 — 중간
- [ ] 올림
- **내용**: 초기 데이터 `bakerydemo.json`은 2.x 형식이라 새 판에서 `loaddata`가 되는지 모른다. CI(`.travis.yml:25`)와 새 환경 구성이 이 파일에 의존한다. 개발 DB(`bakerydemodb`)는 git에 없어서 새 환경에서는 이 파일이 유일한 데이터 출처다.
- **근거**: gap.md D5. `base/management/commands/load_initial_data.py:41`, `.travis.yml:25`, `.gitignore`.
- **영향 기능**: 데이터(페이지·이미지)를 새 환경에서 재현하는 일, 비교 기준 환경.
- **확인**: **추측**.
- **완료 상태**: 새 빈 DB에서 `load_initial_data`가 끝나고 페이지 30(빵 11), 이미지 37이 된다.
- **확인 방법**: 올린 뒤 새 sqlite 파일로 `migrate` → `load_initial_data` → `/api/v2/pages/`의 `total_count`와 `/api/v2/images/`의 `total_count` 확인.
- **얽힘**: PR-06, PR-09 뒤에 확인한다(마이그레이션과 StreamField 형식에 의존).

---

## 올리지 않은 줄

기능을 깨뜨리거나 올리기를 막는다는 근거가 없거나, 올림과 무관한 줄이다. 뒤집을 근거가 생기면 문제로 올린다.

| gap.md | 줄 | 올리지 않은 이유 |
|---|---|---|
| P9 | django-dotenv·psycopg2·uwsgi | 막는 핀이 없다(범위상 최신판 허용). 3.12 동작은 추측일 뿐 깨진다는 근거가 없다. PR-02에서 판을 올릴 때 같이 보면 된다. |
| C7 | `BASE_URL`이 `WAGTAILADMIN_BASE_URL`로 바뀜 | 영향이 관리자 알림 메일의 링크뿐이고, keep.md의 사용자 기능에는 없다. |
| C9 | `serve_preview`, `RoutablePageMixin` | 제거가 없고 현재 동작을 유지하면 된다. 태그 화면의 현재 동작은 keep.md D 확인 때 기준과 비교된다. |
| C10 | 영업 상태(`is_open`)와 화·목 결함 | 올림과 무관한 기존 결함이다. Django 노트에 영향 항목이 없다. 기준과 같게 나오는지는 매장 화면 비교(keep.md F)에서 본다. |
| C11 | `USE_L10N` 제거 | 이미 True라 동작이 같을 것으로 본다. 깨진다는 근거가 없다. |
| T3 | 문의 폼 템플릿(`label_tag`) | Django 5.0 노트에 제거 기록이 없다. 문의 보내기는 keep.md I에서 확인한다. |
| T4 | 라이브 미리보기 `<base target>`과 userbar | 편집자 화면에만 영향이 있고 사용자 화면에는 없다. |
| F3 | 관리자 아이콘 폰트 제거 | 관리자 화면만 영향이 있다(범위 밖). |
| D4 | 페이지 이력(`PageRevision` → `Revision`) | 사용자 기능이 아니다. 변환 결과를 아직 못 봐서 추측일 뿐이다. PR-09의 백업과 변환 확인 때 같이 본다. |
| D6 | SQLite 버전, 로케일, 운영 DB | SQLite 3.53.1과 로케일 1개는 문제 없음으로 확인했다. 운영 PostgreSQL은 이 환경에서 볼 수 없다. |

## 줄 대응 확인
- gap.md P1~P9: PR-01(P1), PR-02(P2·P3), PR-03(P4), PR-04(P5), PR-05(P6), PR-16(P7), PR-15(P8), 올리지 않음(P9).
- gap.md C1~C11: PR-06(C1), PR-07(C2), PR-08(C3), PR-09(C4), PR-14(C5), PR-10(C6), 올리지 않음(C7), PR-13(C8), 올리지 않음(C9·C10·C11).
- gap.md T1~T4: PR-11(T1), PR-12(T2), 올리지 않음(T3·T4).
- gap.md F1~F3: PR-14(F1), PR-04(F2), 올리지 않음(F3).
- gap.md D1~D6: PR-09(D1), PR-06(D2), PR-08(D3), 올리지 않음(D4), PR-17(D5), 올리지 않음(D6).
