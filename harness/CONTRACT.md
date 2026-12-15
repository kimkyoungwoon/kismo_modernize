# 검증 기준 — bakerydemo를 Wagtail 8.1 · Django 6 · Python 3.12로 올린다

- 이 문서는 올리기 **전에** 쓴 기준이다. 올린 뒤에 값을 맞추려고 고치지 않는다.
- 요청: `notes/request.md` · 지킬 기능 상세: `notes/keep.md` · 문제 기록: `notes/problems.md` · 규칙: `CLAUDE.md`
- 이 문서의 「맞다」는 **2022 원본(기준 커밋 `e6ce35a`)이 실제로 낸 출력**이다. 올린 뒤 화면 값을 베끼지 않는다.

## 1. 목표

| 항목 | 지금 | 목표 |
|---|---|---|
| Wagtail | 2.16 | 8.1.x |
| Django | 4.0 | 6.0.x |
| Python | 3.10 (`.venv`) | 3.12.x (새 가상환경) |

- 한 번에 목표 판으로 올린다(`CLAUDE.md` 공통 규칙). 중간 판에서 멈춘 상태는 완료가 아니다.
- 올린 뒤에도 사용자 기능은 그대로다. 범위는 사용자 화면과 외부 연동 API이고 관리자(`/admin/`)는 제외하되, 관리자 코드(`wagtail_hooks.py`)는 기동할 만큼은 올라가야 한다.

## 2. 유지할 기능

`notes/request.md`의 8개가 기준이고, 화면별 상세 항목은 `notes/keep.md` 2부 A~K다. 번호는 「기능 → 기대값 → 테스트」를 잇는 고리다.

| 번호 | 유지할 기능 | 사람이 보는 결과 | keep.md |
|---|---|---|---|
| K1 | 메뉴 | 로고는 `/`로, 위 메뉴로 모든 화면에 간다. 좁은 화면에서 ☰ 단추를 누르면 열리고 다시 누르면 접힌다 | A |
| K2 | 블로그 | 목록이 발행일 최신순이다. 태그를 누르면 `/blog/tags/<태그>/`에 그 태그의 글만 남는다 | D |
| K3 | 빵 | 상세에 원산지와 종류가 보인다. 목록은 최초 발행일 최신순, 12개씩 | E |
| K4 | 매장 | 영업시간과 영업 상태 문구(영업 중 / 영업 종료)가 보인다. 목록은 제목순 | F |
| K5 | 검색 | `/search/?q=`에 맞는 글 · 빵 · 매장이 나온다. 공개 페이지만, 10개씩 | H |
| K6 | 문의 | 문의를 보내면 감사 화면이 뜨고 제출이 저장된다 | I |
| K7 | 외부 연동 API | `/api/v2/pages/` 응답의 항목 이름(키)과 값이 그대로다. images · documents도 동작한다 | J |
| K8 | 데이터 | DB의 페이지(30, 그중 빵 11)와 이미지(37)와 문서(0)가 그대로다 | K |

- 보강 항목(홈, 일반 페이지, 갤러리, 푸터, 404 · 500, 사이트맵)은 `keep.md` A~C · G에 있다.
- 기준 수치는 `notes/problems.md` 머리말의 값이다: 페이지 30(빵 11), 이미지 37, 문서 0, 검색 질의 3, 문의 제출 1.

## 3. 완료 기준

「됐다」는 아래 **모두**가 명령 출력으로 확인될 때만이다. 하나라도 확인하지 못했으면 「추측」이라고 쓰고 완료라고 하지 않는다.

