"""기능 중심 테스트의 도구.

지키는 것은 「옳은 동작」이 아니라 「지금(원본) 동작」이다. 기대값은 원본(태그 legacy-start,
원본 .venv)이 실제로 낸 출력이고 tests/expected/<번호>.json 에 있다. 읽기만 한다.

화면은 사용자가 보는 것(글 · 순서 · 링크)으로만 확인한다. 그래서 HTML을 태그 모양이 아니라
「영역(메뉴 · 브레드크럼 · 본문 · 푸터)의 글, 링크, 이미지 크기」로 읽는다. 화면 뒤의 부품(모델 경로 ·
임포트)은 apps.get_model(앱 라벨, 모델 이름)로만 만난다.

기대값 만드는 법(이번에만, 원본 코드에서):
    FEATURE_RECORD=1 FEATURE_EXPECTED_DIR=<쓸 폴더> manage.py test tests
"""

import atexit
import contextlib
import datetime as _dt
import functools
import hashlib
import json
import os
import re
import shutil
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

from django.apps import apps
from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings

HERE = Path(__file__).resolve().parent
EXPECTED_DIR = Path(os.environ.get("FEATURE_EXPECTED_DIR") or HERE / "expected")
RECORD = os.environ.get("FEATURE_RECORD") == "1"

# 테스트가 만드는 이미지 · 렌디션은 여기에만 쓴다(실제 bakerydemo/media 를 건드리지 않는다).
MEDIA_TMP = tempfile.mkdtemp(prefix="bakery-test-media-")
atexit.register(shutil.rmtree, MEDIA_TMP, True)


def setUpModule():  # 각 테스트 모듈이 가져다 쓴다
    fixtures = Path(settings.PROJECT_DIR) / "base" / "fixtures" / "media"
    shutil.copytree(fixtures, MEDIA_TMP, dirs_exist_ok=True)


def model(label):
    """'앱라벨.모델' 로 모델을 얻는다(임포트 경로가 바뀌어도 라벨은 그대로다)."""
    return apps.get_model(label)


def model_any(*labels):
    for label in labels:
        try:
            return apps.get_model(label)
        except LookupError:
            continue
    raise LookupError(labels)


# ---------------------------------------------------------------- 화면 읽기

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param",
        "source", "track", "wbr"}


def norm(text):
    return re.sub(r"\s+", " ", text or "").strip()


class Doc(HTMLParser):
    """화면 HTML을 영역별 글 · 링크 · 이미지 · 폼으로 읽는다.

    영역: menu(주 메뉴) · header(로고 줄) · breadcrumb · alert(메시지 · 오류) · main · footer.
    """

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.title = ""
        self.texts = []     # (영역 집합, 글)
        self.link_items = []
        self.img_items = []
        self.input_items = []
        self.button_items = []
        self.script_srcs = []
        self.script_texts = []
        self.tag_items = []  # (영역 집합, 태그 이름)
        self.heading_items = []
        self.select_items = []
        self.label_items = []
        self.form_items = []
        self.ids = set()
        self._open_a = []
        self._open_h = []
        self._open_label = []
        self._open_opt = []
        self._in = None
        self.feed(html)
        self.close()

    # 영역
    def _regions(self):
        r = set()
        for tag, a in self.stack:
            if tag == "main":
                r.add("main")
            elif tag == "footer":
                r.add("footer")
            elif tag == "head":
                r.add("head")
            if a.get("role") == "banner":
                r.add("header")
            if a.get("aria-label") == "Primary site navigation":
                r.add("menu")
            if a.get("aria-label") == "breadcrumb":
                r.add("breadcrumb")
            if a.get("role") == "alertdialog":
                r.add("alert")
        return r

    def _li_classes(self):
        for tag, a in reversed(self.stack):
            if tag == "li":
                return sorted((a.get("class") or "").split())
        return None

    # 파서
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        regs = self._regions()
        if a.get("id"):
            self.ids.add(a["id"])
        if tag != "html":
            self.tag_items.append((regs, tag))
        if tag == "img":
            self.img_items.append({"regions": regs, "width": a.get("width"), "height": a.get("height"),
                                   "alt": a.get("alt")})
        elif tag == "input":
            self.input_items.append({"name": a.get("name"), "type": a.get("type", "text"),
                                     "value": a.get("value"), "placeholder": a.get("placeholder"),
                                     "regions": regs})
        elif tag == "script":
            if a.get("src"):
                self.script_srcs.append(a["src"])
        if tag in VOID:
            return
        self.stack.append((tag, a))
        if tag in ("script", "style", "title"):
            self._in = tag
        if tag == "a":
            self._open_a.append({"href": a.get("href"), "regions": regs, "text": [],
                                 "li": self._li_classes(), "class": a.get("class")})
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._open_h.append({"tag": tag, "regions": regs, "text": []})
        elif tag == "button":
            self.button_items.append({k: v for k, v in a.items()})
        elif tag == "form":
            self.form_items.append({"action": a.get("action"), "method": (a.get("method") or "get").lower(),
                                    "role": a.get("role")})
        elif tag == "label":
            self._open_label.append({"for": a.get("for"), "text": []})
        elif tag in ("select", "textarea"):
            self.select_items.append({"tag": tag, "name": a.get("name"), "options": []})
        elif tag == "option":
            self._open_opt.append({"value": a.get("value"), "selected": "selected" in a, "text": []})

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break
        else:
            return
        if tag in ("script", "style", "title"):
            self._in = None
        if tag == "a" and self._open_a:
            item = self._open_a.pop()
            item["text"] = norm(" ".join(item["text"]))
            self.link_items.append(item)
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self._open_h:
            item = self._open_h.pop()
            item["text"] = norm(" ".join(item["text"]))
            self.heading_items.append(item)
        elif tag == "label" and self._open_label:
            item = self._open_label.pop()
            item["text"] = norm(" ".join(item["text"]))
            self.label_items.append(item)
        elif tag == "option" and self._open_opt:
            item = self._open_opt.pop()
            item["text"] = norm(" ".join(item["text"]))
            if self.select_items:
                self.select_items[-1]["options"].append(item)

    def handle_data(self, data):
        if self._in == "script":
            self.script_texts.append(data)
            return
        if self._in == "style":
            return
        if self._in == "title":
            self.title += data
            return
        regs = self._regions()
        self.texts.append((regs, data))
        for group in (self._open_a, self._open_h, self._open_label, self._open_opt):
            for item in group:
                item["text"].append(data)

    # 사용자가 보는 것
    def text(self, region="main"):
        return norm(" ".join(t for regs, t in self.texts if region in regs and "head" not in regs))

    def all_text(self):
        return norm(" ".join(t for regs, t in self.texts if "head" not in regs))

    def links(self, region="main"):
        return [[l["text"], l["href"]] for l in self.link_items if region in l["regions"]]

    def menu_links(self):
        """메뉴의 링크마다 [글, 주소, 강조(active) 여부]."""
        return [[l["text"], l["href"], bool(l["li"] and "active" in l["li"])]
                for l in self.link_items if "menu" in l["regions"]]

    def headings(self, region="main"):
        return [[h["tag"], h["text"]] for h in self.heading_items if region in h["regions"]]

    def imgs(self, region="main"):
        return [[i["width"], i["height"], i["alt"]] for i in self.img_items if region in i["regions"]]

    def tags_in(self, region):
        return sorted({t for regs, t in self.tag_items if region in regs})

    def page_title(self):
        return norm(self.title)


