# 올리기를 막는 것과 깨질 위험 — Wagtail 8.1 · Django 6 · Python 3.12

조사일: 2026-12-15. 고치거나 설치한 것은 없다. 설치된 판은 `py -3.12 ..\setup\kituv.py pip list -p .venv`로, 코드 줄은 직접 읽어서, 공식 문서와 PyPI는 조사 에이전트가 읽은 내용으로 확인했다.
`notes/keep.md`의 기능 이름을 "영향 기능" 열에 적었다.

## 먼저 알아둘 점
- 목표 조합 자체는 맞다. Wagtail 8.1 지원표는 Django 5.2·6.0·6.1, Python 3.11~3.15이고, 8.1.1은 `Django>=5.2`, `requires_python>=3.11`을 요구한다. Django 6.0은 Python 3.12~3.14를 지원한다.
- 현재 환경은 전부 목표보다 낮다: Wagtail 2.16.3, Django 4.0.10, Python 3.10.22. 공식 문서는 "한 번에 한 feature release씩" 올리라고 권한다.
- 지원표에서 따져 본 순서(표에서 도출, 실제로 돌려 보지는 않음): Wagtail 3.0 → 4.0 → 5.0(Django 4.2, Python 3.11까지) → 6.0(Python 3.12 가능) → 7.x → 8.x. 파이썬도 3.10 → 3.11 → 3.12로 단계적으로 올려야 한다.

범례: **막음** = 해결하지 않으면 설치나 기동이 안 됨. **확인** = 코드·DB·문서에서 직접 본 것. **추측** = 직접 보지 못한 것.

## 표