| 번호 | 기준 | 확인 명령 · 근거 | 통과 조건 |
|---|---|---|---|
| D1 | 목표 판이 설치되었다 | 새 가상환경의 `python -c "import wagtail, django, sys; print(wagtail.__version__, django.__version__, sys.version_info[:2])"` | Wagtail 8.1.x · Django 6.0.x · (3, 12) |
| D2 | 패키지가 충돌하지 않는다 | `pip check` | 「No broken requirements found」 |
| D3 | 기동한다 | `manage.py check` · `manage.py makemigrations --check --dry-run` | 오류 없음 · 변경 없음 |
| D4 | 기존 데이터가 마이그레이션된다 | **DB 사본**에서 `manage.py migrate` | 오류 없이 끝남. 원본 `bakerydemodb`는 쓰지 않는다 |
| D5 | 기능이 그대로다 | `manage.py test`의 요약 줄 | `Ran N tests`에서 **N이 K1~K8 기대값 파일 수 이상**이고 `OK`. `Ran 0 tests`는 통과가 아니다 |
| D6 | 데이터가 그대로다 | D4의 사본에서 페이지 · 이미지 · 문서 · 검색 질의 · 제출 수를 센다 | 30(빵 11) · 37 · 0 · 3 · 1 |
| D7 | API 응답이 그대로다 | 사본에서 `/api/v2/pages/` · `/images/` · `/documents/`를 받아 `tests/expected/`와 비교 | 키와 값이 같다(`detail_url` · `html_url` 호스트 · 경로 포함) |
| D8 | 기대값이 그대로다 | `git diff e6ce35a -- tests/expected` 또는 기대값 파일 해시 비교 | 변경 없음 |
| D9 | 변경이 범위 안에 있다 | `git diff --name-only e6ce35a` 와 `git status --short` | 모든 경로가 4절 「고칠 파일」 안이다 |
| D10 | 커밋에 셋업 파일이 없다 | `git diff --cached --name-only` | 4절 「넣지 않을 것」 경로가 없다 |

- 실패하면 테스트와 기대값은 그대로 두고 멈춘다. 고치기 전에도 이미 실패하면 고치지 않고 멈춘다.
- 「테스트가 통과했다」만으로는 D6 · D7 · D8 · D9를 알 수 없다. 따로 본다.
- 이 저장소에는 지금 `tests/`와 `tests/expected/`가 없다(2022 원본 출력은 아직 저장되지 않았다). 기대값이 만들어지기 전에는 D5 · D7 · D8을 통과로 쓸 수 없다.

## 4. 변경 범위

### 고칠 파일 (올리는 데 필요한 것만)

- `requirements/base.txt` · `requirements/production.txt` · `requirements.txt` (묻고 고친다)
- `Dockerfile` · `runtime.txt` · `.travis.yml` · `docker-entrypoint.sh` (Python 판 줄)
- `bakerydemo/settings/*.py`
- `bakerydemo/**/models.py` · `wagtail_hooks.py` · `api.py` · `urls.py` · `views.py` · `blocks.py`
- `bakerydemo/**/migrations/*.py` (임포트 경로 정리까지만. 스키마를 바꾸는 새 파일은 사람에게 묻는다)
- `bakerydemo/**/templates/**` · `templatetags/**` (렌더링 변수 · 태그 정리까지만)
- `harness/CONTRACT.md` (이 문서. 올리는 중에는 사람만 고친다)
- `notes/` (분석 · 기록. 단 `request.md` · `keep.md`는 아래 「고치지 않을 파일」)

### 고치지 않을 파일

| 경로 | 이유 |
|---|---|
| `tests/expected/**` | 2022 원본의 출력이다. 이것이 「맞다」의 기준이다 |
| `tests/**` (기대값을 읽는 테스트) | 테스트를 고쳐 통과시키지 않는다. 새로 쓰는 것은 `feature-tests`로만 |
| `notes/request.md` · `notes/keep.md` | 유지할 기능의 기준이다. 사람이 정하기 전에 바꾸지 않는다 |
| `bakerydemodb` (실제 DB) | 되돌릴 사본이 없다. 마이그레이션 · 검색 · 문의 제출은 사본에서만 한다 |
| `bakerydemo/media/**` | 이미지 원본과 렌디션이다 |
| `.venv/` (원본 가상환경) | Python 3.10 기준선이다. 새 판은 `.venv312/` 같은 새 폴더에 만든다(`.gitignore`의 `.venv*/`가 받는다) |
| `CLAUDE.md` · `.claude/**` · `harness/**`(이 문서 제외) | 규칙과 권한이다. 묻고 사람이 고친다 |
| `.git/` | 기록이다. `git commit` · `git tag` · `git push`는 참여자가 한다 |

### 커밋에 넣지 않을 것 (셋업 · 실습 파일)

`CLAUDE.md` · `.claude/` · `notes/` · `harness/` · `tests/expected/` · `.venv*/` · `bakerydemodb` · `bakerydemo/media/**` · `__pycache__/`

- 올린 결과의 커밋은 4절 「고칠 파일」의 경로만 이름으로 지정해 올린다. `git add -A` · `git add .` · `git commit -a`를 쓰지 않는다.
