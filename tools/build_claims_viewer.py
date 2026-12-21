# -*- coding: utf-8 -*-
"""Build the data of the design-document editor (#49; was the viewer of #36, GitHub Pages: docs/claims/).

  python tools/build_claims_viewer.py            # write docs/claims/data/* and docs/claims/vendor/MANIFEST.json
  python tools/build_claims_viewer.py --check    # exit 1 when they differ from the YAML and the vendored files (CI)

The editor is static HTML and JS (docs/claims/index.html, editor.js, preview.js, lint-worker.js). It opens empty; the
data below are loaded with <script src> from the same directory only when they are needed (the samples when the reader
asks for one). claim_lint runs in the browser with Pyodide (docs/claims/vendor/pyodide/), reading its sources from
data/claim_lint.zip; the page CSP allows connections to its own origin only (connect-src 'self').

Files written (docs/claims/data/):
  meta.js          column headings of the registry (templates/registry/README.md 3.1-3.4, checked against the
                   *.schema.json properties), review questions that look at each column (templates/review/),
                   questions, event and token-kind names, slide titles (docs/slide_ids.csv), the list of samples
  trace.js         tier x status counts of the trace table (templates/trace/requirements.yaml, #22)
  schemas.js       the registry JSON Schemas (templates/registry/*.schema.json, catalog_answers since #104) for the in-browser schema check, and
                   templates/review/review.schema.json (review.yaml, #50)
  review.js        the review mode (#50): the 168 questions of templates/review/perspectives.md with stage, roles (the
                   index 7.), 見る欄 / No なら / つながり / 根拠 and their refs; the stages and roles; the headings that
                   見る欄 points at; contrasts, decision tree, escalation criteria, rubric; the form of report_template.md
  skeleton.js      the files of python tools/new_design.py (an empty design), for 「空の雛形から始める」
  sample-<x>.js    the files of each worked example (YAML, claim_request_*.md, design.md), for 「サンプルを開く」
  claim_lint.zip   tools/claim_lint and the files it reads (catalogue, registry, slide IDs), unpacked into Pyodide's
                   file system (stored, not deflated: the bytes do not depend on the zlib version)
and docs/claims/vendor/MANIFEST.json: version, license, source and sha256 of every vendored file, with the
vulnerability check of tools/claims_editor_vendor/advisories.json.
Also (#53, cache busting): data/build.js (the build id and the content hashes of the files loaded after the start),
the ?v=<hash> of every <script> and <link> of index.html, and the build id line of editor.js, preview.js, review.js,
lint-worker.js and app.css. --check reports a missing or stale hash, a stale build id, and a load that skips asset().
"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import zipfile
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, 'tools')
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import yaml  # noqa: E402
from claim_lint import render  # noqa: E402
import review_check  # noqa: E402
import review_triage  # noqa: E402

OUT_DIR = os.path.join(ROOT, 'docs', 'claims', 'data')
VENDOR_DIR = os.path.join(ROOT, 'docs', 'claims', 'vendor')
DATASETS = [  # (id, design dir, label, claim_lint profile of the design)
    ('scenario-a', 'templates/examples/scenario-a', 'シナリオ A（マルチテナント SaaS、Lite）', 'lite'),
    ('scenario-b', 'templates/examples/scenario-b', 'シナリオ B（社内の業務システムと AI エージェント、Full）', 'full'),
]
DESIGN_FILES = ('claims.yaml', 'token_types.yaml', 'hops.yaml', 'catalog_answers.yaml')
# the files claim_lint reads besides the design (found with an audit hook on open() while linting and rendering
# scenarios A and B; whole directories are taken so that a new catalogue file needs no change here)
LINT_FILES = [('tools/claim_lint', r'.+\.(py|yaml)$'), ('tools', r'^(catalog_check|check_slide_refs)\.py$'),
              ('templates/registry', r'.+\.(json|yaml)$'), ('templates/catalog', r'.+\.(yaml|md)$'),
              ('deck', r'^slide_ids\.json$')]
SKELETON_DIR = 'my-design'  # the directory name the skeleton is made for ($schema comments: ../templates/registry/...)
README = 'templates/registry/README.md'
# README section -> (key in meta.columns, schema file, JSON pointer of the object whose properties are the columns)
COLUMN_SECTIONS = [
    ('### 3.1 ', 'claims', 'templates/registry/claims.schema.json', ('$defs', 'claim')),
    ('### 3.2 ', 'token_types', 'templates/registry/token_types.schema.json', ('$defs', 'token_type')),
    ('### 3.3 ', 'issuance_profile', 'templates/registry/token_types.schema.json', ('$defs', 'issuance_profile')),
    ('### 3.4 ', 'hops', 'templates/registry/hops.schema.json', ('$defs', 'hop')),
]
# The claim detail screen (#67) shows a claim as an entity page of a data catalogue: six fields on top, the other
# columns in tabs. Which column of claims.schema.json ($defs.claim) is in which tab is this table; a column it does not
# name goes to the last tab (そのほか), a name that is not a column of the schema stops the build.
CLAIM_TABS = [
    ('overview', '概要', ['id', 'name', 'namespace', 'description', 'not_meaning', 'absent_semantics', 'usage', 'answers',
                         'does_not_answer', 'registered_ref', 'catalog_refs', 'catalog_refs_reason', 'flat_alias', 'paired_id']),
    ('value', '値と型', ['type', 'shape', 'allowed_values', 'value_vocabulary', 'composite_format', 'value_normalization',
                        'max_bytes', 'max_items', 'typical_items', 'overflow_strategy', 'path', 'mandatory', 'sd', 'display', 'embedded_token']),
    ('issue', '発行とデータ源', ['issuers', 'upstream_issuer', 'authoritative_writer', 'modifiers', 'provenance', 'issue_events',
                              'carried_in', 'source_system', 'verification_method', 'last_verified', 'source_max_length']),
    ('lifetime', '有効期間と更新', ['volatility', 'recompute_trigger', 'propagation_delay', 'on_revoke', 'status', 'sunset_on']),
    ('protect', '保護', ['confidential_from', 'confidentiality_measure', 'integrity_until', 'pii_category', 'data_category',
                        'identifier_properties', 'recipients_external', 'cross_border', 'log_policy']),
    ('consume', '使う側', ['consumers', 'consumer_access_path', 'consumers_migration', 'on_missing', 'restrictive', 'absent_effect', 'enforced_at']),
    ('history', '経緯', ['decision', 'rejection_kind', 'alt', 'rationale', 'assumption', 'revisit_trigger', 'refs',
                        'prior_art_search', 'owner', 'change_controller', 'evidence', 'asvs_ids', 'spec_version', 'note']),
    ('other', 'そのほか', []),
]
# the six fields on top of the claim detail screen: (label on screen, the columns it is made of)
CLAIM_HEAD = [('名前', ['id', 'name', 'namespace']), ('意味', ['description']), ('型', ['type', 'shape']), ('発行元', ['issuers']),
              ('入るトークン', ['carried_in']), ('状態', ['decision', 'status'])]
ROW_RE = re.compile(r'^\|\s*`([a-z_]+)`\s*\|')
REGISTRY_REF_RE = re.compile(r'`registry:(claims|token_types|hops)#([a-z_]+)`')
REPO_BLOB = 'https://github.com/Takenori-Kusaka/jwt-claims-guide/blob/main/'
CHECK_HINT = 'run: python tools/build_claims_viewer.py'


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read().replace('\r\n', '\n')


def _cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def readme_columns():
    """Column tables of templates/registry/README.md 3.1-3.4: {section: [{key, label, group, meaning, lite}]}."""
    lines = _read(README).split('\n')
    out, cur, group = {}, None, None
    for line in lines:
        if line.startswith('## ') and not line.startswith('## 3.'):
            cur = None
        if line.startswith('### '):
            cur = next((k for p, k, _, _ in COLUMN_SECTIONS if line.startswith(p)), None)
            group = None
            if cur:
                out[cur] = []
            continue
        if cur is None:
            continue
        if line.startswith('#### '):
            group = line[5:].strip()
            continue
        if group and group.startswith('最上位の項目'):
            continue  # top-level keys of claims.yaml, not row columns
        m = ROW_RE.match(line)
        if not m:
            continue
        cells = _cells(line)
        if cells[1].startswith('---') or cells[0] == '列':
            continue
        out[cur].append({'key': m.group(1), 'label': cells[1], 'group': group, 'meaning': cells[2],
                         'lite': cells[-1]})
    return out


def schema_properties(rel, pointer):
    """Properties of the object at pointer, and for each the property names of its nested object (or array items)."""
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        node = json.load(f)
    for p in pointer:
        node = node[p]
    nested = {}
    for name, sub in node['properties'].items():
        sub = sub.get('items', sub)
        nested[name] = list(sub.get('properties', {}))
    return list(node['properties']), nested


def columns():
    """README headings in schema order; every schema property must have a heading (and no heading may be unknown).

    A heading of a field inside a column (authoritative_writer[].stage) is kept as `parts` of that column."""
    heads, problems, out = readme_columns(), [], OrderedDict()
    for _, key, rel, pointer in COLUMN_SECTIONS:
        props, nested = schema_properties(rel, pointer)
        by_key = {c['key']: c for c in heads.get(key, [])}
        for p in props:
            if p not in by_key:
                problems.append(f'{README}: {key}.{p} (a property of {rel}) has no row in the column table')
        cols = [dict(by_key[p], label=screen_label(by_key[p]['label']), lite=ui_terms(by_key[p]['lite']),
                     meaning=screen_text(by_key[p]['meaning'])) for p in props if p in by_key]
        for k, c in by_key.items():
            if k in props:
                continue
            parents = [x for x in cols if k in nested.get(x['key'], [])]
            if not parents:
                problems.append(f'{README}: {key}.{k} is in the column table but not a property of {rel}')
            for parent in parents:  # a field in several columns (stage, consumer) has its heading in each (#53)
                parent.setdefault('parts', []).append(dict(c, label=screen_label(c['label']), meaning=screen_text(c['meaning'])))
        # a field inside a column with the name of a column (note) takes the heading of that column (#53)
        for x in cols:
            for k in nested.get(x['key'], []):
                if k in props and k in by_key and not any(p['key'] == k for p in x.get('parts', [])):
                    x.setdefault('parts', []).append(dict(by_key[k], label=screen_label(by_key[k]['label']),
                                                          meaning=screen_text(by_key[k]['meaning'])))
        out[key] = cols
    return out, problems


def claim_tabs(props=None, tabs=None):
    """meta.claim_tabs: [{id, label, columns}] in the order of CLAIM_TABS; every property of $defs.claim is in exactly one
    tab (the ones CLAIM_TABS does not name are added to the last tab, in schema order)."""
    if props is None:
        props, _ = schema_properties(*[(rel, pointer) for _, key, rel, pointer in COLUMN_SECTIONS if key == 'claims'][0])
    tabs = CLAIM_TABS if tabs is None else tabs
    problems, seen = [], {}
    for tid, _, cols in tabs:
        for c in cols:
            if c not in props:
                problems.append(f'CLAIM_TABS: {tid}.{c} is not a property of $defs.claim of claims.schema.json')
            if c in seen:
                problems.append(f'CLAIM_TABS: {c} is in two tabs ({seen[c]} and {tid})')
            seen[c] = tid
    for _, cols in CLAIM_HEAD:
        for c in cols:
            if c not in props:
                problems.append(f'CLAIM_HEAD: {c} is not a property of $defs.claim of claims.schema.json')
    if len({t[0] for t in tabs}) != len(tabs):
        problems.append('CLAIM_TABS: a tab id is written twice')
    if problems:
        raise SystemExit('build_claims_viewer: ' + '\n  '.join(['the tabs of the claim detail screen do not match the schema:'] + problems))
    out = [{'id': tid, 'label': label, 'columns': list(cols)} for tid, label, cols in tabs]
    out[-1]['columns'] += [p for p in props if p not in seen]
    return out


def review_links():
    """{'claims.usage': [{id, text, file, url}], ...}: review questions whose 見る欄 names a registry column."""
    out = {}
    for path in review_check.review_files(ROOT):
        rel = review_check.rel_of(ROOT, path)
        with open(path, encoding='utf-8') as f:
            text = f.read().replace('\r\n', '\n')
        for q in review_check.parse_questions(text):
            field = q['fields'].get('見る欄', '')
            url = REPO_BLOB + rel + (f"#{q['anchor']}" if q['anchor'] else f"?plain=1#L{q['line']}")
            for coll, col in REGISTRY_REF_RE.findall(field):
                lst = out.setdefault(f'{coll}.{col}', [])
                if not any(x['id'] == q['id'] for x in lst):
                    lst.append({'id': q['id'], 'text': q['text'], 'file': rel, 'url': url})
    return dict(sorted(out.items()))


# the words of the screens (#67): the column headings of templates/registry/README.md are shown with these words; the
# README and the templates keep theirs (templates/glossary.md has the table)
UI_TERMS = [('値の出どころ', '値の由来（誰が確かめた値か）'), ('出どころ', 'データ源'), ('台帳の行', 'クレーム'), ('台帳', 'クレーム一覧'), ('ホップ', '経路'),
            ('観点', '確認事項'), ('縮小 Lite', 'Lite'), ('載るトークン', '入るトークン'),
            ('適合のプロファイル', '準拠するプロファイル'), ('（正は L62）', '（正しい判定は規則 L62）')]


# column headings that the screens say in words (#109: 「grant」 was the only English heading of the issuance profile;
# docs/claims/preview.js LABEL_WORDS says the same in the generated table)
SCREEN_LABELS = {'grant': 'トークンを得る方式（grant）'}


def screen_label(text):
    text = ui_terms(text)
    return SCREEN_LABELS.get(text, text)


def ui_terms(text):
    for a, b in UI_TERMS:
        text = text.replace(a, b)
    return text


# the development history (issue and PR numbers, the pilot's finding IDs) is kept in the README, not shown on the
# screens (#53: a reader of the screen cannot use 「#63。パイロット #9 の O5」). Rule IDs stay; the screen gives them a
# tooltip from review.rules.
DEV_REFS = [(re.compile(r'パイロット（#\d+）で Major の指摘'), '試しのレビューで重大（Major）な指摘'),
            (re.compile(r'（(?:#\d+|PR #\d+|パイロット)[^（）]*）'), ''),              # （#63。パイロット #9 の O5）
            (re.compile(r'（([^（）]*?)(?:。|、)?#\d+(?:[^（）]*?PR #\d+[^（）]*)?）'), r'（\1）'),  # （…。#58）
            (re.compile(r'は #\d+ で足した。'), 'も書ける。'),
            (re.compile(r'（#\d+ の PR #\d+ で分けた）'), ''),
            (re.compile(r'#\d+ の ?'), ''),                                          # 「#4 の Lite の判定」
            (re.compile(r'（）'), '')]


def screen_text(text):
    """Column meanings as the screens show them: the words of the screens, without development numbers."""
    keep = ('人事の台帳', '社員台帳')  # ledgers of the organisation, not the claim registry
    text = text or ''
    for i, k in enumerate(keep):
        text = text.replace(k, f'\uE000{i}\uE000')
    text = ui_terms(text)
    for i, k in enumerate(keep):
        text = text.replace(f'\uE000{i}\uE000', k)
    for pat, rep_ in DEV_REFS:
        text = pat.sub(rep_, text)
    # a term outside the basics of JWT and OAuth said in words (#109; docs/claims/preview.js ui() does the same)
    text = re.sub(r'(^|[^（A-Za-z])PDP(?![）A-Za-z])', r'\1認可の判断をする部品（PDP）', text)
    return text


# a first sentence that does not say what the messages of the rule are about
RULE_SUMMARY_FIX = {
    # the reread of #109: most R8 findings are 「…のすべてに載る（重複の候補）」, which the size alone did not explain
    'R8': 'トークン種別ごとの最悪のサイズと、経路の上限。同じクレームが複数の種別に載ると、そのぶん大きくなる（重複の候補）。',
    'L72': '組織の名前空間で採用した共有クレームに、追加前の 25 問の回答（claim_request_*.md）が無い。',
    'REF': 'ファイルの間の参照（問いの ID・クレームの ID・トークン目録の ID・経路の ID）が実在する。',
    'L10': '前の版と比べて、受け手を壊す変更（採用のクレームの削除・改名・型の変更など）が無いか。',
    'L27': 'required_claims を宣言した JWT の種別に、必須のクレーム（exp・aud・iss。aud の無い IdP の AT では、宛先の確認に使う client_id などのクレーム）が無い。',
}


JP_CHAR = re.compile('[぀-ヺー-ヿ㐀-鿿]')  # kana and kanji (not 「・」)
JP_AFTER_WORD = re.compile('([A-Za-z0-9_])(?=[぀-ヺー-ヿ㐀-鿿])')


def untick(text):
    """A text without the Markdown code marks, with a space between a code word and Japanese (「`visible_to` に」, not
    「visible_toに」: the fourth reading of #53)."""
    def one(m):
        before, after = m.string[m.start() - 1:m.start()], m.string[m.end():m.end() + 1]
        return (' ' if JP_CHAR.match(before) else '') + m.group(1) + (' ' if JP_CHAR.match(after) else '')
    return re.sub(r'`([^`]+)`', one, text)


def rule_summaries():
    """review.rules: {rule ID: its first sentence in tools/claim_lint/RULES.md}, the tooltip of a rule ID on the screens
    (#53). The first row of an ID is its definition; links, file names and development numbers are left out."""
    out = OrderedDict()
    for line in _read('tools/claim_lint/RULES.md').split('\n'):
        m = re.match(r'^\|\s*([A-Z][A-Z_]*\d*[a-z]?)\s*\|(.*?)\|', line)
        if not m or m.group(1) == 'ID' or m.group(1) in out:
            continue
        t = re.sub(r'<!--.*?-->', '', m.group(2))
        t = re.sub(r'（req:[^（）]*）|req:\S+', '', t)
        t = untick(t.replace('**', '')).strip()
        # the parenthesised details are left out (never cut inside a parenthesis), then the whole first sentence
        while True:
            u = re.sub(r'（[^（）]*）|\([^()]*\)', '', t)
            if u == t:
                break
            t = u
        # a code word that stood before a parenthesis left out keeps its space before the Japanese that follows
        t = JP_AFTER_WORD.sub(r'\1 ', t)
        first = re.split(r'(?<=。)', t, maxsplit=1)[0].strip()
        out[m.group(1)] = screen_text(RULE_SUMMARY_FIX.get(m.group(1), first))
    # the checks of the editor itself (docs/claims/editor.js), not of claim_lint
    # the rules that are planned but not written yet (templates/trace/planned_items.yaml lint:L<n>) and the new proposals of
    # the triage (templates/review/triage.yaml proposed_rules N<n>): the review questions name them (「規則 L24（未実装）・N5」)
    # and the fourth reading of #53 found their tooltips empty
    with open(os.path.join(ROOT, 'templates', 'trace', 'planned_items.yaml'), encoding='utf-8') as f:
        planned = yaml.safe_load(f)['items']
    for it in planned:
        m = re.match(r'^lint:([A-Z]+\d+[a-z]?)$', it['ref'])
        if m and m.group(1) not in out:
            t = re.sub(r'（仮称 [^（）]*）$', '', untick(it['title'])).strip()
            out[m.group(1)] = screen_text('（まだ無い規則の案）' + t + ('' if t.endswith('。') else '。'))
    with open(os.path.join(ROOT, 'templates', 'review', 'triage.yaml'), encoding='utf-8') as f:
        proposed = yaml.safe_load(f).get('proposed_rules') or {}
    for k, v in proposed.items():
        t = re.sub(r'（[^（）]*(?:パイロット|#\d+)[^（）]*）', '', untick(v['rule'])).strip()
        out[k] = screen_text('（まだ無い規則の案。レビューの問いの振り分けから出たもの）' + t + ('' if t.endswith('。') else '。'))
    out.update({'YAML': 'YAML として読めるか（字下げ・引用符・コロンの書き方）。',
                'YAML11': 'YAML 1.1 の読み方で値が変わる書き方（yes・no・on・off・先頭が 0 の数など）。設計の規則の検査と同じ読み方で読む。',
                'ANCHOR': 'レビューの記録が指す行の名前が一意で、行の中身から照合用の値を計算できるか。'})
    return out


REF_TICK = re.compile(r'`((?:review|template|registry|catalog|lint|test):[A-Za-z0-9_][A-Za-z0-9_./-]*(?:#[A-Za-z0-9_][A-Za-z0-9_.-]*)?)`')
HEAD_RE = re.compile(r'^(#{1,6})\s+(.*)$')
NUM_RE = re.compile(r'^(\d+(?:\.\d+)*\.?|[A-Z]\.)\s+')  # 1. / 3.2 / A.


def _md_heads(rel):
    """{anchor: {level, number, title}} of the <a id> anchors of a Markdown file (the heading right after each)."""
    lines = _read(rel).split('\n')
    out = {}
    for k, line in enumerate(lines):
        m = re.match(r'^<a id="([^"]+)"></a>\s*$', line.strip())
        if not m:
            continue
        nxt = next((x for x in lines[k + 1:k + 4] if HEAD_RE.match(x)), None)
        if not nxt:
            out[m.group(1)] = {'level': 0, 'number': '', 'title': ''}
            continue
        hm = HEAD_RE.match(nxt)
        title = re.sub(r'〔[^〕]*〕', '', hm.group(2)).strip()
        num = NUM_RE.match(title)
        out[m.group(1)] = {'level': len(hm.group(1)), 'number': num.group(1) if num else '',
                           'title': title[num.end():].strip() if num else title}
    return out


def _ref(r):
    kind, rest = r.split(':', 1)
    path, _, anchor = rest.partition('#')
    return {'ref': r, 'kind': kind, 'path': path, 'anchor': anchor}


def review_bundle():
    """data/review.js: the 168 questions of templates/review/perspectives.md (stage, roles of the index 7., the four
    fields, the refs of 見る欄 and つながり), the stages and roles, the headings that 見る欄 points at, the other review
    materials (contrasts, decision tree, escalation criteria, rubric) and the form of report_template.md (#50)."""
    persp_rel = 'templates/review/perspectives.md'
    text = _read(persp_rel)
    questions = review_check.parse_questions(text)
    roles, stages = review_check.roles_and_stages(text, questions)
    role_of = {}
    for r in roles:
        for q in r['questions']:
            role_of.setdefault(q, []).append(r['id'])
    version = re.match(r'<!-- template_version: ([0-9.]+) -->', text).group(1)
    heads = {}

    def head_of(r):
        if r['kind'] != 'template' or r['ref'] in heads:
            return
        rel = 'templates/' + r['path'] + '.md'
        if os.path.isfile(os.path.join(ROOT, rel)):
            h = _md_heads(rel).get(r['anchor']) if r['anchor'] else {'level': 1, 'number': '', 'title': ''}
            heads[r['ref']] = dict(h or {'level': 0, 'number': '', 'title': ''}, file=rel)
    # #56: the class of every question (templates/review/triage.yaml) and, for the questions a reviewer answers
    # (class C), the priority, the unit of reading, the conditions and the wording of the short list
    tri = review_triage.load(ROOT)
    tri_of = review_triage.by_id(tri)

    def triage_of(qid):
        t = tri_of[qid]
        out = {'triage': t['class'], 'triage_note': review_triage.class_line(tri, t)[len('- 区分：'):]}
        if t['class'] == 'C':
            out.update(priority=t['priority'], unit=t['unit'], show_when=t['show_when'], show_on_lint=t.get('show_on_lint') or [], ask=t['ask'])
            if t.get('hint'):   # optional (added after the independent check of PR #71): where to look, what else to check
                out['hint'] = t['hint']
        return out
    qs = []
    for q in questions:
        see = [_ref(m) for m in REF_TICK.findall(q['fields'].get('見る欄', ''))]
        links = [_ref(m) for m in REF_TICK.findall(q['fields'].get('つながり', ''))]
        for r in see:
            head_of(r)
        # who: the line 誰が確かめるか of every question (#5; slide 148's roles of the stage heads), next to the
        # viewpoints of the index 7. (roles), which name only some of the questions
        qs.append(dict({'id': q['id'], 'stage': q['stage'], 'text': q['text'], 'roles': role_of.get(q['id'], []),
                        'who': review_check.who_of(q),
                        'see': q['fields'].get('見る欄', ''), 'no': q['fields'].get('No なら', ''),
                        'links': q['fields'].get('つながり', ''), 'evidence': q['fields'].get('根拠', ''),
                        'see_refs': see, 'link_refs': links,
                        'url': REPO_BLOB + persp_rel + (f"#{q['anchor']}" if q['anchor'] else f"?plain=1#L{q['line']}")},
                       # how the question is shown by default (#53, #56): its class of triage.yaml
                       **triage_of(q['id'])))
    contrasts = []
    for path in review_check.review_files(ROOT):
        rel = review_check.rel_of(ROOT, path)
        if '/contrasts/' in rel:
            title = next(x for x in _read(rel).split('\n') if x.startswith('# '))[2:].replace('対比表：', '').strip()
            contrasts.append({'file': rel, 'name': os.path.basename(rel)[:-3], 'title': title,
                              'sections': [{'id': a, 'title': h['title']} for a, h in _md_heads(rel).items()]})
    dt_rel = 'templates/review/decision_tree.md'
    esc = _read('templates/review/escalation.md')
    esc_titles = {m.group(1): m.group(2).strip() for m in re.finditer(r'^## ([a-z0-9-]+)：(.+)$', esc, re.M)}
    criteria = [{'id': m.group(1), 'title': esc_titles.get(m.group(1), ''), 'when': m.group(2).strip(), 'why': m.group(3).strip()}
                for m in re.finditer(r'^\| `([a-z0-9-]+)` \|([^|]*)\|([^|]*)\|\s*$', esc, re.M)]
    rub = _read('templates/review/rationale_rubric.md')
    rubric = [{'id': m.group(1), 'name': m.group(2).strip(), 'question': m.group(3).strip()}
              for m in re.finditer(r'^\| (RR\d) ([^|]+)\|([^|]+)\|', rub, re.M)]
    form = review_check.report_form(ROOT)
    return {'format': 'claims-review-data/1', 'generator': 'python tools/build_claims_viewer.py',
            'source': persp_rel, 'template_version': version, 'repo_blob': REPO_BLOB,
            'stages': stages, 'roles': roles, 'questions': qs,
            # the filter the checklist starts with when the URL names none: {'triage': [values]} (empty: every question).
            # Showing a shorter list first is a change of the data (triage.yaml and this), not of the screen. `short` is
            # the short list of #56: the class C questions of the default priorities whose conditions hold for the open
            # design (review.js designTraits(), the same reading as tools/review_triage.py traits()), plus the open prompts
            'checklist': {'default': {'triage': ['short']},
                          'triage_labels': {'short': 'この設計の短い一覧（優先 1 の問いと、開いた問い 3 つ）',
                                            'short+': '短い一覧と、時間があれば（優先 2 の問いと、残りの開いた問い）',
                                            'A': 'A 機械（lint が確かめる。レビュアーは答えない）', 'B': 'B 書き手の自己点検（レビュアーは答えない）',
                                            'C': 'C 人の判断（条件に当たらないもの・優先 3 を含む全部）', 'D': 'D 専門家（基準に当たる行を回す）'},
                          # priorities: shown by default (priority 1). optional_priorities ("if time remains") and
                          # max_prompts (open prompts shown by default; ranked: a condition other than always that
                          # holds, then prefer_when, then the order here) were added after the re-check of PR #71
                          'short': {'priorities': tri['budget']['default_priorities'], 'optional_priorities': tri['budget']['optional_priorities'],
                                    'max_prompts': tri['budget']['default_prompts'], 'budget': tri['budget'],
                                    'source': 'templates/review/triage.yaml', 'doc': 'templates/review/short_list.md'},
                          'conditions': [{'id': k, 'label': v['label'], 'read': screen_text(v['read'])} for k, v in tri['conditions'].items()],
                          'units': tri['units'], 'priorities': {str(k): screen_text(v) for k, v in tri['priorities'].items()},
                          'open_prompts': [dict({'id': p['id'], 'ask': p['ask'], 'show_when': p['show_when'], 'prefer_when': p.get('prefer_when') or []},
                                                **({'hint': p['hint']} if p.get('hint') else {}))
                                           for p in tri['open_prompts']]},
            'template_heads': dict(sorted(heads.items())),
            # what each rule checks, the tooltip of a rule ID (#53). Here, not in meta.js: rule IDs are shown only after a
            # design is opened, and the first screen stays light (#49)
            'rules': rule_summaries(),
            # the review questions of each column (the detail screens list them; #53: here, not in meta.js, to keep the
            # first screen light)
            'column_questions': review_links(),
            'contrasts': contrasts,
            'decision_tree': {'file': dt_rel, 'sections': [{'id': a, 'title': h['title'], 'number': h['number']}
                                                            for a, h in _md_heads(dt_rel).items()]},
            'escalation': {'file': 'templates/review/escalation.md', 'criteria': criteria},
            'rubric': {'file': 'templates/review/rationale_rubric.md', 'items': rubric},
            'report': {'file': 'templates/review/report_template.md',
                       'sections': [{'heading': s['heading'], 'header': s['header'], 'items': s['items']} for s in form['sections']],
                       'origins': form['origins'], 'kinds': form['kinds'], 'severities': form['severities'],
                       'verdicts': form['verdicts'], 'states': form['states']},
            'versions': {review_check.rel_of(ROOT, p): re.match(r'<!-- template_version: ([0-9.]+) -->', _read(review_check.rel_of(ROOT, p))).group(1)
                         for p in review_check.review_files(ROOT)}}


def names():
    def load(rel):
        return yaml.safe_load(_read(rel))
    ev = {}
    for rel in ('templates/catalog/issue_events.yaml', 'templates/catalog/use_events.yaml'):
        for e in load(rel)['events']:
            ev[e['id']] = e['name']
    q = load('templates/registry/questions.yaml')
    questions = {x['id']: x['text'] for x in q['questions']}
    questions.update({x['id']: x['proposed_text'] + '（保留）' for x in q.get('pending') or []})
    kinds = {k['id']: k['name'] for k in load('templates/catalog/token_kinds.yaml')['kinds']}
    with open(os.path.join(ROOT, 'docs', 'slide_ids.csv'), encoding='utf-8', newline='') as f:
        slides = {r['id']: {'n': int(r['n']), 'title': r['title']} for r in csv.DictReader(f)}
    return {'events': ev, 'questions': questions, 'token_kinds': kinds, 'slides': slides}


# the titles of the GitHub issues that own requirements of the trace table (gh issue view, 2026-12-16): the trace
# screen names an owner by its title, not only by its number (#53). A new owner without a title stops the build.
OWNER_TITLES = {
    '#2': '発行・利用イベントのカタログを全体に広げる', '#3': 'クレーム一覧（台帳）v1 の列',
    '#4': '設計書テンプレートの MVP', '#5': 'レビュー教材の MVP', '#6': '設計の規則の検査：意味の規則',
    '#8': '実行での照合の確認', '#13': '共通規約と完了の定義', '#16': 'シナリオ A で一通り通す',
    '#17': '設計の規則の検査：網羅の規則', '#18': '設計の規則の検査：目的と仕組みの宣言の整合',
    '#19': '設計書の表をクレーム一覧から作る', '#21': '需要が出たら着手する拡張', '#22': 'スライドと成果物の対応表',
}


def part_names():
    """{p04: 'Part 4 設計原則'} from the L.section() of the deck files (deck/p00.js .. p12.js)."""
    out = {}
    for n in sorted(os.listdir(os.path.join(ROOT, 'deck'))):
        m = re.match(r'^(p\d\d)\.js$', n)
        if not m:
            continue
        sec = re.search(r"L\.section\('([^']+)'\)", _read('deck/' + n))
        if sec:
            out[m.group(1)] = sec.group(1)
    return out


def trace_counts():
    data = yaml.safe_load(_read('templates/trace/requirements.yaml'))
    reqs = data['requirements']
    statuses = ['実装済み', '未着手', '後回し', '扱わない']
    tiers = ['core', 'full']
    by = Counter((r['tier'], r['status']) for r in reqs)
    parts = OrderedDict()
    for r in reqs:
        part = r['slide'].split(':', 1)[1][:3]  # slide:p04-... -> p04
        parts.setdefault(part, Counter())[(r['tier'], r['status'])] += 1
    owner = Counter((r['owner_issue'], r['status']) for r in reqs)
    missing = sorted({r['owner_issue'] for r in reqs} - set(OWNER_TITLES))
    if missing:
        raise SystemExit('build_claims_viewer: OWNER_TITLES has no title for ' + ', '.join(missing))
    pn = part_names()
    return {'source': 'templates/trace/requirements.yaml', 'total': len(reqs), 'tiers': tiers, 'statuses': statuses,
            'tier_status': {t: {s: by[(t, s)] for s in statuses} for t in tiers},
            'parts': [{'part': p, 'name': pn.get(p, ''), 'tier_status': {t: {s: c[(t, s)] for s in statuses} for t in tiers}}
                      for p, c in sorted(parts.items())],
            'owners': [{'owner': o, 'title': OWNER_TITLES[o], 'status': {s: owner[(o, s)] for s in statuses}}
                       for o in sorted({r['owner_issue'] for r in reqs}, key=lambda x: int(x.lstrip('#')))]}


def sample_files(design_rel):
    """{file name: text} of a worked example: the registry YAML, claim_request_*.md and design.md (claim_lint reads
    them all: claim_request_*.md for L4, design.md for the slide references of --also-scan)."""
    d = os.path.join(ROOT, design_rel)
    names = [n for n in DESIGN_FILES if os.path.isfile(os.path.join(d, n))]
    names += sorted(n for n in os.listdir(d) if re.match(r'^claim_request_[a-z0-9_]+\.md$', n))
    if os.path.isfile(os.path.join(d, render.DOC_NAME)):
        names.append(render.DOC_NAME)
    return OrderedDict((n, _read(design_rel + '/' + n)) for n in names)


def skeleton_files():
    """The files of python tools/new_design.py, made for a directory next to templates/ (SKELETON_DIR)."""
    import new_design
    return OrderedDict(new_design.build(os.path.join(ROOT, SKELETON_DIR)))


def schemas():
    out = OrderedDict()
    for name in ('claims', 'token_types', 'hops', 'catalog_answers'):
        with open(os.path.join(ROOT, 'templates', 'registry', name + '.schema.json'), encoding='utf-8') as f:
            out[name] = json.load(f)
    with open(os.path.join(ROOT, 'templates', 'review', 'review.schema.json'), encoding='utf-8') as f:
        out['review'] = json.load(f)  # review.yaml (#50, claims-review/2 of #67), checked when it is read in
    with open(os.path.join(ROOT, 'templates', 'review', 'review.v1.schema.json'), encoding='utf-8') as f:
        out['review_v1'] = json.load(f)  # a claims-review/1 file is checked with its own schema, then migrated
    return out


def lint_zip_entries():
    out = []
    for d, pat in LINT_FILES:
        for n in sorted(os.listdir(os.path.join(ROOT, d))):
            if re.match(pat, n) and os.path.isfile(os.path.join(ROOT, d, n)):
                out.append(d + '/' + n)
    return sorted(out)


def lint_zip():
    """tools/claim_lint and the files it reads, as a stored zip with fixed dates and modes (the same bytes on every
    platform: text is LF, no compression)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_STORED) as z:
        for rel in lint_zip_entries():
            with open(os.path.join(ROOT, rel), 'rb') as f:
                data = f.read().replace(b'\r\n', b'\n')
            zi = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            zi.create_system = 3
            zi.external_attr = 0o100644 << 16
            zi.compress_type = zipfile.ZIP_STORED
            z.writestr(zi, data)
    return buf.getvalue()


def _sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def _wheel_license(path):
    with zipfile.ZipFile(path) as z:
        meta = next(n for n in z.namelist() if n.endswith('.dist-info/METADATA'))
        lines = z.read(meta).decode('utf-8').splitlines()
    for prefix in ('License-Expression: ', 'License: '):
        for line in lines:
            if line.startswith(prefix):
                return line[len(prefix):].strip()
    return None


def vendor_files():
    out = []
    for dirpath, _, files in os.walk(VENDOR_DIR):
        for n in files:
            rel = os.path.relpath(os.path.join(dirpath, n), VENDOR_DIR).replace(os.sep, '/')
            if rel != 'MANIFEST.json':
                out.append(rel)
    return sorted(out)


def manifest():
    """docs/claims/vendor/MANIFEST.json: every vendored file with its sha256 (of the bytes as committed; .gitattributes
    keeps docs/claims/vendor/ byte for byte), the packages inside each file with version, license and source, and the
    vulnerability check (tools/claims_editor_vendor/advisories.json, written by hand when a version changes)."""
    def load(rel):
        with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
            return json.load(f)
    lock = load('tools/claims_editor_vendor/package-lock.json')
    adv = load('tools/claims_editor_vendor/advisories.json')
    pyo_pkg = load('docs/claims/vendor/pyodide/package.json')
    pyo_lock = load('docs/claims/vendor/pyodide/pyodide-lock.json')
    files = OrderedDict()
    for rel in vendor_files():
        with open(os.path.join(VENDOR_DIR, rel), 'rb') as f:
            data = f.read()
        files[rel] = {'bytes': len(data), 'sha256': _sha_bytes(data)}
    npm = [{'name': k[len('node_modules/'):], 'version': p['version'], 'license': p.get('license'),
            'resolved': p.get('resolved'), 'integrity': p.get('integrity')}
           for k, p in sorted(lock['packages'].items()) if k and not p.get('dev')]
    by_file = {p['file_name']: (name, p) for name, p in pyo_lock['packages'].items()}
    wheels, problems = [], []
    for rel in files:
        if not rel.endswith('.whl'):
            continue
        fn = rel.split('/')[-1]
        if fn not in by_file:
            problems.append(f'docs/claims/vendor/{rel}: not in pyodide-lock.json')
            continue
        name, p = by_file[fn]
        if p['sha256'] != files[rel]['sha256']:
            problems.append(f'docs/claims/vendor/{rel}: sha256 differs from pyodide-lock.json ({p["sha256"]})')
        wheels.append({'name': name, 'version': p['version'], 'file': rel, 'sha256_in_lock': p['sha256'],
                       'license': _wheel_license(os.path.join(VENDOR_DIR, rel)), 'depends': p['depends']})
    if problems:
        raise SystemExit('build_claims_viewer: ' + '\n  '.join(['vendored Pyodide packages:'] + problems))
    return {
        'format': 'claims-editor-vendor/1',
        'generator': 'python tools/build_claims_viewer.py',
        'note': 'sha256 of the committed bytes. The files are served from this site only (no CDN).',
        'components': [
            {'name': 'editor-libs.js', 'files': ['editor-libs.js', 'editor-libs.LICENSES.txt'],
             'built_by': 'tools/claims_editor_vendor/build.mjs (esbuild, from package-lock.json)', 'packages': npm},
            {'name': 'pyodide', 'version': pyo_pkg['version'], 'license': pyo_pkg['license'],
             'python': pyo_lock['info']['python'], 'source': adv['pyodide']['source'],
             'source_sha256': adv['pyodide']['source_sha256'],
             'license_file': {'file': 'pyodide/LICENSE', 'source': adv['pyodide']['license_file'],
                              'note': 'not in the core archive; the LICENSE of the pyodide repository at the tag 314.0.8'},
             'files': [r for r in files if r.startswith('pyodide/') and not r.endswith('.whl')],
             'packages': wheels, 'packages_source': adv['pyodide']['packages_source']},
        ],
        'files': files,
        'vulnerability_check': adv['check'],
    }


def js(name, obj):
    body = json.dumps(obj, ensure_ascii=False, separators=(',', ':'), sort_keys=False)
    return ('// Generated by tools/build_claims_viewer.py (#36, #49). Do not edit: change the YAML and run the script.\n'
            f"(window.CLAIMS_BUILD = window.CLAIMS_BUILD || {{}})[{json.dumps('data/' + name + '.js')}] = '{BUILD_PLACEHOLDER}';\n"
            'window.CLAIMS_VIEWER_DATA = window.CLAIMS_VIEWER_DATA || {};\n'
            f'window.CLAIMS_VIEWER_DATA[{json.dumps(name)}] = {body};\n')


# ------------------------------------------------------------ cache busting and the build id (#53)
# GitHub Pages serves every file with Cache-Control: max-age=600 and ignores the query string. Without a version in the
# URLs, a browser kept an old editor.js from its cache and ran it with a new review.js (TypeError, the review mode
# gone). So every URL the editor loads carries ?v=<the first 12 hex digits of the sha256 of the file>: the <script> and
# <link> of index.html are rewritten here, and the files loaded later (samples, the review data, the claim_lint worker,
# Pyodide's loader, claim_lint.zip) take their hash from data/build.js. Every module and data file also carries the
# build id (a hash of all of them), and the page compares them when it starts: files of two builds read together
# (an index.html still in the cache, a file from the server) show a banner that asks for a reload instead of failing.
HASH_LEN = 12
BUILD_PLACEHOLDER = 'dev'
HAND_WRITTEN = ('app.css', 'editor.js', 'preview.js', 'review-format.js', 'review.js', 'lint-worker.js')
# files that are part of the build but never rewritten (vendored, byte for byte)
VENDOR_PARTS = ('vendor/editor-libs.js', 'vendor/pyodide/pyodide.js')
# loaded after the page has started, by editor.js / review.js / the worker through asset(): their hash is in data/build.js
DYNAMIC = ('data/sample-a.js', 'data/sample-b.js', 'data/skeleton.js', 'data/review.js', 'lint-worker.js',
           'data/claim_lint.zip', 'vendor/pyodide/pyodide.js')
MARK_JS = re.compile(r"((?:const BUILD_ID = |\] = )')([0-9a-f]{%d}|%s)(';)" % (HASH_LEN, BUILD_PLACEHOLDER))
MARK_CSS = re.compile(r'(--build-id: ")([0-9a-f]{%d}|%s)(";)' % (HASH_LEN, BUILD_PLACEHOLDER))
STATIC_REF = re.compile(r'(<script src="|<link rel="stylesheet" href=")([^"?#]+)((?:\?[^"#]*)?)(")')
# a file loaded by a module (a <script> it adds, the worker, importScripts, fetch) named as a bare path, not through
# asset() (loadScript() applies asset() itself): it would be loaded without its hash
LOAD_SITE = re.compile(r"""(?:\.src\s*=\s*|importScripts\(|fetch\(|new URL\(|new Worker\()(?:base\s*\+\s*)?(['`])([^'`]+)\1""")


def _bytes(body):
    return body if isinstance(body, bytes) else body.encode('utf-8')


def _marks(rel, text):
    return (MARK_CSS if rel.endswith('.css') else MARK_JS).findall(text)


def _with_id(rel, text, build_id):
    rx = MARK_CSS if rel.endswith('.css') else MARK_JS
    return rx.sub(lambda m: m.group(1) + build_id + m.group(3), text)


def short_hash(body):
    return _sha_bytes(_bytes(body))[:HASH_LEN]


def stamp(files, parts):
    """files: {path under docs/claims/: str | bytes} of index.html, the hand-written modules, the generated data and
    vendor/MANIFEST.json (the build ids and ?v= in them may be anything); parts: {path: bytes} of the vendored files that
    are loaded but not rewritten. -> the same files with the build id and the hashes filled in, and data/build.js.

    The build id is the hash of every file with its own build id and ?v= blanked, so it does not depend on them."""
    def blank(rel, body):
        if isinstance(body, bytes):
            return body
        if rel == 'index.html':
            return STATIC_REF.sub(lambda m: m.group(1) + m.group(2) + m.group(4), body)
        return _with_id(rel, body, BUILD_PLACEHOLDER)
    every = dict(parts)
    every.update({rel: blank(rel, body) for rel, body in files.items()})
    h = hashlib.sha256()
    for rel in sorted(every):
        h.update(rel.encode('utf-8') + b'\0' + _sha_bytes(_bytes(every[rel])).encode('ascii') + b'\n')
    build_id = h.hexdigest()[:HASH_LEN]
    out = OrderedDict()
    for rel, body in files.items():
        if rel != 'index.html' and not isinstance(body, bytes) and (rel in HAND_WRITTEN or rel.startswith('data/')):
            if len(_marks(rel, body)) != 1:
                want = '--build-id: "dev";' if rel.endswith('.css') else "const BUILD_ID = 'dev';"
                raise SystemExit(f'build_claims_viewer: docs/claims/{rel} must hold exactly one build id ({want})')
            body = _with_id(rel, body, build_id)
        out[rel] = body
    hashes = {rel: short_hash(body) for rel, body in list(out.items()) + list(parts.items())}
    info = {'id': build_id, 'files': {rel: hashes[rel] for rel in DYNAMIC}}
    out['data/build.js'] = ('// Generated by tools/build_claims_viewer.py (#53). Do not edit. The build id and the content hashes of the\n'
                            '// files that the editor loads after it has started (asset() adds ?v=<hash> to their URLs).\n'
                            f"(window.CLAIMS_BUILD = window.CLAIMS_BUILD || {{}})[\"data/build.js\"] = '{build_id}';\n"
                            f'window.CLAIMS_BUILD_INFO = {json.dumps(info, separators=(",", ":"), sort_keys=True)};\n')
    hashes['data/build.js'] = short_hash(out['data/build.js'])
    missing = []

    def ref(m):
        rel = m.group(2)
        if rel not in hashes:
            missing.append(rel)
            return m.group(0)
        return m.group(1) + rel + '?v=' + hashes[rel] + m.group(4)
    if 'index.html' in files:
        out['index.html'] = STATIC_REF.sub(ref, files['index.html'])
    if missing:
        raise SystemExit('build_claims_viewer: docs/claims/index.html loads files the build does not know: ' + ', '.join(missing))
    out.move_to_end('data/build.js', last=False)
    return out


def _read_viewer(rel, root=None):
    with open(os.path.join(root or VIEWER_DIR, *rel.split('/')), 'rb') as f:
        raw = f.read()
    if rel.endswith('.zip') or (rel.startswith('vendor/') and not rel.endswith('.json')):
        return raw
    return raw.decode('utf-8').replace('\r\n', '\n')


def stamp_dir(viewer_dir):
    """Re-stamp a copy of docs/claims/ as it is on disk (the data are not rebuilt from the YAML): for the test that serves
    two builds one after the other (tools/tests/test_claims_editor_ux.py). -> the build id."""
    files = OrderedDict()
    files['index.html'] = _read_viewer('index.html', viewer_dir)
    for rel in HAND_WRITTEN:
        files[rel] = _read_viewer(rel, viewer_dir)
    for n in sorted(os.listdir(os.path.join(viewer_dir, 'data'))):
        if n != 'build.js':
            files['data/' + n] = _read_viewer('data/' + n, viewer_dir)
    files['vendor/MANIFEST.json'] = _read_viewer('vendor/MANIFEST.json', viewer_dir)
    out = stamp(files, {rel: _read_viewer(rel, viewer_dir) for rel in VENDOR_PARTS})
    for rel, body in out.items():
        with open(os.path.join(viewer_dir, *rel.split('/')), 'wb') as f:
            f.write(_bytes(body))
    return MARK_JS.search(out['data/build.js']).group(2)


def load_problems(rel, text):
    """A file of the build loaded by a module without asset(): it would be fetched without its content hash."""
    out = []
    for m in LOAD_SITE.finditer(text):
        path = m.group(2).split('?')[0]
        if path in DYNAMIC or path.startswith('data/') or path.endswith('.js'):
            line = text.count(chr(10), 0, m.start()) + 1
            out.append(f'docs/claims/{rel}:{line}: {m.group(2)} is loaded without its content hash (use asset({m.group(1)}{m.group(2)}{m.group(1)}))')
    return out


def stamp_problems(rel, cur, body):
    """Why a stamped file (index.html, a module, data/build.js) differs: a ?v= missing or stale, a build id stale."""
    out = []
    if rel == 'index.html':
        have = {m.group(2): m.group(3) for m in STATIC_REF.finditer(cur)}
        for m in STATIC_REF.finditer(body):
            path, want = m.group(2), m.group(3)
            if path not in have:
                out.append(f'docs/claims/index.html: {path} is not loaded any more')
            elif not have[path].startswith('?v='):
                out.append(f'docs/claims/index.html: {path} has no content hash (?v=); want {path}{want}')
            elif have[path] != want:
                out.append(f'docs/claims/index.html: {path}{have[path]} is stale (the file is now {path}{want})')
        if not out and STATIC_REF.sub('', cur) != STATIC_REF.sub('', body):
            out.append('docs/claims/index.html: differs from what the build writes')
        return out
    marks = _marks(rel, cur)
    if len(marks) != 1:
        return [f'docs/claims/{rel}: has {len(marks)} build id lines (want 1)']
    want_id = _marks(rel, body)[0][1]
    if marks[0][1] != want_id:
        out.append(f'docs/claims/{rel}: the build id {marks[0][1]} is stale (now {want_id})')
    if _with_id(rel, cur, want_id) != body:
        out.append(f'docs/claims/{rel}: differs from what the build writes' + (' (the content hash of a file loaded later is stale)' if rel == 'data/build.js' else ''))
    return out


def expected():
    """{path under docs/claims/: str (text, LF) or bytes}."""
    cols, problems = columns()
    if problems:
        raise SystemExit('build_claims_viewer: ' + '\n  '.join(['README column table does not match the schema:'] + problems))
    meta = {'format': 'claims-viewer-meta/1', 'generator': 'python tools/build_claims_viewer.py',
            'columns': cols, 'names': names(),
            'datasets': [{'id': i, 'design': rel, 'label': label, 'profile': prof} for i, rel, label, prof in DATASETS],
            'skeleton_dir': SKELETON_DIR,
            'claim_tabs': claim_tabs(), 'claim_head': [{'label': label, 'columns': cols} for label, cols in CLAIM_HEAD],
            'lint_zip': {'file': 'data/claim_lint.zip', 'entries': lint_zip_entries()},
            'review_source': 'templates/review/*.md（見る欄の registry:<ファイル>#<列>）'}
    out = OrderedDict()
    out['data/meta.js'] = js('meta', meta)
    out['data/trace.js'] = js('trace', trace_counts())
    out['data/schemas.js'] = js('schemas', schemas())
    out['data/review.js'] = js('review', review_bundle())
    out['data/skeleton.js'] = js('skeleton', {'dir': SKELETON_DIR, 'generator': 'python tools/new_design.py',
                                              'files': skeleton_files()})
    for i, rel, label, prof in DATASETS:
        sample = {'id': i, 'design': rel, 'label': label, 'profile': prof, 'files': sample_files(rel)}
        if os.path.isfile(os.path.join(ROOT, rel, 'review.yaml')):
            sample['review'] = _read(rel + '/review.yaml')  # the recorded review of the example (#50)
        out[f'data/sample-{i[len("scenario-"):]}.js'] = js('sample-' + i[len('scenario-'):], sample)
    out['data/claim_lint.zip'] = lint_zip()
    out['vendor/MANIFEST.json'] = json.dumps(manifest(), ensure_ascii=False, indent=1) + '\n'
    # the page and its modules: only their build id and the ?v= of their URLs are written here (#53)
    out['index.html'] = _read_viewer('index.html')
    for rel in HAND_WRITTEN:
        out[rel] = _read_viewer(rel)
    return stamp(out, {rel: _read_viewer(rel) for rel in VENDOR_PARTS})


VIEWER_DIR = os.path.dirname(OUT_DIR)
STAMPED = ('index.html', 'data/build.js') + HAND_WRITTEN


def check(want):
    problems = []
    have = sorted('data/' + n for n in os.listdir(OUT_DIR)) if os.path.isdir(OUT_DIR) else []
    for n in have:
        if n not in want:
            problems.append(f'docs/claims/{n}: not generated any more (remove it)')
    for n, body in want.items():
        p = os.path.join(VIEWER_DIR, *n.split('/'))
        if not os.path.isfile(p):
            problems.append(f'docs/claims/{n}: missing')
            continue
        with open(p, 'rb') as f:
            raw = f.read()
        if isinstance(body, bytes):
            if raw != body:
                problems.append(f'docs/claims/{n}: differs from what the sources generate '
                                f'(sha256 {_sha_bytes(raw)[:16]}… / generated {_sha_bytes(body)[:16]}…)')
            continue
        cur = raw.decode('utf-8').replace('\r\n', '\n')
        if n in STAMPED and cur != body:
            problems.extend(stamp_problems(n, cur, body))
            continue
        if cur != body:
            # the data are one long JSON line: show where they first differ, not a megabyte-long diff
            k = next((j for j in range(min(len(cur), len(body))) if cur[j] != body[j]), min(len(cur), len(body)))
            problems.append(f'docs/claims/{n}: differs from the YAML at character {k}: '
                            f'committed {cur[max(0, k - 60):k + 60]!r} / generated {body[max(0, k - 60):k + 60]!r}')
    for rel in ('editor.js', 'preview.js', 'review-format.js', 'review.js', 'lint-worker.js'):
        p = os.path.join(VIEWER_DIR, rel)
        if os.path.isfile(p):
            with open(p, encoding='utf-8') as f:
                problems.extend(load_problems(rel, f.read()))
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--check', action='store_true', help='exit 1 when docs/claims/data/ or vendor/MANIFEST.json differ from what the sources generate')
    a = ap.parse_args(argv)
    want = expected()
    out = sys.stdout
    if a.check:
        problems = check(want)
        for p in problems:
            print(p, file=out)
        print('build_claims_viewer --check: ' + ('FAIL (' + CHECK_HINT + ')' if problems else 'OK'), file=out)
        return 1 if problems else 0
    os.makedirs(OUT_DIR, exist_ok=True)
    for n in os.listdir(OUT_DIR):
        if 'data/' + n not in want:
            os.remove(os.path.join(OUT_DIR, n))
            print('removed docs/claims/data/' + n)
    for n, body in want.items():
        p = os.path.join(VIEWER_DIR, *n.split('/'))
        if isinstance(body, bytes):
            with open(p, 'wb') as f:
                f.write(body)
        else:
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(body)
            body = body.encode('utf-8')
        print(f'wrote docs/claims/{n} ({len(body)} bytes)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