| # | 구분 / 수준 | 내용 | 근거 | 확인 | 영향 기능 (keep.md) |
|---|---|---|---|---|---|
| P1 | 패키지 / 막음 | Python이 3.9~3.10으로 고정이다. Wagtail 8.1.1은 `>=3.11`, Django 6.0은 `>=3.12`를 요구한다. | `Dockerfile:1,33`(3.9), `runtime.txt:1`(3.10.2), venv 3.10.22 | 확인 | 전부 |
| P2 | 패키지 / 막음 | `wagtail>=2.16,<2.17`, `Django>=4.0,<4.1` 핀이 8.1(`Django>=5.2`)을 직접 막는다. | `requirements/base.txt:1,3`, PyPI wagtail 8.1.1 | 확인 | 전부 |
| P3 | 패키지 / 막음 | 설치된 의존 판이 Wagtail 8.1.1 요구보다 낮다. 요구는 modelcluster `>=6.5,<7`, taggit `>=5.0,<7`, treebeard `>=4.8`, DRF `>=3.18`, django-filter `>=23.3`, Willow `>=1.11`, draftjs_exporter `>=7.3`, beautifulsoup4 `>=4.13.3`이다. 설치본은 5.3, 2.1.0, 4.7.1, 3.15.1, 21.1, 1.4.1, 2.1.7, 4.9.3이다. 신규 의존은 laces, django-ninja, pydantic, django-tasks, modelsearch, swapper, django-permissionedforms다. | `pip list` 출력, PyPI wagtail 8.1.1 `requires_dist` | 확인 | 전부 |
| P4 | 패키지 / 막음 | `django-debug-toolbar>=3.2,<4` 핀이 걸려 있다(설치 3.8.1). 최신 9.0.0은 `django>=5.2`를 요구한다. 툴바는 설정과 URL에 무조건 들어 있고 production 설정도 base를 상속해서, 빠지면 기동 자체가 안 된다. 3.8.1이 Django 6에서 도는지는 모른다. | `requirements/base.txt:5`, `settings/base.py:66,78`, `urls.py:5,24`, `settings/production.py:9` | 요구: 확인 / 동작: 추측 | 전부 |
| P5 | 패키지 / 높음 | `wagtailfontawesome<1.2`(설치 1.1.4). 최신 1.2.1이 2020-01-20 마지막 릴리스이고 PyPI 메타데이터에 상한은 없다. 실제 로그에서 `pkg_resources`(setuptools 제거 예정 API)를 쓰는 경고가 났다. Python 3.12 가상환경에 setuptools가 기본 포함되지 않아 임포트 실패가 날 수 있다. | `requirements/base.txt:4`, 서버 로그(`wagtailfontawesome/wagtail_hooks.py:2`), `pip list`(setuptools 81.0.0) | 경고: 확인 / 3.12·Wagtail 8 동작: 추측 | 공통 화면(아이콘), 관리자 |
| P6 | 패키지 / 막음 | `wagtail.contrib.modeladmin`은 Wagtail 6.0에서 제거됐다. 대체는 `wagtail-modeladmin`(2.5.0, `Wagtail>=7.0`)인데 requirements에 없다. 6.x 구간에 맞는 판은 모른다. | `base/wagtail_hooks.py:1-2,71-72`, `settings/base.py:57`, Wagtail 6.0 노트, PyPI | 제거·요구: 확인 / 6.x용 판: 추측 | 전부(기동 실패) |
| P7 | 패키지 / 막음(운영) | 운영 검색 백엔드 `elasticsearch5`와 `elasticsearch==5.5.3`이다. ES5·6 백엔드는 Wagtail 6.0에서 제거됐다. 최신 `elasticsearch` 9.6.1은 Wagtail 8.1과의 호환 정보가 PyPI에 없다. `RequestsHttpConnection` 임포트가 새 클라이언트에서 남아 있는지도 모른다. | `requirements/production.txt:2`, `settings/production.py:51,54`, Wagtail 6.0 노트 | 제거: 확인 / 대체·임포트: 추측 | 검색(운영) |
| P8 | 패키지 / 막음(운영) | 운영 핀이 낡았다. whitenoise `>=5.0,<5.1`(Django ≤3.0, Py ≤3.8 선언), django-storages `<1.9`(Django ≤3.0), django-redis `==5.2.0`(Django ≤4.0, Py ≤3.10), django_cache_url `==2.0.0`(Py ≤3.5), dj-database-url `==0.4.1`, boto3 `==1.9.189`, botocore `<1.13`, google-cloud-storage `==1.20.0`(Py ≤3.7)이다. 최신 boto3 1.45는 `botocore<1.46,>=1.45`가 필요해서 현재 botocore 핀과 충돌한다. django-storages 최신 1.14.6에는 Django 6.0 분류가 없다. | `requirements/production.txt:4,7-10,12,14,15`, PyPI 각 패키지 | 선언·충돌: 확인 / 구판이 3.12·Django 6에서 도는지: 추측 | 운영 배포 전체 |
| P9 | 패키지 / 낮음 | django-dotenv 1.4.1은 3.12 선언이 없다. psycopg2와 uwsgi는 범위상 최신판이 허용된다(psycopg2 2.9.9는 Django 6.0 노트에서 Python 3.12 호환으로 언급). uwsgi가 3.12에서 빌드되는지는 모른다. | `requirements/base.txt:2`, `production.txt:5,6`, `manage.py:5,9`, `wsgi.py:12,16` | 선언: 확인 / 동작: 추측 | 기동 |
| C1 | 코드 / 막음 | `wagtail.core` 임포트가 12곳에 있고 5.0에서 제거된다. 새 이름은 `wagtail`(`wagtail.models`, `wagtail.fields` 등)이다. 3.0부터 `wagtail updatemodulepaths` 명령이 있다. | `base/models.py:16,17`, `base/blocks.py:3`, `blog/models.py:14,15`, `breads/models.py:10,11`, `locations/models.py:9,11`, `base/templatetags/navigation_tags.py:3`, `search/views.py:5`, `load_initial_data.py:8`, `urls.py:9`, `settings/base.py:60` | 확인 | 전부 |
| C2 | 코드 / 막음 | `wagtail.admin.edit_handlers`, `ImageChooserPanel`, `StreamFieldPanel`, `SnippetChooserPanel`은 5.0에서 제거된다(`FieldPanel`로 통합). `classname="full"` 13곳은 4.0에서 제거됐다. | `base/models.py:8,14,19,128,254,319,359`, `blog/models.py:13,16,18,38,82,83`, `breads/models.py:7,14,127,128`, `locations/models.py:10,13,123,170` 등 | 확인 | 전부(기동 실패) |
| C3 | 코드 / 막음 | `from wagtail.search.models import Query`가 5.0에서 `wagtail.contrib.search_promotions.models.Query`로 옮겨졌다. 앱은 이미 INSTALLED_APPS에 있다. | `search/views.py:6`, Wagtail 5.0 노트 | 확인 | 검색 |
| C4 | 코드 / 높음 | StreamField 7곳에 `use_json_field`가 없다. 5.0에서는 필수이고 6.0부터는 불필요하다. 지정하고 마이그레이션해야 열이 JSON으로 바뀐다. | `grep use_json_field` 결과 없음, Wagtail 5.0·6.0 노트 | 확인 | 홈·일반·블로그·빵·매장·문의 본문 |
| C5 | 코드 / 막음(운영) | `STATICFILES_STORAGE`와 `DEFAULT_FILE_STORAGE`가 Django 5.1에서 제거됐다(대체 `STORAGES`). 정적·미디어 저장소 설정이 무시되면 운영에서 스타일이나 업로드가 깨질 수 있다. | `settings/production.py:92,101,110`, Django 5.1 노트 | 제거: 확인 / 증상: 추측 | 전부(운영) |
| C6 | 코드 / 높음 | 검색 설정 `INDEX`가 8.0에서 `INDEX_PREFIX`로 바뀌었다. Wagtail 8.1.1은 `modelsearch`를 새 의존으로 요구하므로 검색 구현이 분리됐을 수 있다. `index.SearchField` 임포트 경로가 그대로인지, DB 검색 결과의 순서·범위가 같은지는 직접 보지 못했다. | `settings/base.py:182`, `blog/models.py:91-93`, `breads/models.py:143-145`, `locations/models.py:160-163`, `search/views.py:20-35`, PyPI 8.1.1 | `INDEX`: 확인 / 나머지: 추측 | 검색 |
| C7 | 코드 / 중간 | `BASE_URL`은 3.0에서 `WAGTAILADMIN_BASE_URL`로 바뀌었고 5.0부터 무시된다. 알림 메일의 링크가 영향을 받는다. | `settings/dev.py:8`, `settings/production.py:34`, Wagtail 3.0·5.0 노트 | 확인 | 문의(메일 링크, 낮음) |
| C8 | 코드 / 중간 | 외부 API는 v2를 그대로 쓴다. 8.1은 v2를 바꾸지 않지만 8.2부터 deprecation 경고, 9.0에서 제거되고 별도 패키지로 분리된다. 응답 필드의 이름·값이 판마다 같은지는 노트에 항목이 없어 확인하지 못했다. | `api.py:7-15`, `urls.py:23`, Wagtail 8.1 노트 | 정책: 확인 / 응답 동일성: 추측 | 외부 API |
| C9 | 코드 / 낮음 | 4.0에서 `Page.serve()`와 `serve_preview()`가 분리됐고 `RoutablePageMixin`에는 제거가 없다. 태그 화면은 `page`를 넘기지 않는 현재 동작을 그대로 지켜야 한다. | `blog/models.py:181-200` | 확인(노트) | 블로그 태그 |
| C10 | 코드 / 낮음 | 영업 상태(`datetime.now()`와 TIME_ZONE)는 Django 변경 노트에 해당 항목이 없다. 올림으로 바뀔 이유는 못 찾았다(`NOT FOUND`). 화·목이 항상 "closed"인 기존 결함은 그대로 남는다. | `locations/models.py:186-198`, `locations/choices.py:5,7` | 추측(동일 예상) | 매장 |
| C11 | 코드 / 낮음 | `USE_L10N`은 Django 5.0에서 제거됐다. 이미 True라 동작은 같을 것으로 보지만 오류 여부는 직접 보지 못했다. | `settings/base.py:152`, Django 5.0 노트 | 제거: 확인 / 영향: 추측 | 공통 |
| T1 | 템플릿 / 높음 | 페이지 템플릿 곳곳이 `self`를 쓴다. 릴리스 노트에서 `self` 제거 기록을 못 찾았지만(`NOT FOUND`), 동작이 같은지 직접 확인하지 못했다. 메뉴 활성 표시, 브레드크럼, 탭 제목, 메타 설명이 `self`에 달려 있다. | `base.html:7,12`, `includes/head.html:16-23`, `blog/blog_page.html:6`, `base/gallery_page.html:5`, `locations/location_page.html:14`, `navigation_tags.py`의 `breadcrumbs` | 추측 | 메뉴, 브레드크럼, 탭 제목 |
| T2 | 템플릿 / 높음 | 블록 템플릿이 `self`로 값을 읽는다. 7.0에서 블록 `get_template`의 첫 인자가 `value`로 바뀐 것은 노트에 있지만, 템플릿 쪽 `self`는 확인하지 못했다. 문단 블록은 `{{ self }}` 한 줄뿐이라 `self`가 비면 본문이 통째로 사라진다. | `blocks/paragraph_block.html:1`, `heading_block.html:6-13`, `blockquote.html:3-4`, `image_block.html:4-5`, `embed_block.html:3` | 추측 | 모든 본문 |
| T3 | 템플릿 / 낮음 | `form_page.html`은 필드를 직접 순회하고 `label_tag`를 쓴다. Django 5.0에서 폼 렌더링 기본이 div로 바뀌었지만 `label_tag`가 제거됐다는 기록은 없었다. | `base/form_page.html:37-48`, Django 4.1·5.0 노트 | 확인(노트) | 문의 |
| T4 | 템플릿 / 낮음 | 4.0은 라이브 미리보기 때문에 `head`에 `<base target="_blank">` 조건부 태그를 권한다. 현재 템플릿에는 없고 편집기에만 영향을 준다. `wagtailuserbar`는 8.0에서 훅 쪽이 바뀌었다(로그인한 편집자 한정). | `includes/head.html`(없음), `base.html:1,8`, Wagtail 4.0·8.0 노트 | 확인(노트) | 편집자 화면 |
| F1 | 프런트 / 낮음 | ☰ 메뉴는 로컬 Bootstrap 3 + jQuery 1.12.4 정적 파일에 의존한다. Wagtail·Django 올림으로 바뀌는 부분은 아니다. 다만 C5(정적 저장소)가 깨지면 이 파일이 안 불러질 수 있다. | `base.html:42-43`, `includes/header.html`(`data-toggle`) | 확인 | 메뉴(☰) |
| F2 | 프런트 / 중간 | 푸터 SNS 아이콘과 브레드크럼 홈 아이콘이 `wagtailfontawesome`의 CSS에 달려 있다. P5가 깨지면 함께 사라진다. | `includes/head.html:30-31`, `includes/footer.html:9-27`, `tags/breadcrumbs.html:11` | 의존: 확인 / 파손: 추측 | 푸터, 브레드크럼 |
| F3 | 프런트 / 낮음 | Wagtail 6.0에서 관리자 아이콘 폰트가 제거됐다. `fa-…` 이름은 관리자 화면에서 안 보일 수 있다. 사용자 화면에는 영향이 없다. | `base/blocks.py`(`icon='fa-…'`), `base/wagtail_hooks.py:43,51,64`, Wagtail 6.0 노트 | 제거: 확인 / 증상: 추측 | 관리자만 |
| D1 | 데이터 / 높음 | StreamField 열이 현재 `text` 타입이다. 5.0·6.0 단계에서 JSON 변환 마이그레이션이 돌아가므로 모든 페이지 본문이 대상이다. DB 파일은 git에 없어서 올리기 전에 따로 백업해야 한다. | DB 조회(`base_homepage.body` → `text`), `.gitignore`(`bakerydemodb`) | 확인 | 모든 본문, 페이지 데이터 |
| D2 | 데이터 / 막음 | 과거 마이그레이션 36곳이 `wagtail.core.*`를 직접 참조한다(base 0001:9, 0002:6, blog 0001:4·0003:3, breads 0001:4·0003:3, locations 0001:4·0003:3). 5.0에서 모듈이 제거되면 `migrate`가 이 파일들을 읽다가 실패할 것으로 본다. | `grep wagtail.core */migrations` 결과 | 참조: 확인 / 실패: 추론 | 데이터 전체 |
| D3 | 데이터 / 중간 | 검색 질의 기록이 `Query` 3건, `QueryDailyHits` 3건 있다. 5.0에서 모델이 옮겨졌고 `copy_daily_hits_from_wagtailsearch` 명령으로 옮겨야 한다. 안 하면 기록이 비게 된다. | DB 조회, Wagtail 5.0 노트 | 확인 | 검색(질의 기록) |
| D4 | 데이터 / 중간 | 4.0·5.0에서 `PageRevision`이 `Revision`으로 바뀐다. 임시 저장 이력의 변환 결과는 직접 못 봤다. | Wagtail 4.0·5.0 노트 | 추측 | 페이지 이력 |
| D5 | 데이터 / 중간 | 초기 데이터 `bakerydemo.json`은 2.x 형식이라 새 판에서 `loaddata`가 되는지 모른다. 새 환경을 이걸로 만들면 깨질 수 있다. | `load_initial_data.py:41`, `.travis.yml:25` | 추측 | 데이터 |
| D6 | 데이터 / 낮음 | SQLite는 3.53.1로 Django 5.1 최소(3.31)와 Wagtail의 JSON1 요구를 충족한다. 로케일은 `en` 1개라 8.1의 "전 로케일 사이트맵" 변경은 결과가 같다. 운영 PostgreSQL 데이터는 못 봤다. | DB 조회, Django 5.1·Wagtail 3.0·8.1 노트 | SQLite·로케일: 확인 / 운영 DB: 추측 | 데이터, 사이트맵 |

