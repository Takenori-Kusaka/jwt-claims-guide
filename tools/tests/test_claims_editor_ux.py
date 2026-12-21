# -*- coding: utf-8 -*-
"""The way through the design editor (docs/claims/, #53) in headless Chromium: open -> see -> fix -> review.

  pip install playwright && python -m playwright install chromium
  python -m pytest -q tools/tests/test_claims_editor_ux.py
  CLAIMS_EDITOR_UX_SHOTS=research/claims-editor/ux-2026-11-24 python -m pytest -q tools/tests/test_claims_editor_ux.py
      # also save the screenshots at 900px and 1280px

Skipped when Playwright or its browser is not installed (as test_claims_editor_ui.py). One test per criterion of #53:
  two builds served one after the other to a browser that keeps its HTTP cache (Cache-Control: max-age=600, as GitHub
  Pages): no exception, a banner when the files of two builds are read together, the review works after the reload;
  each kind of file opened alone shows its screen first, several show the dashboard; the screens of a file that is not
  open are dimmed and offer to add it; the dashboard lists what needs doing and links to it; a review is started in
  three actions from the first screen, through a stepper; no issue number, file path or internal jargon in the words
  of the screens; the editor and the menu fold on a narrow window.
"""
import functools
import http.server
import os
import re
import shutil
import socketserver
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS = os.path.join(ROOT, 'docs')
VIEWER = os.path.join(DOCS, 'claims')
EXAMPLES = os.path.join(ROOT, 'templates', 'examples')
SHOTS = os.environ.get('CLAIMS_EDITOR_UX_SHOTS')
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build_claims_viewer as bcv  # noqa: E402
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

# words of the implementation that a reader new to the guide does not know: not in headings, buttons or the menu
JARGON = ['CSP', 'connect-src', 'worker', 'Worker', 'Pyodide', 'rowHash', 'hash', 'ハッシュ', 'stale', 'tier', 'profile', 'claim_lint',
          'render', 'bundle', 'registry', 'anchor', 'lint', 'PR', 'JSON Schema', 'YAML のまま', 'レビューモード',
          # the words that #67 replaces on the screens (templates/glossary.md has the table): 台帳 -> クレーム一覧, ホップ -> 経路,
          # 観点 -> 確認事項, 検査の結果 -> 問題, 出どころ -> データ源 (#53); 縮小 Lite and 正本 are not shown
          '台帳', 'ホップ', '観点', '検査の結果', '出どころ', '縮小 Lite', '正本']
# （「概要」 was in this list while it named the dashboard; #67 asks for a tab 「概要」 on the claim detail screen）
# words of the body text that templates/glossary.md 5.1 replaces (the re-check of PR #72): 指摘 is a reviewer's word (the
# checks give 問題), the levels are エラー・警告・情報, and the screens do not say which tool is the authority
BODY_DENY = [re.compile(r'指摘はありません'), re.compile(r'検査の正'), re.compile(r'(?<![A-Za-z_])(?:error|warn|info) \d')]
FILE_IN_HEADING = re.compile(r'[A-Za-z0-9_*.-]+\.(?:ya?ml|md|json|js)\b|templates/|tools/')
# the rendered text of the page (visible text nodes), leaving out the labelled links to GitHub and a file shown as it is
RENDERED = '''() => {
  const out = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    const el = n.parentElement;
    if (!el || !n.textContent.trim()) continue;
    if (el.closest('script,style,[hidden],dialog:not([open])')) continue;
    if (el.closest('a[href^="https://github.com/"]') || el.closest('[data-file-preview]')) continue;
    if (el.checkVisibility && !el.checkVisibility()) continue;
    out.push(n.textContent);
  }
  return out.join(' ');
}'''
# the same, without the text that comes from the design document (sectionBlock of preview.js: data-design-text)
RENDERED_UI = RENDERED.replace("el.closest('[data-file-preview]')", "el.closest('[data-file-preview]') || el.closest('[data-design-text]')")
LABELS = '''() => {
  const pick = (sel) => Array.from(document.querySelectorAll(sel)).filter((e) => !e.closest('[hidden]') && (!e.checkVisibility || e.checkVisibility()))
    .filter((e) => !e.closest('.rv-q h3, [data-see], [data-anchor], table'))
    .map((e) => { const c = e.cloneNode(true); c.querySelectorAll('code,.small,.muted,.vh').forEach((x) => x.remove()); return [e.tagName, c.textContent.trim()]; });
  return pick('main h1, main h2, main h3, #start h1, #start h2, .top button, .top summary, main button, #start button, #nav a, #nav li.sep, main summary, main legend, '
    + '#review-bar button, #problems button, #problems th, .menu-items button, .menu-items label, dialog[open] h2, dialog[open] button, dialog[open] legend, dialog[open] label');
}'''


class _Server(http.server.SimpleHTTPRequestHandler):
    root = DOCS
    fail = set()
    cache = None

    def __init__(self, *a, **k):
        super().__init__(*a, directory=type(self).root, **k)

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.split('?')[0] in type(self).fail:
            self.send_error(503)
            return
        super().do_GET()

    def send_response(self, code, message=None):
        self._code = code
        super().send_response(code, message)

    def end_headers(self):
        if type(self).cache and getattr(self, '_code', 0) == 200:  # GitHub Pages caches what it serves; an error is not kept
            self.send_header('Cache-Control', type(self).cache)
        super().end_headers()