def between(text, start, end=None):
    """text 에서 start 글 다음부터 end 글 앞까지."""
    i = text.index(start) + len(start) if start else 0
    j = text.index(end, i) if end else len(text)
    return norm(text[i:j])


# ---------------------------------------------------------------- 시각 고정

FIXED_MONDAY_NOON = _dt.datetime(2019, 4, 1, 12, 0)   # 월요일


@contextlib.contextmanager
def frozen_now(moment=FIXED_MONDAY_NOON):
    """매장의 영업 상태는 naive datetime.now() 에 달려 있다. 그 시각을 고정한다."""

    class Fake(_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return moment

    with mock.patch("bakerydemo.locations.models.datetime", Fake):
        yield


# ---------------------------------------------------------------- 테스트 틀

def feature(fid, keep, quirk=None):
    """keep.md 한 줄 = 테스트 하나. 끝에 모은 expect() 값을 tests/expected/<fid>.json 과 견준다."""

    def deco(fn):
        @functools.wraps(fn)
        def wrapper(self):
            self.got = {}
            fn(self)
            self._finish(fid, keep, quirk)

        return wrapper

    return deco


@override_settings(MEDIA_ROOT=MEDIA_TMP)
class FeatureCase(TestCase):
    maxDiff = None

    @classmethod
    def setUpTestData(cls):
        cache.clear()
        Site, Page = model("wagtailcore.Site"), model("wagtailcore.Page")
        # 원본 서버와 같은 예제 데이터: load_initial_data 와 같은 순서(미디어 복사는 setUpModule 에서 했다)
        Site.objects.filter(hostname="localhost").delete()
        Page.objects.filter(title="Welcome to your new Wagtail site!").delete()
        fixture = Path(settings.PROJECT_DIR) / "base" / "fixtures" / "bakerydemo.json"
        call_command("loaddata", str(fixture), verbosity=0)
        call_command("update_index", verbosity=0)

    def setUp(self):
        cache.clear()

    # 값 모으기
    def expect(self, name, value):
        self.got[name] = value

    def doc(self, path, status=200, **kw):
        response = self.client.get(path, **kw)
        self.assertEqual(response.status_code, status, f"{path} → {response.status_code}")
        return Doc(response.content.decode("utf-8"))

    def _finish(self, fid, keep, quirk):
        got = json.loads(json.dumps(self.got, ensure_ascii=False))
        path = EXPECTED_DIR / f"{fid}.json"
        if RECORD:
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = {"id": fid, "keep": keep, "quirk": quirk, "checks": got}
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            return
        self.assertTrue(path.exists(), f"기대값 파일이 없다: {path}")
        expected = json.loads(path.read_text(encoding="utf-8"))["checks"]
        self.assertEqual(sorted(expected), sorted(got), f"{fid}: 확인 항목의 이름이 다르다")
        for key in expected:
            with self.subTest(check=key):
                self.assertEqual(expected[key], got[key], f"{fid} / {key}")

    # 데이터 더하기 (예제 데이터에 없는 경우만 테스트 안에서 더한다)
    def add_page(self, parent_title, model_label, **fields):
        Page = model("wagtailcore.Page")
        parent = Page.objects.get(title=parent_title).specific
        instance = model(model_label)(**fields)
        parent.add_child(instance=instance)
        return instance


def static_sha256(src):
    rel = src.replace(settings.STATIC_URL, "", 1)
    found = finders.find(rel)
    return hashlib.sha256(Path(found).read_bytes()).hexdigest() if found else None