## 직접 확인하지 못한 범위
- 읽지 못한 릴리스 노트: Wagtail 4.1, 4.2, 5.1, 5.2, 6.1~6.4, 7.1~7.4, 8.0.x와 패치 릴리스. 7.4 LTS의 "Upgrade considerations"를 못 읽어서 해당 단계의 변경은 이 표에 없다.
- 실제 동작은 하나도 돌려 보지 않았다(설치·실행 금지). `self` 계열(T1, T2), 검색(C6), API 응답 동일성(C8), 구판 운영 패키지(P8, P9)는 **추측**이다.
- Django 쪽 URL `docs.djangoproject.com/en/6.0/internal/deprecation/`은 404였고, 개발판 `…/en/dev/internals/deprecation/`에서 대신 읽었다.
- PyPI에서 django-debug-toolbar가 Django 6.0을 처음 지원한 판은 확인하지 못했다(최신 9.0.0의 분류만 확인).

## 출처 (공식 문서·PyPI)
- Wagtail: `docs.wagtail.org/en/stable/releases/upgrading.html`(지원표), `…/releases/index.html`, `…/releases/3.0.html`, `4.0`, `5.0`, `6.0`, `7.0`, `8.0`, `8.1`
- Django: `docs.djangoproject.com/en/{4.1,4.2,5.0,5.1,6.0}/releases/…`, `…/en/6.0/releases/5.2/`, `…/en/dev/internals/deprecation/`
- PyPI: `pypi.org/pypi/<패키지>/json`(wagtail 8.1.1, wagtail-modeladmin, wagtailfontawesome, django-debug-toolbar, django-modelcluster, django-taggit, 운영용 패키지 전부)

## 다음 단계 권장
막음 줄을 해결하는 순서로 올리는 계획을 세운다. 그 전에 DB 백업과 API·화면 전후 스냅샷(keep.md 3부)을 떠 둔다.