@unittest.skipIf(sync_playwright is None, 'playwright not installed')
class EditorUX(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.handler = type('H', (_Server,), {'root': DOCS, 'fail': set(), 'cache': None})
        cls.srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), cls.handler)
        cls.srv.daemon_threads = True
        cls.origin = f'http://127.0.0.1:{cls.srv.server_address[1]}'
        cls.base = cls.origin + '/claims/'
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        try:
            cls.browser = cls.pw.chromium.launch()
        except Exception as e:  # browser not installed
            cls.pw.stop()
            cls.srv.shutdown()
            raise unittest.SkipTest(f'chromium not available: {e}')
        if SHOTS:
            os.makedirs(os.path.join(ROOT, SHOTS), exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()

    def setUp(self):
        self.handler.root, self.handler.fail, self.handler.cache = DOCS, set(), None

    # ------------------------------------------------------------------ helpers
    def watch(self, pg):
        pg.problems = []
        pg.on('pageerror', lambda e: pg.problems.append('pageerror: ' + str(e)))
        pg.on('console', lambda m: pg.problems.append(f'console {m.type}: {m.text}') if m.type in ('error', 'warning') else None)
        return pg

    def open(self, width=1280, height=900):
        ctx = self.browser.new_context(viewport={'width': width, 'height': height})
        self.addCleanup(ctx.close)
        pg = self.watch(ctx.new_page())
        pg.goto(self.base)
        pg.wait_for_selector('#btn-sample-a')
        return pg

    def poll(self, pg, js, timeout=20, arg=None):
        end = time.time() + timeout
        while time.time() < end:
            v = pg.evaluate(js, arg) if arg is not None else pg.evaluate(js)
            if v:
                return v
            time.sleep(0.1)
        self.fail(f'timed out waiting for {js}')

    def h1(self, pg, text, timeout=10):
        self.poll(pg, 't => ((document.querySelector("main h1") || {}).textContent || "").includes(t)', arg=text, timeout=timeout)

    def go(self, pg, hash_, h1=None):
        pg.evaluate('h => { location.hash = h; }', hash_)
        if h1:
            self.h1(pg, h1)
        else:
            pg.wait_for_timeout(200)

    def shot(self, pg, name):
        if SHOTS:
            pg.screenshot(path=os.path.join(ROOT, SHOTS, name + '.png'), full_page=False)

    def files_of(self, letter, *names):
        return [os.path.join(EXAMPLES, 'scenario-' + letter, n) for n in names]

    def open_files(self, pg, paths):
        pg.set_input_files('#in-files', paths)
        self.poll(pg, '() => ClaimsEditor.state().open && document.querySelector("main h1")')

    # ------------------------------------------------------------------ 1. two builds and a browser cache
    def _two_builds(self, tmp):
        """v1: the editor of this tree with a changed editor.js, preview.js and review.js (a build before), re-stamped;
        v2: the editor as committed. Copied without their times, v2 after v1 (newer files, as a deploy)."""
        v1 = os.path.join(tmp, 'v1')
        shutil.copytree(VIEWER, os.path.join(v1, 'claims'), copy_function=shutil.copy)
        for n in ('editor.js', 'preview.js', 'review.js'):
            with open(os.path.join(v1, 'claims', n), 'a', encoding='utf-8', newline='\n') as f:
                f.write('\n// the build before (tools/tests/test_claims_editor_ux.py)\n')
        id1 = bcv.stamp_dir(os.path.join(v1, 'claims'))
        time.sleep(1.2)
        v2 = os.path.join(tmp, 'v2')
        shutil.copytree(VIEWER, os.path.join(v2, 'claims'), copy_function=shutil.copy)
        id2 = bcv.MARK_JS.search(open(os.path.join(VIEWER, 'data', 'build.js'), encoding='utf-8').read()).group(2)
        self.assertNotEqual(id1, id2)
        return v1, v2, id1, id2

    def _review_works(self, pg, name):
        pg.click('#btn-sample-a')
        self.poll(pg, '() => ClaimsEditor.state().open && window.ClaimsReview && ClaimsReview.ready()')
        pg.click('#btn-start-review')
        pg.fill('#rv-name', name)
        pg.click('#rv-start-go')
        self.poll(pg, 'n => ClaimsReview.me() === n', arg=name)
        self.h1(pg, '確認事項')  # a first review starts on the questions
        self.go(pg, '#/review/checklist', '確認事項')
        qid = pg.evaluate('() => document.querySelector(".rv-q").dataset.q')
        pg.check(f'.rv-q[data-q="{qid}"] input[value="yes"]')
        self.poll(pg, 'q => ClaimsReview.data().reviews.some(r => r.answers[q])', arg=qid)
        self.assertTrue(pg.locator('#nav a[data-view="review/checklist"]').count())

    def test_two_builds_in_a_row_with_the_browser_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            v1, v2, id1, id2 = self._two_builds(tmp)
            self.handler.cache = 'max-age=600'  # what GitHub Pages sends
            # (a) a reload after the deploy: the page is checked again, every URL is new, nothing old is mixed in
            self.handler.root = v1
            ctx = self.pw.chromium.launch_persistent_context(os.path.join(tmp, 'profile-a'), headless=True, viewport={'width': 1280, 'height': 900})
            try:
                pg = self.watch(ctx.new_page())
                pg.goto(self.base)
                pg.wait_for_selector('#btn-sample-a')
                self.assertEqual(pg.evaluate('() => window.CLAIMS_BUILD["editor.js"]'), id1)
                self._review_works(pg, '一つ目の版の人')
                self.handler.root = v2
                pg.reload()
                pg.wait_for_selector('#btn-sample-a')
                self.assertEqual(pg.evaluate('() => Object.values(window.CLAIMS_BUILD)'), [id2] * len(pg.evaluate('() => Object.values(window.CLAIMS_BUILD)')))
                self.assertFalse(pg.locator('#build-banner').count())
                self._review_works(pg, '二つ目の版の人')
                self.assertEqual(pg.problems, [])
            finally:
                ctx.close()
            # (b) the case of #53: index.html and editor.js of the build before still in the cache, review.js not
            # (it failed to load then), and the server has the new build: the files of two builds meet
            self.handler.root, self.handler.fail = v1, {'/claims/review.js'}
            ctx = self.pw.chromium.launch_persistent_context(os.path.join(tmp, 'profile-b'), headless=True, viewport={'width': 1280, 'height': 900})
            try:
                first = ctx.new_page()
                first.goto(self.base)
                first.wait_for_selector('#btn-sample-a')
                first.close()
                self.handler.root, self.handler.fail = v2, set()
                pg = self.watch(ctx.new_page())
                pg.goto(self.base)
                pg.wait_for_selector('#build-banner', timeout=10000)
                builds = pg.evaluate('() => window.CLAIMS_BUILD')
                self.assertEqual((builds['editor.js'], builds['review.js']), (id1, id2))  # really mixed
                self.assertIn('新しい版が公開されました。再読み込みしてください', pg.inner_text('#build-banner'))
                self.assertEqual(pg.get_attribute('#build-banner', 'role'), 'alert')
                self.shot(pg, '90_build_banner')
                self.assertEqual(pg.problems, [])  # no TypeError: review.js of the new build stops before using the old editor
                pg.click('#build-reload')
                pg.wait_for_selector('#btn-sample-a')
                self.poll(pg, 'id => Object.values(window.CLAIMS_BUILD).every(x => x === id)', arg=id2)
                self.assertFalse(pg.locator('#build-banner').count())
                self._review_works(pg, '再読み込みした人')
                self.assertEqual(pg.problems, [])
            finally:
                ctx.close()

    def test_a_data_file_of_another_build_is_not_used(self):
        # a sample from the server is of a newer build than the page: refused with the banner, not opened half way
        ctx = self.browser.new_context()
        self.addCleanup(ctx.close)
        pg = self.watch(ctx.new_page())
        stale = open(os.path.join(VIEWER, 'data', 'sample-a.js'), encoding='utf-8').read()
        stale = bcv.MARK_JS.sub(lambda m: m.group(1) + '0' * bcv.HASH_LEN + m.group(3), stale)
        ctx.route('**/data/sample-a.js*', lambda r: r.fulfill(status=200, content_type='text/javascript', body=stale))
        pg.goto(self.base)
        pg.wait_for_selector('#btn-sample-a')
        pg.click('#btn-sample-a')
        pg.wait_for_selector('#build-banner')
        self.poll(pg, '() => document.querySelector("#start-msg").textContent.includes("別の版")')
        self.assertFalse(pg.evaluate('() => ClaimsEditor.state().open'))
        self.assertEqual([x for x in pg.problems if 'pageerror' in x], [])

    def test_every_url_carries_its_content_hash(self):
        ctx = self.browser.new_context()
        self.addCleanup(ctx.close)
        urls = []
        ctx.on('request', lambda r: urls.append(r.url))
        pg = self.watch(ctx.new_page())
        pg.goto(self.base)
        pg.wait_for_selector('#btn-sample-a')
        pg.click('#btn-sample-b')
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
        self.go(pg, '#/lint')
        self.poll(pg, '() => ClaimsEditor.state().lint === "fresh"', timeout=120)
        mine = [u[len(self.base):] for u in urls if u.startswith(self.base) and u != self.base]
        ours = [u for u in mine if not u.startswith('vendor/pyodide/') or u.startswith('vendor/pyodide/pyodide.js')]
        self.assertTrue(ours)
        self.assertEqual([u for u in ours if '?v=' not in u], [])
        for u in ours:
            path, v = u.split('?v=')
            self.assertEqual(v, bcv.short_hash(open(os.path.join(VIEWER, *path.split('/')), 'rb').read().replace(b'\r\n', b'\n')
                                               if not path.startswith('vendor/') and not path.endswith('.zip') else open(os.path.join(VIEWER, *path.split('/')), 'rb').read()), u)
        self.assertEqual(pg.problems, [])

    # ------------------------------------------------------------------ 2. the first screen follows the file
    def test_the_first_screen_follows_the_opened_file(self):
        cases = [('claims.yaml', 'クレーム一覧', 'claims'), ('token_types.yaml', 'トークン目録', 'tokens'), ('hops.yaml', '経路の一覧', 'hops'),
                 ('catalog_answers.yaml', 'カタログへの回答', 'catalog')]
        for name, title, route in cases:
            pg = self.open()
            self.open_files(pg, self.files_of('a', name))
            self.h1(pg, title)
            self.assertEqual(pg.evaluate('() => location.hash'), '#/' + route, name)
            self.assertEqual(pg.problems, [], name)
            if name in ('claims.yaml', 'token_types.yaml'):
                for w in (900, 1280):
                    pg.set_viewport_size({'width': w, 'height': 900})
                    pg.wait_for_timeout(200)
                    self.shot(pg, f'{w}_02_open_{name.split(".")[0]}')
        # review.yaml alone: the review
        pg = self.open()
        self.open_files(pg, self.files_of('b', 'review.yaml'))
        self.poll(pg, '() => location.hash === "#/review" && ClaimsReview.ready()')
        self.h1(pg, 'レビュー')
        self.assertEqual(pg.evaluate('() => ClaimsReview.visibleNames().length'), 1)
        self.assertEqual(pg.evaluate('() => ClaimsEditor.state().designRel'), 'templates/examples/scenario-b')
        self.assertTrue(pg.is_visible('#rv-begin'))  # the rows to review, with the button that starts
        self.assertEqual(pg.problems, [])
        # several files: the dashboard
        pg = self.open()
        self.open_files(pg, self.files_of('a', 'claims.yaml', 'hops.yaml'))
        self.h1(pg, 'ダッシュボード')
        self.assertEqual(pg.evaluate('() => location.hash'), '#/dashboard')
        self.assertEqual(pg.problems, [])

    def test_screens_of_a_file_not_open_are_dimmed_and_offer_to_add_it(self):
        pg = self.open()
        self.open_files(pg, self.files_of('a', 'claims.yaml'))
        dim = pg.eval_on_selector_all('#nav a.nofile', 'els => els.map(e => e.dataset.view)')
        self.assertEqual(sorted(dim), sorted(['tokens', 'profile', 'lifecycle', 'hops', 'catalog']))
        self.assertFalse(pg.locator('#nav a.nofile[data-view="claims"]').count())
        self.assertIn('まだ開いていない', pg.text_content('#nav a[data-view="tokens"]'))
        self.go(pg, '#/tokens', 'トークン目録')
        self.assertTrue(pg.is_visible('[data-nofile="token_types.yaml"]'))
        self.assertIn('まだ開いていません', pg.inner_text('main'))
        with pg.expect_file_chooser() as fc:
            pg.click('#btn-nofile-add')
        fc.value.set_files(self.files_of('a', 'token_types.yaml'))
        self.poll(pg, '() => ClaimsEditor.state().files.includes("token_types.yaml")')
        self.go(pg, '#/tokens', 'トークン目録')
        self.poll(pg, '() => !document.querySelector("main [data-nofile]") && document.querySelector("main table")')
        self.assertFalse(pg.locator('#nav a.nofile[data-view="tokens"]').count())
        self.assertEqual(pg.problems, [])

    # ------------------------------------------------------------------ 3. the dashboard
    def test_the_dashboard_lists_what_needs_doing_and_links_to_it(self):
        pg = self.open()
        pg.click('#btn-sample-b')
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
        self.h1(pg, 'ダッシュボード')
        self.assertEqual(pg.evaluate('() => location.hash'), '#/dashboard')
        # an error and a row changed after its review
        pg.evaluate('() => ClaimsEditor.replaceText("claims.yaml", "  - id: C-aud\\n", "  - id: C-aud\\n    x_bogus: 1\\n")')
        # sample B already has 4 rows changed after its recorded review (#64, CHANGED_AFTER_REVIEW of test_review_record.py),
        # so the C-aud item is looked for among the stale items, not taken as the first one
        # (the dashboard lists the first 8 in the order of the record: C-aud is 4th, C-iss became 9th with core-6 pass 2, PR #123)
        stale_iss = '#dash-todo [data-todo-kind=stale]:has-text("claims:C-aud")'
        self.poll(pg, '() => document.querySelector("#dash-todo [data-todo-kind=error]") && [...document.querySelectorAll("#dash-todo [data-todo-kind=stale]")].some(e => e.textContent.includes("claims:C-aud"))')
        self.assertEqual(pg.locator(stale_iss).count(), 1)
        self.assertTrue(pg.locator('#dash-counts a[data-dash="claims"]').count())
        self.assertTrue(pg.is_visible('#dash-lint'))
        self.assertTrue(pg.is_visible('[data-dash-summary="review"]'))
        for w in (900, 1280):
            pg.set_viewport_size({'width': w, 'height': 900})
            pg.wait_for_timeout(200)
            self.shot(pg, f'{w}_03_dashboard')
        pg.click(stale_iss + ' a')
        self.h1(pg, '(C-aud)')
        self.go(pg, '#/dashboard', 'ダッシュボード')
        pg.click('#dash-todo [data-todo-kind=error] a')
        self.h1(pg, '(C-aud)')
        self.go(pg, '#/dashboard', 'ダッシュボード')
        pg.click('#dash-counts a[data-dash="claims"]')
        self.h1(pg, 'クレーム一覧')
        # the comments of a review that are not resolved, and the progress once a review is going on
        self.go(pg, '#/dashboard', 'ダッシュボード')
        pg.click('#dash-todo [data-todo-kind=question] a')
        self.h1(pg, 'コメント')
        pg.click('#btn-start-review')
        pg.fill('#rv-name', 'ダッシュボードの人')
        pg.click('#rv-start-go')
        self.poll(pg, '() => ClaimsReview.me()')
        self.go(pg, '#/dashboard', 'ダッシュボード')
        self.assertIn('ダッシュボードの人：確認済み 0 /', pg.inner_text('[data-dash-summary="review"]'))
        self.assertEqual(pg.problems, [])

    # ------------------------------------------------------------------ 4. the review: three actions, a stepper
    def test_a_review_is_started_in_three_actions(self):
        pg = self.open()
        pg.click('#btn-sample-a')
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
        for w in (900, 1280):
            pg.set_viewport_size({'width': w, 'height': 900})
            pg.wait_for_timeout(150)
            self.shot(pg, f'{w}_04_after_sample')
        pg.set_viewport_size({'width': 1280, 'height': 900})
        # 1. 「レビューを開始」 in the top bar, 2. the name, 3. 「レビューを開始」 of the dialog
        pg.click('#btn-start-review')
        pg.wait_for_selector('#rv-start[open]')
        pg.fill('#rv-name', '三回で始める人')
        pg.click('#rv-start-go')
        self.poll(pg, '() => ClaimsReview.me() === "三回で始める人"')
        self.h1(pg, '確認事項')  # the questions first, then the required rows
        # recording works from here, on the screens of the design too
        self.go(pg, '#/claim/C-iss', '(C-iss)')
        pg.click('[data-review-panel="claims:C-iss"] [data-viewed="claims:C-iss"]')
        self.poll(pg, '() => ClaimsReview.data().reviews.find(r => r.reviewer.name === "三回で始める人").viewed["claims:C-iss"]')
        self.assertEqual(pg.problems, [])

    def test_the_checklist_follows_the_data(self):
        # which questions are shown is decided by data/review.js (the class of each question, its conditions and its
        # priority: templates/review/triage.yaml of #56), not by the screen
        pg = self.open()
        pg.click('#btn-sample-a')
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
        n = pg.evaluate('''() => { const R = window.CLAIMS_VIEWER_DATA.review;
          R.questions.forEach((q, i) => { q.triage = i < 5 ? 'C' : i < 9 ? 'A' : 'B'; q.show_when = ['always']; q.priority = i < 3 ? 1 : i < 5 ? 3 : 2; });
          R.checklist.short = { priorities: [1, 2] }; return R.questions.length; }''')
        self.go(pg, '#/review/checklist', '確認事項')
        self.poll(pg, '() => document.querySelectorAll(".rv-q").length === 3')  # class C of a default priority
        self.assertEqual(pg.get_attribute('#rv-q-count', 'data-shown'), '3')
        pg.click('#rv-q-why summary')
        why = pg.inner_text('[data-table="hidden-reasons"]')
        self.assertIn('自動の検査で確かめる', why)
        self.assertIn('書き手が、提出の前に自分で確かめる', why)
        self.assertIn('優先 3', why)
        pg.click('#rv-q-all')
        self.poll(pg, 'n => document.querySelectorAll(".rv-q").length === n', arg=n)
        self.assertEqual(pg.problems, [])

    def test_the_checklist_shows_the_short_list_of_the_open_design_by_default(self):
        # #56: by default only the questions a reviewer answers (class C of templates/review/triage.yaml, priority 1,
        # a condition that holds for the open design or cannot be read) and the open prompts. The traits and the list
        # are the ones python tools/review_triage.py --design gives: the two samples and the two pilot designs
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        import review_triage as rt
        tri = rt.load(ROOT)
        counts = {}
        names = ('claims.yaml', 'token_types.yaml', 'hops.yaml', 'catalog_answers.yaml')
        designs = (('a', 'templates/examples/scenario-a', None), ('b', 'templates/examples/scenario-b', None),
                   ('pilot-b', 'research/pilot/scenario-b', names), ('pilot-c', 'research/pilot/scenario-c', names),
                   ('pilot-b without hops.yaml', 'research/pilot/scenario-b', names[:2] + names[3:]))
        # #58: scenario A with two IdPs declared as an array in catalog_answers.yaml (registry 0.3.0). Nothing else in
        # scenario A says "several IdPs", so the page and review_triage.py must both read the declaration
        two = tempfile.mkdtemp(prefix='claims-two-idps-')
        self.addCleanup(shutil.rmtree, two, True)
        for f in names:
            shutil.copy(os.path.join(ROOT, 'templates/examples/scenario-a', f), two)
        with open(os.path.join(two, 'catalog_answers.yaml'), encoding='utf-8') as f:
            text = f.read()
        # the whole idp block (core pass 3 added config_writers and its comments under it), up to the next top-level line
        m = re.search(r'^idp:\n  name: keycloak\n  version: "26\.8"\n(?:[ #].*\n)*?(?=\S)', text, re.M)
        self.assertTrue(m)
        old = m.group(0)
        with open(os.path.join(two, 'catalog_answers.yaml'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text.replace(old,'idp:\n  - {name: keycloak, version: "26.8", token_types: [AT]}\n  - {name: entra, version: "v2.0", token_types: [IDT]}\n'))
        designs += (('a with two IdPs', two, names),)
        for key, d, files in designs:
            reg = rt.load_design(os.path.join(ROOT, d))
            if files and 'hops.yaml' not in files:
                reg['hops'] = None
            states = {c: v['state'] for c, v in rt.read_traits(reg).items()}
            have = rt.traits(reg)
            on = {c for c, v in states.items() if v == 'on'}
            pg = self.open()
            if files:
                self.open_files(pg, [os.path.join(ROOT, d, f) for f in files])
            else:
                pg.click(f'#btn-sample-{key}')
            self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
            self.go(pg, '#/review/checklist', '確認事項')
            self.assertEqual(pg.evaluate('() => ClaimsReview.traits()'), states, key)
            want = {q['id'] for q in rt.selected(tri, have)}
            optional = {q['id'] for q in tri['questions'] if q.get('show_on_lint')}   # shown when their lint rule warned
            self.poll(pg, 'n => document.querySelectorAll(".rv-q").length >= n && document.querySelector("#rv-short-note")', arg=len(want))
            got = set(pg.evaluate('() => Array.from(document.querySelectorAll(".rv-q")).map(e => e.dataset.q)'))
            self.assertTrue(want <= got and got - want <= optional, (key, got ^ want))
            self.assertEqual(pg.evaluate('() => Array.from(document.querySelectorAll("#rv-prompts [data-prompt]")).map(e => e.dataset.prompt)'),
                             [p['id'] for p in rt.default_prompts(tri, have, on)])
            sl = pg.evaluate('() => ClaimsReview.shortList()')
            self.assertEqual(set(sl['optional']), {q['id'] for q in rt.optional(tri, have)}, key)
            self.assertEqual(sl['prompts'] + sl['morePrompts'], [p['id'] for p in rt.prompts(tri, have, on)], key)
            self.assertIn(f'全 168 件のうち {len(got)} 件を表示', pg.inner_text('#rv-q-count'))
            self.assertIn(f'「はい」「いいえ」で答える問い {len(got)} 件', pg.inner_text('#rv-short-note'))
            pg.click('#rv-q-why summary')
            reasons = dict(tuple(r) for r in pg.evaluate('''() => Array.from(document.querySelectorAll('[data-table="hidden-reasons"] tbody tr'))
              .map(tr => [tr.cells[1].textContent, Number(tr.cells[2].textContent)])'''))
            self.assertEqual(reasons[next(k for k in reasons if k.startswith('自動の検査で確かめる'))], 82)
            # the traits table: 当たる / 当たらない / 読めない, the same states as review_triage.py
            shown = {el.get_attribute('data-trait'): el.get_attribute('data-trait-value') for el in pg.locator('#rv-traits [data-trait]').all()}
            self.assertEqual(shown, {c: {'on': 'true', 'off': 'false', 'unknown': 'null'}[v] for c, v in states.items() if c != 'always'}, key)
            if 'unknown' in states.values():
                self.assertIn('読めない', pg.inner_text('#rv-traits'))
            # the rows a per-row question is answered for: the same draw as review_triage.py --seed
            if pg.locator('#rv-row-seed').count():
                pg.fill('#rv-row-seed', 'PR-72')
                self.assertEqual(pg.get_attribute('#rv-row-sample', 'data-rows').split(), rt.row_sample(tri, reg, 'PR-72')[0], key)
                # the sentence is words and links, not an array turned into a string (#53: 「,19, 行から ,3, 行）：,,http://…」)
                sample = pg.inner_text('#rv-row-sample')
                self.assertRegex(sample, r'^答える行（認可・識別子に使う \d+ 行から \d+ 行）：C-', key)
                self.assertNotIn('http', sample, key)
                self.assertNotIn(',', sample, key)
                self.assertEqual(pg.locator('#rv-row-sample a[data-sample-row]').count(), len(rt.row_sample(tri, reg, 'PR-72')[0]), key)
            counts[key] = len(want)
            if key == 'b':
                # "if time remains": the priority 2 questions and the other open prompts are one press away
                pg.click('#rv-q-more')
                self.poll(pg, 'n => document.querySelectorAll(".rv-q").length >= n', arg=len(want) + len(rt.optional(tri, have)))
                self.assertEqual(set(pg.evaluate('() => Array.from(document.querySelectorAll("[data-stage=more] .rv-q")).map(e => e.dataset.q)')),
                                 {q['id'] for q in rt.optional(tri, have)})
                self.assertEqual(pg.evaluate('() => document.querySelectorAll("#rv-prompts [data-prompt]").length'), len(rt.prompts(tri, have)))
                self.assertIn('more=1', pg.evaluate('() => location.hash'))
            if key == 'a':
                # the questions a machine or the author answers are one press away, and say who answers them
                pg.click('#rv-q-all')
                self.poll(pg, '() => document.querySelectorAll(".rv-q").length === 168')
                self.assertIn('L5', pg.locator('#q-dc-01 .rv-triage').text_content())
                self.assertIn('all=1', pg.evaluate('() => location.hash'))
            self.assertEqual(pg.problems, [])
            pg.close()
        self.assertNotEqual(counts['a'], counts['b'])
        self.assertGreater(counts['a with two IdPs'], counts['a'])
        self.assertGreaterEqual(counts['pilot-b without hops.yaml'], counts['pilot-b'])

    def test_a_review_can_be_recorded_from_the_short_list(self):
        # #56: the default view is enough to work in: answer a question of the short list (one sentence, with its hint
        # folded and its fields), and turn what an open prompt made the reviewer notice into a comment
        pg = self.open()
        pg.click('#btn-sample-b')
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
        pg.click('#btn-start-review')
        pg.fill('#rv-name', '短い一覧の人')
        pg.click('#rv-start-go')
        self.poll(pg, '() => ClaimsReview.me()')
        self.go(pg, '#/review/checklist', '確認事項')
        self.poll(pg, '() => document.querySelector("#rv-short-note")')
        self.assertTrue(pg.locator('#q-q-revocation-delivery').is_visible())
        self.assertIn('最悪で何分か', pg.inner_text('#q-q-revocation-delivery h3'))
        hint = pg.locator('#q-q-revocation-delivery .rv-hint')
        self.assertFalse(hint.locator('p').is_visible())  # folded
        hint.locator('summary').click()
        self.assertTrue(hint.locator('p').is_visible())
        self.assertTrue(pg.locator('#q-q-revocation-delivery [data-see]').count())
        # a reference to a section of the design shows its number and title; the ID is in the tooltip (#53)
        sees = pg.eval_on_selector_all('[data-see^="template:00_core#"]', 'els => els.map(e => [e.textContent, e.title, e.dataset.see])')
        self.assertTrue(sees)
        for text, title, ref in sees:
            self.assertTrue(text.startswith('設計書') and 'template:' not in text, text)
            self.assertIn(ref, title)
        # the other places are named in words too: the column of a file, a module of the templates (#53)
        sees = pg.eval_on_selector_all('#q-q-revocation-delivery [data-see], [data-see^="registry:claims#"]', 'els => els.map(e => [e.textContent, e.title, e.dataset.see])')
        for text, title, ref in sees:
            self.assertNotIn(':', text.replace('：', ''), text)
            self.assertIn(ref, title)
        self.assertIn('観点の問い q-revocation-delivery', pg.inner_text('#q-q-revocation-delivery h3'))
        self.assertEqual(pg.locator('#q-dc-01').count(), 0)
        pg.check('#q-q-revocation-delivery input[value="no"]')
        self.poll(pg, '() => ClaimsReview.data().reviews.some(r => r.answers["q-revocation-delivery"] && r.answers["q-revocation-delivery"].answer === "no")')
        pg.click('#rv-prompts [data-prompt="op-one-time"] button')
        self.poll(pg, '() => location.hash.startsWith("#/review/comments")')
        self.assertEqual(pg.problems, [])

    def test_the_start_screen_card_opens_files_for_a_review(self):
        pg = self.open()
        with pg.expect_file_chooser() as fc:
            pg.click('#btn-review')
        fc.value.set_files(self.files_of('b', 'claims.yaml', 'token_types.yaml', 'hops.yaml', 'catalog_answers.yaml', 'review.yaml'))
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready() && document.querySelector("#rv-start[open]")')
        self.assertEqual(pg.evaluate('() => location.hash'), '#/review')
        self.assertEqual(pg.get_attribute('#rv-start-records', 'data-reviewers'), '1')
        self.assertEqual(pg.evaluate('() => ClaimsReview.visibleNames().length'), 1)  # review.yaml came with the files
        self.assertEqual(pg.problems, [])

    def test_autosaved_designs_come_first_as_continue(self):
        pg = self.open()
        pg.evaluate('''() => {
          localStorage.setItem('claims-editor:autosave-enabled', '1');
          localStorage.setItem('claims-editor:autosave:v2:work/mine', JSON.stringify({ name: 'mine', label: '自分の設計書', designRel: 'work/mine', origin: 'files',
            profile: 'full', savedAt: '2026-11-24 10:00:00', files: { 'hops.yaml': 'hops: []\\n' } }));
        }''')
        pg.reload()
        pg.wait_for_selector('#autosave-box')
        order = pg.evaluate('() => Array.from(document.querySelectorAll("#start h2, #start .entries")).map(e => e.id || e.className)')
        self.assertEqual(order[0], 'recent-h')
        self.assertIn('続きから開く', pg.inner_text('#autosave-box'))
        for w in (900, 1280):
            pg.set_viewport_size({'width': w, 'height': 900})
            pg.wait_for_timeout(150)
            self.shot(pg, f'{w}_01_start_with_autosave')
        pg.click('[data-restore="work/mine"]')
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsEditor.state().files.join() === "hops.yaml"')
        self.assertEqual(pg.problems, [])

    # ------------------------------------------------------------------ 5. the words of the screens
    def _words(self, pg, where):
        """The problems of the words on the screen: collected in self.bad (all of them reported at once)."""
        text = pg.evaluate(RENDERED)
        for x in re.findall(r'.{0,30}#\d+.{0,10}', text):
            self.bad.append(f'{where}: an issue number on the screen: {x!r}')
        ui_text = pg.evaluate(RENDERED_UI)
        for rx in BODY_DENY:
            for x in rx.findall(ui_text):
                self.bad.append(f'{where}: a word of the body text that the glossary replaces: {x!r}')
        for tag, label in pg.evaluate(LABELS):
            if tag in ('H1', 'H2', 'H3') and FILE_IN_HEADING.search(label):
                self.bad.append(f'{where}: a file name as a heading: {label!r}')
            for j in JARGON:
                if re.search(r'(?<![A-Za-z_])' + re.escape(j) + r'(?![A-Za-z_])', label):
                    self.bad.append(f'{where}: the word {j!r} in a {tag}: {label!r}')

    def test_no_issue_numbers_file_names_or_jargon_on_the_screens(self):
        self.bad = []
        pg = self.open()
        self._words(pg, 'the start screen')
        for w in (900, 1280):
            pg.set_viewport_size({'width': w, 'height': 900})
            pg.wait_for_timeout(150)
            self.shot(pg, f'{w}_00_start')
        pg.set_viewport_size({'width': 1280, 'height': 900})
        pg.click('#btn-skeleton')
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
        screens = ['#/dashboard', '#/claims', '#/ledger', '#/tokens', '#/profile', '#/hops', '#/lifecycle', '#/catalog', '#/lint', '#/tables', '#/trace']
        for h in screens:
            self.go(pg, h)
            self._words(pg, h)
        pg.click('#ws-menu-btn')
        self._words(pg, 'the menu of the top bar')
        pg.keyboard.press('Escape')
        pg.click('#problems-toggle')
        self._words(pg, 'the problems panel')
        pg.click('#problems-close')
        pg.click('#btn-start-review')
        pg.wait_for_selector('#rv-start[open]')
        self._words(pg, 'the dialog of the review start')
        pg.fill('#rv-name', '言葉を見る人')
        pg.click('#rv-start-go')
        self.poll(pg, '() => ClaimsReview.me()')
        for h in ('#/review', '#/review/checklist', '#/review/comments', '#/review/record', '#/review/pa', '#/review/report', '#/review/col/claims/usage'):
            self.go(pg, h)
            pg.wait_for_timeout(200)
            self._words(pg, h)
        self.go(pg, '#/review')
        pg.locator('.rv-row .rv-row-title').first.click()
        pg.locator('.rv-row.open [data-add-comment]').click()
        self._words(pg, 'a row with the comment form')
        pg.click('#rv-submit')
        pg.wait_for_selector('#rv-submit-dialog[open]')
        self._words(pg, 'the dialog of the submission')
        pg.click('#rv-submit-cancel')
        self.assertEqual(self.bad, [], '\n'.join(self.bad))
        self.assertEqual(pg.problems, [])

    def test_no_file_names_or_jargon_in_the_labels_with_a_full_design(self):
        # scenario B with claim_lint run (every generated table, the review records): the headings, buttons and menu.
        # Its own text (the values of the design) may name issues; only the labels of the screens are checked here
        self.bad = []
        pg = self.open()
        pg.click('#btn-sample-b')
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
        self.go(pg, '#/lint')
        self.poll(pg, '() => ClaimsEditor.state().lint === "fresh"', timeout=120)
        for h in ['#/dashboard', '#/claims', '#/ledger', '#/claim/C-iss', '#/tokens', '#/token/KC_AT', '#/profile', '#/hops', '#/lifecycle', '#/catalog',
                  '#/lint', '#/tables', '#/trace', '#/review', '#/review/checklist', '#/review/comments', '#/review/record', '#/review/report']:
            self.go(pg, h)
            pg.wait_for_timeout(200)
            text = pg.evaluate(RENDERED)
            self._words(pg, h)
            self.bad = [b for b in self.bad if 'an issue number' not in b]
            self.assertTrue(text)
        self.assertEqual(self.bad, [], '\n'.join(self.bad))
        self.assertEqual(pg.problems, [])

    def test_the_screens_fit_a_1280_window_and_show_their_values_as_words(self):
        # #53 (the third reading): at 1280px no screen widens the page (a wide table scrolls in its own frame, the tabs
        # of a claim wrap), and no screen shows a value as code (JSON, a Markdown link, a doubled word)
        pg = self.open(width=1280)
        pg.click('#btn-sample-b')
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
        wide = '() => document.scrollingElement.scrollWidth - window.innerWidth'
        for hsh in ('#/claims', '#/tokens', '#/hops', '#/catalog', '#/trace', '#/profile', '#/lint', '#/claim/C-roles'):
            self.go(pg, hsh)
            pg.wait_for_timeout(300)
            self.assertLessEqual(pg.evaluate(wide), 0, hsh)
        # every tab of the claim is inside the screen
        self.assertTrue(pg.evaluate("""() => { const m = document.querySelector('main').getBoundingClientRect();
          const t = Array.from(document.querySelectorAll('#claim-tabs [role="tab"]'));
          return t.length > 3 && t.every((e) => { const r = e.getBoundingClientRect(); return r.right <= m.right + 1 && r.width > 0; }); }"""))
        # one spelling of a claim name with its namespace: the list and the detail
        name = pg.evaluate("""() => { const c = ClaimsPreview.helpers.registry().claims.claims.find((x) => x.namespace);
          return [c.id, ClaimsPreview.helpers.fullName(c)]; }""")
        self.go(pg, '#/claim/' + name[0])
        pg.wait_for_timeout(300)
        self.assertIn(name[1], pg.inner_text('main h1'))
        self.go(pg, '#/claims')
        pg.wait_for_timeout(300)
        self.assertIn(name[1], pg.inner_text(f'main tr:has(a[href="#/claim/{name[0]}"])'))
        # the questions: links instead of Markdown, no doubled words, the severities explained
        self.go(pg, '#/review/checklist')
        pg.wait_for_timeout(300)
        pg.click('#rv-q-all')
        pg.wait_for_timeout(300)
        text = pg.inner_text('main')
        for bad in ('[procedure.md](', '](./', '自動の検査 自動の検査', 'review:contrasts/', 'lint:L'):
            self.assertNotIn(bad, text)
        self.assertTrue(pg.eval_on_selector_all('main abbr[title]', 'els => els.some((e) => /^(Blocker|Major|Minor)$/.test(e.textContent))'))
        # the messages of claim_lint in the words of the screens; the rule names close their brackets
        self.go(pg, '#/lint')
        self.poll(pg, '() => ClaimsEditor.state().lint === "fresh"', timeout=120)
        msgs = pg.evaluate('() => ClaimsEditor.diagnostics().map((d) => d.message)')
        self.assertTrue(msgs)
        for m in msgs:
            self.assertIsNone(re.search(r'\S+・\S+・\S+ の両方', m), m)
            for bad in ('#4', '差集合'):
                self.assertNotIn(bad, m)
        titles = pg.eval_on_selector_all('main abbr[title], table[data-table="diagnostics"] tbody th code[title]', 'els => els.map((e) => e.title)')
        self.assertTrue(titles)
        for t in titles:
            self.assertEqual(t.count('（'), t.count('）'), t)
            self.assertEqual(t.count('('), t.count(')'), t)
        # the conditions that do not hold (drawn from the run of claim_lint) are words, not JSON
        self.go(pg, '#/profile')
        pg.wait_for_timeout(300)
        rest = pg.eval_on_selector_all('[data-effects-rest] li', 'els => els.map((e) => e.textContent)')
        self.assertTrue(rest)
        for t in rest:
            self.assertNotIn('{', t)
            self.assertNotIn('"', t)
        self.assertLessEqual(pg.evaluate(wide), 0)
        self.assertEqual(pg.problems, [])

    # ------------------------------------------------------------------ 5b. the fourth reading of #53: one test per display bug
    def _sample(self, letter, width=1280):
        pg = self.open(width=width)
        pg.click('#btn-sample-' + letter)
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
        return pg

    def test_d1_a_reference_does_not_repeat_its_kind(self):
        # 「対比表 対比表「…」」 on every question, 「判断の木 判断の木「…」」 on 20: the word before the link is the link's own
        pg = self._sample('a')
        self.go(pg, '#/review/checklist', '確認事項')
        pg.click('#rv-q-all')
        pg.wait_for_timeout(300)
        text = pg.evaluate('() => document.querySelector("main").textContent')
        self.assertIsNone(re.search(r'(対比表|判断の木)\s*\1', text))
        self.assertGreater(text.count('対比表「'), 100)
        self.assertGreater(text.count('判断の木「'), 10)
        # the section titles of the decision tree are words (no code marks, no ID of the leaf at the end)
        trees = pg.eval_on_selector_all('main a[data-ref^="review:decision_tree"]', 'els => els.map((e) => e.textContent)')
        self.assertTrue(trees)
        for t in trees:
            self.assertNotIn('`', t)
            self.assertIsNone(re.search(r'（[a-z0-9]+(?:-[a-z0-9]+)+）」$', t), t)
        self.assertEqual(pg.problems, [])

    def test_d2_no_markdown_code_marks_in_texts_and_tooltips(self):
        # the questions of a column on the detail screens and the tooltips of the fields showed `sub` with its backquotes
        pg = self._sample('b')
        for hsh in ('#/claim/C-iss', '#/claim/C-sub', '#/token/KC_AT', '#/hop/H1'):
            self.go(pg, hsh)
            pg.wait_for_timeout(300)
            for tab in pg.eval_on_selector_all('#claim-tabs [role="tab"]', 'els => els.map((e) => e.id)') or [None]:
                if tab:
                    pg.click('#' + tab)
                    pg.wait_for_timeout(80)
                bad = pg.evaluate('''() => {
                  const out = [];
                  const w = document.createTreeWalker(document.querySelector('main'), NodeFilter.SHOW_TEXT);
                  let n;
                  while ((n = w.nextNode())) if (n.textContent.includes('`')) out.push(n.textContent.slice(0, 80));
                  document.querySelectorAll('main [title]').forEach((e) => { if (e.title.includes('`')) out.push('title: ' + e.title.slice(0, 80)); });
                  return out; }''')
                self.assertEqual(bad, [], f'{hsh} {tab}')
        # the questions keep their code words as code
        self.go(pg, '#/claim/C-sub')
        self.assertTrue(pg.evaluate('() => Array.from(document.querySelectorAll("main [data-review] li code")).some((e) => e.textContent === "sub")'))
        self.assertEqual(pg.problems, [])

    def test_d3_the_escapes_of_the_report_file_are_explained(self):
        # 「G-&gt;&gt;P」: the file keeps the escapes of Markdown (it must equal tools/review_record.py's report); the screen
        # says above the frame how to read them, and the text is escaped once only
        pg = self._sample('b')
        self.go(pg, '#/review/report', 'レビューレポート')
        report = pg.text_content('#rv-report')
        self.assertIn('G-&gt;&gt;P', report)
        self.assertNotIn('&amp;gt;', report)
        self.assertTrue(pg.is_visible('#rv-report-escapes'))
        note = pg.inner_text('#rv-report-escapes')
        for x in ('&gt;', '「>」', '&amp;', '「&」'):
            self.assertIn(x, note)
        self.assertEqual(pg.problems, [])

    def test_d4_the_py_mark_of_the_current_item_can_be_read(self):
        pg = self._sample('a')
        contrast = '''() => {
          const m = document.querySelector('#nav a[aria-current="page"] .py');
          if (!m) return null;
          const rgb = (s) => s.match(/\\d+(\\.\\d+)?/g).slice(0, 3).map(Number);
          const lum = (c) => { const v = c.map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
          const a = lum(rgb(getComputedStyle(m).color)); const b = lum(rgb(getComputedStyle(m.closest('a')).backgroundColor));
          return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); }'''
        for hsh in ('#/lint', '#/profile'):
            self.go(pg, hsh)
            pg.wait_for_timeout(200)
            self.assertGreaterEqual(pg.evaluate(contrast), 4.5, hsh)
        self.assertEqual(pg.problems, [])

    def test_d5_no_warning_mark_when_there_is_no_problem(self):
        # the arrow that opens the list of problems was ▲, the mark of a warning, beside 「書式の問題はありません」
        pg = self._sample('a')
        self.poll(pg, '() => (document.querySelector("#problems-count") || {}).textContent')
        text = pg.inner_text('#problems-toggle')
        self.assertIn('問題はありません', text)
        for mark in ('▲', '⚠', '✖', '!'):
            self.assertNotIn(mark, text)
        self.assertEqual(pg.problems, [])

    def test_d6_the_whole_name_of_the_design_is_in_its_tooltip(self):
        pg = self._sample('b', width=900)
        label = pg.evaluate('() => ClaimsEditor.state().label || CLAIMS_VIEWER_DATA["sample-b"].label')
        self.assertTrue(label.startswith('シナリオ B'))
        self.assertIn(label, pg.get_attribute('#ws-name', 'title'))
        self.assertEqual(pg.problems, [])

    def test_d7_rule_tooltips_keep_the_space_after_a_code_word(self):
        # 「visible_toにいる」 「volatilityが」: the code marks were taken out with the space of the original
        pg = self._sample('a')
        rules = pg.evaluate('() => CLAIMS_VIEWER_DATA.review.rules')
        self.assertTrue(rules)
        jp = r'[぀-ヺー-ヿ㐀-鿿]'
        for k, v in rules.items():
            self.assertIsNone(re.search(r'[A-Za-z_]' + jp, v), f'{k}: {v}')
            self.assertNotIn('`', v)
        self.assertIn('visible_to にいる', rules['L65'])
        self.assertTrue(rules['L5'].startswith('volatility が'))
        self.assertEqual(pg.problems, [])

    def test_d8_an_empty_list_is_said_as_the_other_empty_values(self):
        pg = self._sample('b')
        for hsh in ('#/hop/H1', '#/claim/C-iss', '#/claim/C-roles', '#/profile', '#/token/KC_AT'):
            self.go(pg, hsh)
            pg.wait_for_timeout(250)
            text = pg.evaluate('() => document.querySelector("main").textContent')
            self.assertNotIn('[]（空）', text, hsh)
        self.go(pg, '#/claim/C-iss')
        pg.wait_for_timeout(250)
        for tab in pg.eval_on_selector_all('#claim-tabs [role="tab"]', 'els => els.map((e) => e.id)'):
            pg.click('#' + tab)
        empties = pg.eval_on_selector_all('main [data-empty-list]', 'els => els.map((e) => e.textContent)')
        for t in empties:
            self.assertEqual(t, '—（なし）')
        self.assertEqual(pg.problems, [])

    def test_the_words_of_the_fourth_reading(self):
        # the 11 terms that a reader of the screen alone could not read (research/claims-editor/ux-2026-11-24/ui-terms.md 8.)
        pg = self.open()
        start = pg.inner_text('#start')
        self.assertIn('書式の検査（JSON Schema）', start)
        self.assertIn('設計の規則の検査（claim_lint）', start)
        self.assertNotIn('new_design.py', start)
        pg.click('#btn-sample-b')
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
        # a reference to the case study says what kind of record it is
        self.go(pg, '#/claim/C-iss')
        pg.wait_for_timeout(300)
        for tab in pg.eval_on_selector_all('#claim-tabs [role="tab"]', 'els => els.map((e) => e.id)'):
            pg.click('#' + tab)
        refs = pg.eval_on_selector_all('main [data-casestudy]', 'els => els.map((e) => [e.dataset.casestudy, e.textContent, e.querySelector("a").title])')
        self.assertTrue(refs)
        for rid, text, title in refs:
            self.assertNotIn('jwt-claims-casestudy@', text)
            self.assertIn(rid, text)
            self.assertRegex(title, r'一覧表の行|実測')
        # 「● 採用 active」: the status of the definition in words
        self.assertIn('使用中（active）', pg.inner_text('[data-head="status"]'))
        # nested fields have headings, and local says what it means
        self.go(pg, '#/hop/H1')
        pg.wait_for_timeout(300)
        v = pg.inner_text('[data-col="validates"]')
        self.assertIn('方式 (mode)', v)
        self.assertIn('確かめること (checks)', v)
        self.assertIn('受け手が自分で署名を検証する', v)
        for hsh in ['#/claim/C-iss', '#/claim/C-sub', '#/claim/C-roles', '#/token/KC_AT', '#/token/INT_AT', '#/hop/H1', '#/hop/H2']:
            self.go(pg, hsh)
            pg.wait_for_timeout(200)
            for tab in pg.eval_on_selector_all('#claim-tabs [role="tab"]', 'els => els.map((e) => e.id)'):
                pg.click('#' + tab)
            bare = pg.eval_on_selector_all('main dl.obj > dt, main table.mini th', 'els => els.filter((e) => !e.querySelector("span")).map((e) => e.textContent)')
            self.assertEqual(bare, [], hsh)
        # a table wider than its frame says that it scrolls (its right columns were missed)
        self.go(pg, '#/claims')
        pg.wait_for_timeout(300)
        wide = pg.evaluate('() => Array.from(document.querySelectorAll("main .tablewrap")).filter((w) => w.scrollWidth > w.clientWidth + 2).length')
        self.assertGreater(wide, 0)
        self.assertGreaterEqual(pg.evaluate('() => document.querySelectorAll("main .scroll-hint").length'), wide)
        # the rules that do not exist yet and the proposals N<n> have a tooltip that says what they would check
        self.go(pg, '#/review/checklist', '確認事項')
        pg.click('#rv-q-all')
        pg.wait_for_timeout(300)
        tips = pg.eval_on_selector_all('main abbr.rule', 'els => els.map((e) => [e.textContent, e.title])')
        self.assertTrue(tips)
        for text, title in tips:
            self.assertNotRegex(title, r'^lint:')
            self.assertRegex(title, r'^[A-Z]+\d+[a-z]?：.{8,}')
        self.assertTrue(any(t == '規則の案 N5' and 'まだ無い規則の案' in title for t, title in tips))
        # L24 was made in core-misc (2026-12-19); L36 (dc-06, pa-07) is still a proposal
        self.assertTrue(any(t == '規則 L36' and 'まだ無い規則の案' in title for t, title in tips))
        # the two traits of the sender constraint do not read as a contradiction
        traits = pg.eval_on_selector_all('[data-trait^="sender_"]', 'els => els.map((e) => e.textContent)')
        self.assertEqual(len(traits), 2)
        for t in traits:
            self.assertIn('種別がある', t)
        self.assertEqual(pg.problems, [])

    def test_the_words_of_the_screens_drawn_by_the_checks(self):
        # R8 「最悪 1072 バイト（ヘッダーの行で 4166）」: the screen says what the second number is; the files named in the
        # notes of the generated sections are links (the fourth reading)
        pg = self._sample('b')
        self.go(pg, '#/lint')
        self.poll(pg, '() => ClaimsEditor.state().lint === "fresh"', timeout=120)
        msgs = [m for m in pg.evaluate('() => ClaimsEditor.diagnostics().map((d) => d.message)') if m.startswith('最悪 ')]
        self.assertTrue(msgs)
        for m in msgs:
            self.assertNotIn('ヘッダーの行で', m)
            self.assertIn('トークンだけの長さ', m)
            self.assertIn('上限と比べる長さ', m)
        # a file of the guide named in a text is a link to it
        self.go(pg, '#/lifecycle')
        pg.wait_for_timeout(400)
        files = pg.eval_on_selector_all('main a[data-repo-file]', 'els => els.map((e) => [e.dataset.repoFile, e.href])')
        self.assertTrue(any(f == 'templates/registry/README.md' and h.endswith('/blob/main/templates/registry/README.md') for f, h in files), files)
        self.go(pg, '#/profile')
        pg.wait_for_timeout(400)
        self.assertTrue(pg.locator('main a[data-repo-file="tools/claim_lint/RENDER.md"]').count())
        self.assertEqual(pg.problems, [])

    def test_the_py_mark_is_explained(self):
        pg = self.open()
        pg.click('#btn-sample-a')
        self.poll(pg, '() => ClaimsEditor.state().open')
        self.assertIn('Python で計算', pg.get_attribute('#nav a[data-view="lint"] .py', 'title'))
        self.assertIn('Python で計算', pg.inner_text('#nav-legend'))
        self.assertIn('数秒', pg.inner_text('#nav-legend'))

    # ------------------------------------------------------------------ 5. the fifth reading (#109)
    # research/claims-editor/ux-2026-11-24/ui-terms.md 9.: one test per display fault (D1-D6) and per change of behaviour
    NARROW_CELLS = '''() => Array.from(document.querySelectorAll('main table.mini td, main table.mini th')).filter((c) => c.checkVisibility())
      .filter((c) => c.getBoundingClientRect().width < 4 * parseFloat(getComputedStyle(c).fontSize)).map((c) => c.textContent.trim().slice(0, 30))'''
    CUT_VALUES = '''() => Array.from(document.querySelectorAll('main .col > .cv')).filter((c) => c.checkVisibility() && c.scrollWidth > c.clientWidth + 24)
      .map((c) => c.closest('.col').dataset.col)'''

    def test_d1_109_nested_tables_keep_room_for_their_values(self):
        # 「すべて開く」 on the claims of B with the editor and the menu open: cells of 120px, scope one letter a line, 100
        # values only seen by scrolling sideways (102 at 900px)
        for width in (1280, 900):
            with self.subTest(width=width):
                pg = self._sample('b', width)
                self.go(pg, '#/ledger', 'クレームを 1 件ずつ開く')
                pg.click('main .foldbar button')  # すべて開く
                pg.wait_for_timeout(500)
                self.assertGreater(pg.evaluate('() => document.querySelectorAll("main table.mini").length'), 50)
                self.assertEqual(pg.evaluate(self.NARROW_CELLS), [])
                self.assertLessEqual(len(pg.evaluate(self.CUT_VALUES)), 2, pg.evaluate(self.CUT_VALUES))
                # the heading of a column goes above its value where the frame is narrow
                col = pg.locator('main .col:has(table.mini)').first
                head, val = col.locator('.ch').bounding_box(), col.locator('.cv').bounding_box()
                self.assertGreaterEqual(val['y'], head['y'] + head['height'] - 1)
                self.assertEqual(pg.problems, [])
                pg.close()

    def test_d2_109_nested_lists_stay_in_their_frame(self):
        # the token detail (鍵のローテーション・鍵の取得元) and the claim detail (識別子の性質): the nested list went past the
        # right edge, its keys cut at 「(publish_」「(reassignal」, its values (3900・330・はい true) seen only by scrolling
        pg = self._sample('b')
        for hsh in ('#/token/KC_AT', '#/token/AT', '#/claim/C-sub'):
            self.go(pg, hsh)
            pg.wait_for_timeout(300)
            for tab in pg.eval_on_selector_all('#claim-tabs [role="tab"]', 'els => els.map((e) => e.id)') or [None]:
                if tab:
                    pg.click('#' + tab)
                self.assertEqual(pg.evaluate(self.CUT_VALUES), [], (hsh, tab))
                out = pg.evaluate('''() => Array.from(document.querySelectorAll('main dl.obj > dt')).filter((d) => d.checkVisibility()).filter((d) => {
                  const f = d.closest('.cv').getBoundingClientRect(); const r = d.getBoundingClientRect(); return r.right > f.right + 1; }).map((d) => d.textContent)''')
                self.assertEqual(out, [], (hsh, tab))
        self.assertEqual(pg.problems, [])

    def test_d3_109_the_design_rules_run_once_per_text_and_the_page_stays_usable_while_they_load(self):
        # after claim_lint had finished, the status line kept 「設計の規則の検査：検査中…」: each result scheduled the next run,
        # so claim_lint ran without end. And the first load (Pyodide) froze the page for tens of seconds in a real browser
        # (#109): the load says how long it may take, and the main thread is not blocked (the check runs in a Web Worker)
        pg = self._sample('a')
        pg.evaluate('''() => { window.__gaps = []; let last = performance.now();
          (function tick() { const n = performance.now(); if (n - last > 300) window.__gaps.push(Math.round(n - last)); last = n; window.__tick = setTimeout(tick, 50); })(); }''')
        pg.click('#btn-load-lint')
        loading = pg.inner_text('#lint-state')
        self.assertIn('数十秒', loading)
        self.assertIn('画面は使える', loading)
        self.poll(pg, '() => ClaimsEditor.state().lint === "fresh"', timeout=180)
        gaps = pg.evaluate('() => { clearTimeout(window.__tick); return window.__gaps; }')
        self.assertLess(max(gaps or [0]), 2500, gaps)  # no long freeze of the page while Pyodide loads and runs
        pg.evaluate('''() => { window.__runs = 0; window.__states = [];
          new MutationObserver(() => { const s = document.querySelector('#lint-state'); if (s) { window.__states.push(s.dataset.state); if (s.dataset.state === 'running') window.__runs++; } })
            .observe(document.querySelector('#status'), { childList: true, subtree: true }); }''')
        pg.wait_for_timeout(4000)
        self.assertEqual(pg.evaluate('() => window.__runs'), 0, pg.evaluate('() => window.__states'))
        self.assertIn('最新', pg.inner_text('#lint-state'))
        # an edit runs it once more, and then it rests again
        self.assertTrue(pg.evaluate('() => ClaimsEditor.replaceText("claims.yaml", "scenario: A", "scenario: A ")'))
        self.poll(pg, '() => window.__runs >= 1', timeout=30)
        self.poll(pg, '() => ClaimsEditor.state().lint === "fresh"', timeout=60)
        runs = pg.evaluate('() => window.__runs')
        pg.wait_for_timeout(3000)
        self.assertEqual(pg.evaluate('() => window.__runs'), runs)
        self.assertIn('最新', pg.inner_text('#lint-state'))
        self.assertEqual(pg.problems, [])

    def test_d4_109_the_report_explains_its_escapes_once(self):
        # two near-same notes above the frame of the report (「…Markdown のファイルそのままです」 and 「…文字のままです」)
        pg = self._sample('a')
        pg.click('#btn-start-review')
        pg.fill('#rv-name', '読む人')
        pg.click('#rv-start-go')
        self.poll(pg, '() => ClaimsReview.me() === "読む人"')
        self.go(pg, '#/review/report', 'レビューレポート')
        pg.click('#rv-report-words summary')
        text = pg.evaluate('() => document.querySelector("main").innerText')
        self.assertEqual(len(re.findall(r'下の枠は', text)), 1)
        self.assertIn('「ホップ」は、画面の「経路」と同じ', text)  # the word of the report file, said once
        self.assertEqual(pg.problems, [])

    def test_d5_109_a_value_word_is_not_bracketed_twice(self):
        # 「unverified（未確認（実際には確かめていない））」 on the four layers of lifetime. Sample B (the RT of sample A was
        # measured: reuse_detection "yes" since the merge of #119)
        pg = self._sample('b')
        self.go(pg, '#/lint')  # loads and runs the design rules (the table is drawn by them)
        self.poll(pg, '() => ClaimsEditor.state().lint === "fresh"', timeout=180)
        self.go(pg, '#/lifecycle')
        self.poll(pg, '() => document.querySelector("main").textContent.includes("unverified")')
        text = pg.evaluate('() => document.querySelector("main").textContent')
        self.assertNotIn('（未確認（', text)
        self.assertIn('未確認：実際には確かめていない', text)
        # and the note of the table says what checks it (「検査の正は L5（#6）」)
        self.assertNotIn('検査の正', text)
        self.assertIn('検査するのは規則 L5', text)
        # 5. 「（追跡 #16）」 in a reference of the issuance profile of sample A: the issue of this guide where the proposal is followed
        pg = self._sample('a')
        self.go(pg, '#/profile')
        pg.wait_for_timeout(300)
        self.assertNotIn('追跡 #', pg.evaluate('() => document.querySelector("main").textContent'))
        self.assertIn('GitHub の issue 16 で追跡', pg.evaluate('() => document.querySelector("main").textContent'))
        self.assertEqual(pg.problems, [])

    LINES_OF = '''(e) => { const r = document.createRange(); const out = []; let prev = null; let cur = ''; const t = e.textContent;
      const at = (i) => { let n = 0; for (const c of e.childNodes) { if (c.nodeType === 3) { if (i < n + c.length) return [c, i - n]; n += c.length; } } return null; };
      for (let i = 0; i < t.length; i++) { const p = at(i); if (!p) continue; r.setStart(p[0], p[1]); r.setEnd(p[0], p[1] + 1);
        const y = Math.round(r.getBoundingClientRect().top); if (prev !== null && y > prev + 2) { out.push(cur); cur = ''; } prev = y; cur += t[i]; }
      out.push(cur); return out; }'''

    def test_d6_109_dates_and_names_do_not_break_inside(self):
        # 900px: 「2026-11-23」 in two lines on 提出と記録; 「system.operations.t／enant」 on the claim detail
        pg = self._sample('b', 900)
        self.go(pg, '#/review/record', '提出と記録')
        cells = pg.locator('[data-table="submissions"] td.date')
        self.assertGreater(cells.count(), 0)
        for el in cells.all():
            self.assertEqual(len(pg.evaluate(self.LINES_OF, el.element_handle())), 1, el.inner_text())
        pg.close()
        pg = self._sample('a', 900)
        self.go(pg, '#/claim/C-tenant-id')
        pg.wait_for_timeout(300)
        seen = 0
        for tab in pg.eval_on_selector_all('#claim-tabs [role="tab"]', 'els => els.map((e) => e.id)'):
            pg.click('#' + tab)
            for el in pg.locator('main .ident').all():
                if not el.is_visible():
                    continue
                seen += 1
                lines = pg.evaluate(self.LINES_OF, el.element_handle())
                for ln in lines[:-1]:  # a line break only after a dot (or another separator), never inside a word
                    self.assertRegex(ln, r'[._:/-]$', lines)
        self.assertGreater(seen, 0)
        self.assertEqual(pg.problems, [])

    def test_the_words_of_the_fifth_reading(self):
        # the 12 terms of #109 (research/claims-editor/ux-2026-11-24/ui-terms.md 9.)
        pg = self._sample('b')
        # 1. the marks of the columns: a legend once, 「書かない（ツールが作る）」 for 生成, and 「Lite のとき：」 in a Full design
        self.go(pg, '#/profile')
        pg.wait_for_timeout(300)
        self.assertEqual(pg.get_attribute('#lite-legend', 'data-profile'), 'full')
        self.assertIn('書かない（ツールが作る）', pg.inner_text('#lite-legend'))
        marks = pg.eval_on_selector_all('main .col .lite', 'els => els.map((e) => e.textContent)')
        self.assertTrue(marks)
        self.assertTrue(all(m.startswith('Lite のとき：') for m in marks), marks[:3])
        self.assertFalse([m for m in marks if '生成' in m])
        self.assertIn('トークンを得る方式（grant）', pg.evaluate('() => document.querySelector("main").textContent'))  # not 「grant」 alone
        # 10. PDP is said in words where it is used; 9. the IDs of the questions of a column say their kind
        self.go(pg, '#/claim/C-roles')
        pg.wait_for_timeout(300)
        for tab in pg.eval_on_selector_all('#claim-tabs [role="tab"]', 'els => els.map((e) => e.id)'):
            pg.click('#' + tab)
        pg.evaluate('() => document.querySelectorAll("main details").forEach((d) => { d.open = true; })')
        pg.wait_for_timeout(200)
        self.assertNotRegex(pg.evaluate('() => document.querySelector("main").textContent'), r'(?<!（)PDP(?!）)')
        kinds = pg.eval_on_selector_all('main details[data-review] li', 'els => els.map((e) => e.textContent)')
        self.assertTrue(kinds)
        self.assertTrue(all(re.search(r'（(設計のチェックリスト|追加前の 25 問|アンチパターン|データ層の規則|流れの規則|観点の問い|開いた問い|確認事項)）', k) for k in kinds), kinds[:3])
        # 2 and 3: the open prompts, and the priority apart from the reason
        self.go(pg, '#/review/checklist', '確認事項')
        note = pg.inner_text('#rv-short-note')
        self.assertNotIn('答えの決まっていない', note)
        self.assertIn('コメントで答える問い', note)
        pg.click('#rv-q-why summary')
        heads = pg.eval_on_selector_all('[data-table="hidden-reasons"] thead th', 'els => els.map((e) => e.textContent)')
        self.assertEqual(heads, ['優先度', '出していない理由', '件数'])
        rows = pg.eval_on_selector_all('[data-table="hidden-reasons"] tbody tr', 'els => els.map((tr) => [tr.cells[0].textContent, tr.cells[1].textContent])')
        self.assertFalse([r for r in rows if re.match(r'優先 \d|時間があれば（優先', r[1])], rows)  # the priority is not written into the reason
        self.assertEqual(len({r[1] for r in rows if r[1].startswith('既定では出さない')}), 1)
        # 4. 手書き in the 25 questions
        self.go(pg, '#/review/pa?q=8', '追加前の 25 問の回答')
        pa = pg.inner_text('[data-table="pa"]')
        self.assertNotRegex(pa, r'(^|\s)手書き(\s|$)')
        self.assertIn('書き手の記述', pa)
        # 12. the summary written by the migration of a v1 record is explained next to it
        self.go(pg, '#/review/record', '提出と記録')
        self.assertTrue(pg.locator('[data-migrated-summary]').count())
        self.assertIn('古い形式（v1）', pg.inner_text('[data-migrated-summary]'))
        # 7 and 8: after the design rules have run
        self.go(pg, '#/lint')
        self.poll(pg, '() => ClaimsEditor.state().lint === "fresh"', timeout=180)
        pg.wait_for_timeout(300)
        opt = pg.inner_text('#lint-profile option[value="lite"]')
        self.assertNotIn('主体の状態 × 層の全セル', opt)
        self.assertIn('利用者の状態', opt)
        self.assertIn('2 因子の組み合わせの検討', pg.inner_text('main tr[data-row="pairwise"]'))
        pg.click('#problems-toggle')
        self.assertIn('2 因子の組み合わせの検討（pairwise）', pg.locator('#problems-panel tr[data-rule="R6"] .pb-place').first.inner_text())
        msgs = pg.evaluate('() => ClaimsEditor.diagnostics().map((d) => d.message).join("\\n")')
        self.assertNotIn('ホップ', msgs)
        self.assertNotRegex(msgs, r'(?<!（)PDP(?!）)')
        # the generated table of the routes says 経路 (「このホップのトークンに載る台帳の行が無い」)
        self.go(pg, '#/hops')
        pg.wait_for_timeout(300)
        self.assertNotIn('ホップ', pg.evaluate('() => Array.from(document.querySelectorAll("main table")).map((t) => t.textContent).join(" ")'))
        # the pending questions of the mechanisms table do not contradict the mechanisms named next to them
        self.go(pg, '#/tables')
        pg.wait_for_timeout(300)
        text = pg.evaluate('() => document.querySelector("main").textContent')
        self.assertNotIn('この問いは整備中', text)
        self.assertIn('仕組みは候補', text)
        self.assertEqual(pg.problems, [])

    def test_the_skeleton_says_its_blank_fields_in_one_line(self):
        # 11. the skeleton showed 79 errors like 「型が違う（null。スキーマは string）（scenario；type）」 on its dashboard
        pg = self.open()
        pg.click('#btn-skeleton')
        self.poll(pg, '() => ClaimsEditor.state().open')
        self.go(pg, '#/dashboard', 'ダッシュボード')
        diags = pg.evaluate('() => ClaimsEditor.diagnostics()')
        blank = [d for d in diags if d['rule'] == 'TODO']
        self.assertGreater(len(blank), 20)
        self.assertTrue(all(d['source'] == 'schema' and d['message'].startswith('未記入（') for d in blank))
        self.assertFalse([d for d in diags if d['source'] == 'schema' and re.match(r'型が違う（null|書式（pattern）に合わない', d['message'])])
        line = pg.locator('#dash-todo [data-todo-kind="blank"]')
        self.assertEqual(line.count(), 1)
        self.assertIn(f'{len(blank)} 件', line.inner_text())
        self.assertFalse([t for t in pg.eval_on_selector_all('#dash-todo [data-todo-kind="error"]', 'els => els.map((e) => e.textContent)') if '未記入' in t])
        # the line goes to the problems with only the blank fields; the panel folds them
        pg.click('#dash-todo [data-todo-kind="blank"] a')
        self.h1(pg, '問題')
        self.assertTrue(pg.locator('#lint-only-rule').count())
        pg.click('#problems-toggle')
        self.assertIn(f'未記入 {len(blank)} 件', pg.inner_text('#problems-todo summary'))
        self.assertEqual(pg.problems, [])

    def test_the_tooltips_of_the_rules_come_with_the_review_data_and_its_failure_is_said(self):
        # PR #102 (2, 3): a line of the problems list drawn before data/review.js had come got its tooltip only at the next
        # drawing; and no test covered data/review.js late or not readable
        pg = self.open()
        held = []
        pg.route('**/data/review.js*', lambda r: held.append(r))
        pg.click('#btn-sample-a')
        self.poll(pg, '() => ClaimsEditor.state().open')
        pg.evaluate('''() => ClaimsEditor.problems.inject([{ source: 'claim_lint', severity: 'warn', rule: 'L5', message: '試しの問題', target: 'claims:C-tenant-id' }])''')
        pg.click('#problems-toggle')
        self.assertFalse(pg.get_attribute('#problems-panel tr[data-rule="L5"] code', 'title'))
        end = time.time() + 10
        while not held and time.time() < end:
            pg.wait_for_timeout(100)
        self.assertTrue(held)
        held[0].continue_()
        self.poll(pg, '() => window.ClaimsReview && ClaimsReview.ready()')
        self.poll(pg, '() => (document.querySelector(\'#problems-panel tr[data-rule="L5"] code\') || {}).title')
        self.assertRegex(pg.get_attribute('#problems-panel tr[data-rule="L5"] code', 'title'), r'^L5：.{8,}')
        # the questions of a column (from the same file) are on a detail screen
        self.go(pg, '#/claim/C-tenant-id')
        self.poll(pg, '() => document.querySelectorAll("main details[data-review]").length > 0')
        self.assertEqual(pg.problems, [])
        pg.close()
        # not readable: the review says so, the screens of the design still work
        pg = self.open()
        pg.route('**/data/review.js*', lambda r: r.abort())
        pg.click('#btn-sample-a')
        self.poll(pg, '() => ClaimsEditor.state().open')
        pg.wait_for_selector('#confirm')
        self.assertIn('レビューを使えません', pg.inner_text('#confirm'))
        pg.click('#confirm button')
        self.go(pg, '#/claim/C-tenant-id')
        self.poll(pg, '() => document.querySelector("main h1")')
        self.assertEqual(pg.locator('main details[data-review]').count(), 0)
        self.assertEqual([p for p in pg.problems if 'review.js' not in p and 'ERR_FAILED' not in p and 'Failed to load' not in p], [])

    # ------------------------------------------------------------------ 5c. the reread of the branch of #109 (a separate session)
    def _reviewing(self, letter, width=1280):
        pg = self._sample(letter, width)
        pg.click('#btn-start-review')
        pg.fill('#rv-name', '読む人')
        pg.click('#rv-start-go')
        self.poll(pg, '() => ClaimsReview.me() === "読む人"')
        return pg

    def test_r109_1_the_25_questions_of_the_skeleton_have_their_text(self):
        # the skeleton has no claim_request_*.md: the choices read 「問 1：」〜「問 25：」 with nothing after them
        pg = self.open()
        pg.click('#btn-skeleton')
        self.poll(pg, '() => ClaimsEditor.state().open && ClaimsReview.ready()')
        self.go(pg, '#/review/pa', '25 問')
        opts = pg.eval_on_selector_all('#rv-pa-q option', 'os => os.slice(1).map((o) => o.textContent)')
        self.assertEqual(len(opts), 25)
        self.assertEqual([o for o in opts if re.fullmatch(r'問 \d+：\s*', o)], [])
        self.assertIn('受け手はこのクレームで何を決めるか', opts[0])
        self.assertEqual(pg.problems, [])

    def test_r109_2_the_untouched_kinds_of_the_skeleton_are_not_read_as_decisions(self):
        # the skeleton starts all 17 kinds as 却下 with no reason; the inventory showed 17 「却下」 as if decided
        pg = self.open()
        pg.click('#btn-skeleton')
        self.poll(pg, '() => ClaimsEditor.state().open')
        self.go(pg, '#/tokens', 'トークン目録')
        note = pg.locator('main p[data-untouched-reject]')
        self.assertEqual(note.count(), 1)
        self.assertEqual(note.get_attribute('data-untouched-reject'), '17')
        self.assertIn('雛形は、カタログの全種類を「却下」で始めます', note.inner_text())
        self.go(pg, '#/token/ID_TOKEN', 'ID_TOKEN')
        self.assertIn('雛形の初期値のまま', pg.inner_text('main [data-untouched-reject]'))
        # a design whose rejected kinds have their reasons says nothing
        pg2 = self._sample('b')
        self.go(pg2, '#/tokens', 'トークン目録')
        self.assertEqual(pg2.locator('main [data-untouched-reject]').count(), 0)
        self.assertEqual(pg.problems + pg2.problems, [])

    def test_r109_3_the_count_of_all_questions_does_not_contradict_itself(self):
        # 「全 168 件のうち 17 件を表示（いまは、全件を表示しています）」
        pg = self._sample('b')
        self.go(pg, '#/review/checklist', '確認事項')
        shown = int(pg.get_attribute('#rv-q-count', 'data-shown'))
        pg.click('#rv-q-all')
        self.poll(pg, '() => document.querySelector("#rv-q-all").getAttribute("aria-pressed") === "true"')
        t = pg.inner_text('#rv-q-count')
        self.assertIn(f'全 168 件を表示（この設計書に当てはまる問いは {shown} 件）', t)
        self.assertNotIn('件のうち', t)
        self.assertEqual(pg.locator('.rv-q').count(), 168)
        self.assertEqual(pg.problems, [])

    def test_r109_4_the_badge_of_personal_data_names_its_axis(self):
        # 「◆ 個人情報：個人情報」: the label and the value were the same word
        pg = self._sample('b')
        self.go(pg, '#/claim/C-user-id', '(C-user-id)')
        t = pg.inner_text('main .cbadges')
        self.assertIn('個人情報の区分：個人情報', t)
        self.assertNotIn('個人情報：個人情報', t.replace('区分：', ''))
        self.assertEqual(pg.problems, [])

    def test_r109_5_6_the_head_of_a_claim_shows_every_token_and_its_name_at_900(self):
        # 「入るトークン」 scrolled inside its cell (TASK_AT hidden, no sign of it); at 900px the issuer URL, INT_AT_PAYROLL and
        # the heading 「https://claims.example.com/.user_id」 were cut at the right edge
        for width in (1280, 900):
            pg = self._sample('b', width)
            self.go(pg, '#/claim/C-user-id', '(C-user-id)')
            cut = pg.evaluate('''() => Array.from(document.querySelectorAll('.chead dd')).filter((d) => d.scrollHeight > d.clientHeight + 1 || d.scrollWidth > d.clientWidth + 1).map((d) => d.textContent.slice(0, 40))''')
            self.assertEqual(cut, [], width)
            self.assertIn('TASK_AT', pg.inner_text('.chead'))
            # every code of the head is inside its cell
            out = pg.evaluate('''() => Array.from(document.querySelectorAll('.chead dd code, .chead dd a')).filter((c) => { const r = c.getBoundingClientRect(); const d = c.closest('dd').getBoundingClientRect(); return r.right > d.right + 1; }).map((c) => c.textContent)''')
            self.assertEqual(out, [], width)
            hd = pg.evaluate('''() => { const h = document.querySelector('main h1'); const r = h.getBoundingClientRect(); const m = document.querySelector('main').getBoundingClientRect(); return [h.scrollWidth - h.clientWidth, Math.round(r.right - m.right)]; }''')
            self.assertLessEqual(hd[0], 0, width)
            self.assertLessEqual(hd[1], 0, width)
            self.assertEqual(pg.problems, [])

    def test_r109_7_a_finding_on_a_whole_file_is_said_in_words(self):
        # the skeleton's empty claim list was placed at 「claims:claims」
        pg = self.open()
        pg.click('#btn-skeleton')
        self.poll(pg, '() => ClaimsEditor.state().open')
        self.go(pg, '#/lint', '問題')
        self.poll(pg, '() => ClaimsEditor.state().lint === "fresh"', timeout=180)
        pg.wait_for_timeout(300)
        text = pg.evaluate('() => document.querySelector("main").textContent')
        self.assertNotIn('claims:claims', text)
        self.assertIn('クレーム一覧（claims.yaml）の全体', text)
        self.assertEqual(pg.problems, [])

    def test_r109_8_the_submit_dialog_says_what_is_left_in_words_and_keeps_ids_whole(self):
        # 「dc-05、q-value-vocabulary、ap-1-7」: bare IDs, no tooltip; 「C-↵dpop-htu」 broke at the hyphen
        for width in (1280, 900):
            pg = self._reviewing('b', width)
            pg.click('#rv-submit')
            pg.wait_for_selector('#rv-submit-left')
            items = pg.eval_on_selector_all('#rv-submit-left [data-left-q]', 'els => els.map((a) => [a.textContent, a.parentElement.textContent])')
            self.assertTrue(items)
            for qid, li in items:
                self.assertGreater(len(li.strip()), len(qid) + 5, li)  # the start of the question after its ID
            self.assertEqual(pg.evaluate('''() => Array.from(document.querySelectorAll('#rv-submit-left a')).filter((a) => a.getClientRects().length > 1).map((a) => a.textContent)'''), [], width)
            rows = pg.eval_on_selector_all('#rv-submit-left a:not([data-left-q])', 'els => els.map((a) => a.title)')
            self.assertTrue(rows and all(rows), rows)
            self.assertEqual(pg.problems, [])

    def test_r109_9_the_menu_says_why_the_review_comes_first(self):
        # the section 「レビュー」 moved above 「設計書の画面」 on the review screens without a word
        pg = self._sample('a')
        self.go(pg, '#/dashboard', 'ダッシュボード')
        self.assertEqual(pg.locator('#nav-order').count(), 0)
        pg.click('#btn-start-review')
        pg.fill('#rv-name', '読む人')
        pg.click('#rv-start-go')
        self.poll(pg, '() => ClaimsReview.me() === "読む人"')
        self.go(pg, '#/review')
        self.poll(pg, '() => !!document.querySelector("#nav-order")')
        self.assertIn('メニューの上にレビューの画面', pg.inner_text('#nav-order'))
        self.assertEqual(pg.problems, [])

    def test_r109_10_11_the_screens_made_by_the_design_rules_start_them_and_the_legend_follows_the_marks(self):
        # the issuance profile and the four layers waited at 「まだ動かしていません」 while 「問題」 started by itself; the
        # issuance profile of the Full sample B showed the legend of the Lite marks with every mark folded away
        pg = self._sample('b')
        self.go(pg, '#/profile', '発行方式')
        self.assertNotEqual(pg.evaluate('() => ClaimsEditor.state().lint'), 'off')
        self.poll(pg, '() => ClaimsEditor.state().lint === "fresh"', timeout=180)
        self.go(pg, '#/profile', '発行方式')
        pg.wait_for_timeout(300)
        marks = pg.evaluate('''() => Array.from(document.querySelectorAll('main .col > .ch .lite')).map((e) => e.checkVisibility())''')
        self.assertTrue(marks)
        self.assertFalse(any(marks))
        self.assertEqual(pg.locator('#lite-legend').count(), 0)
        pg.evaluate('''() => { const d = document.querySelector('main .col > .ch .lite').closest('details'); d.open = true; }''')
        self.poll(pg, '() => !!document.querySelector("#lite-legend")')
        # who 「platform」 is, on the four layers (the generated table)
        self.go(pg, '#/lifecycle', '寿命')
        pg.wait_for_timeout(300)
        text = pg.evaluate('() => document.querySelector("main").textContent')
        self.assertIn('基盤の運用者：IdP・入口を運用する側', text)
        self.assertNotIn('ホップ', text)
        self.assertEqual(pg.problems, [])

    def test_r109_12_the_comment_button_of_a_column_says_what_it_does(self):
        # the lead says 「コメントを追加」, the button of a column said 「コメント」
        pg = self._reviewing('a')
        self.go(pg, '#/review')
        pg.wait_for_selector('.rv-row')
        b = pg.locator('.rv-row').first.get_attribute('data-anchor')
        pg.click(f'.rv-row[data-anchor="{b}"] .rv-row-title')
        texts = pg.eval_on_selector_all('.rv-row.open [data-add-comment-col]', 'els => els.map((e) => e.textContent.trim())')
        self.assertTrue(texts)
        self.assertEqual(set(texts), {'コメントを追加'})
        self.assertIn('「コメントを追加」', pg.evaluate('() => document.querySelector("main").textContent'))
        self.assertEqual(pg.problems, [])

    def test_r109_13_the_name_of_the_design_gets_two_lines_at_900(self):
        # 「シナリオ B（社内の業務システムと…」 was cut on one line at 900px
        pg = self._sample('b', 900)
        # two lines are shown before it is cut (how much of the name fits depends on the fonts: Linux on CI needs more
        # than two lines), and the whole name is in the tooltip
        r = pg.evaluate('''() => { const e = document.querySelector('#ws-name'); const lh = parseFloat(getComputedStyle(e).lineHeight);
          return [e.clientHeight / lh, e.scrollHeight > e.clientHeight + 1, e.textContent, e.title]; }''')
        if r[1]:
            self.assertGreaterEqual(r[0], 1.9, r)
        self.assertTrue(r[3].startswith(r[2]), r)
        self.assertEqual(pg.problems, [])

    def test_r109_the_words_of_the_reread(self):
        pg = self._reviewing('b')
        # slide links say the slide, not 「slide:p06-…」
        self.go(pg, '#/claim/C-iss', '(C-iss)')
        links = pg.eval_on_selector_all('a[data-slide]', 'els => els.map((a) => a.textContent)')
        self.assertTrue(links)
        self.assertEqual([t for t in links if t.startswith('slide:')], [])
        self.assertTrue(all(re.match(r'スライド \d+：', t) for t in links), links[:3])
        # who 「platform」 is, on the claim detail (段ごとの書き手)
        pg.evaluate('() => document.querySelectorAll("main [hidden]").forEach((e) => { e.hidden = false; })')
        self.assertIn('基盤の運用者：IdP・入口を運用する側', pg.evaluate('() => document.querySelector("main").textContent'))
        # the escalation criteria by their names; the hidden reasons once each
        self.go(pg, '#/review/checklist?all=1', '確認事項')
        pg.wait_for_timeout(300)
        text = pg.evaluate('() => document.querySelector("main").textContent')
        self.assertNotIn('escalation の', text)
        self.assertIn('専門家に回す基準「独自の暗号」', text)
        self.go(pg, '#/review/checklist', '確認事項')
        whys = pg.eval_on_selector_all('[data-table="hidden-reasons"] tbody tr', 'rs => rs.map((r) => r.cells[1].textContent)')
        self.assertTrue(whys)
        self.assertEqual(len(whys), len(set(whys)), whys)
        # the column of the 25 answers that moves to the file has a heading
        self.go(pg, '#/review/pa?q=1', '25 問')
        self.assertEqual(pg.eval_on_selector_all('[data-table="pa"] thead th', 'els => els.map((e) => e.textContent.trim()).filter((t) => !t)'), [])
        # R8 also says the duplicate candidates; the kind of check of the editor itself says it is a check
        self.assertIn('重複の候補', pg.evaluate('() => CLAIMS_VIEWER_DATA.review.rules.R8'))
        self.go(pg, '#/lint', '問題')
        opts = pg.eval_on_selector_all('main form.filters select option', 'os => os.map((o) => o.textContent)')
        self.assertNotIn('レビューの記録が指す行の名前（一意か）', opts)
        self.assertEqual(pg.problems, [])

    # ------------------------------------------------------------------ 6. a narrow window
    def test_the_editor_and_the_menu_fold_on_a_narrow_window(self):
        pg = self.open(width=900)
        pg.click('#btn-sample-a')
        self.poll(pg, '() => ClaimsEditor.state().open')
        self.assertEqual(pg.get_attribute('#btn-toggle-nav', 'aria-expanded'), 'false')  # folded where it is narrow
        self.assertFalse(pg.is_visible('#side-nav'))
        self.assertTrue(pg.is_visible('#pane-left'))
        self.assertLessEqual(pg.evaluate('document.documentElement.scrollWidth'), 901)
        main_w = pg.evaluate('() => document.querySelector("#main").getBoundingClientRect().width')
        pg.click('#btn-toggle-editor')
        self.assertEqual(pg.get_attribute('#btn-toggle-editor', 'aria-expanded'), 'false')
        self.assertFalse(pg.is_visible('#pane-left'))
        self.assertGreater(pg.evaluate('() => document.querySelector("#main").getBoundingClientRect().width'), main_w + 200)
        pg.focus('#btn-toggle-nav')
        pg.keyboard.press('Enter')
        self.assertTrue(pg.is_visible('#side-nav'))
        # a jump to a line opens the folded editor
        self.go(pg, '#/claim/C-iss', '(C-iss)')
        pg.click('[data-reveal="claims:C-iss"]')
        self.assertTrue(pg.is_visible('#pane-left'))
        self.assertEqual(pg.problems, [])


if __name__ == '__main__':
    unittest.main()
