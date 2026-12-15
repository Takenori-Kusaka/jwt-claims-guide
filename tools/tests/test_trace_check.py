# -*- coding: utf-8 -*-
"""Tests for tools/trace_check.py.  Run: python -m pytest tools/tests"""
import copy, json, os, sys

import pytest
import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import trace_check as tc  # noqa: E402

SLIDES = [
    {'n': 1, 'id': 'p00-title', 'part': 'p00', 'title': 't'},
    {'n': 2, 'id': 'p01-validate', 'part': 'p01', 'title': 'v'},
    {'n': 3, 'id': 'p01-background', 'part': 'p01', 'title': 'b'},
]
WEB = [
    {'n': 1, 'id': 'p00-title', 'title': 't', 'text': 'title', 'notes': ''},
    {'n': 2, 'id': 'p01-validate', 'title': 'v', 'text': '下流ほど絞る', 'notes': 'ノート'},
    {'n': 3, 'id': 'p01-background', 'title': 'b', 'text': '背景', 'notes': ''},
]
ITEMS = {'items': [
    {'ref': 'template:00_core#hop-table', 'issue': '#4', 'origin': 'issue', 'title': 'hop table'},
    {'ref': 'lint:L16', 'issue': '#6', 'origin': 'issue', 'title': 'narrow downstream'},
    {'ref': 'review:contrasts/signed-vs-enforced', 'issue': '#5', 'origin': 'issue', 'title': 'no anchor'},
    {'ref': 'registry:claims#volatility', 'issue': '#3', 'origin': 'issue', 'title': 'volatility'},
    {'ref': 'render:payload-schema', 'issue': '#19', 'origin': 'issue', 'title': 'schema'},
    {'ref': 'review:contrasts/four-lifetimes', 'issue': '#5', 'origin': 'proposed', 'title': 'contrast'},
    {'ref': 'deferred:idp-entra', 'issue': '#21', 'origin': 'issue', 'title': 'entra'},
    {'ref': 'none:out-of-scope', 'issue': '#22', 'origin': 'issue', 'title': 'none'},
]}
ASSUMPTION = '組織の運営で決まり、設計書の欄にしなくても抜けない'
BREAKS = 'レビュー後の欠陥の記録に、この判断の抜けが原因の事例が出たとき'
REQS = {
    'classification': [
        {'slide': 'slide:p00-title', 'kind': 'structural'},
        {'slide': 'slide:p01-validate', 'kind': 'design-decision'},
        {'slide': 'slide:p01-background', 'kind': 'knowledge'},
    ],
    'requirements': [
        {'id': 'p01-validate.R1', 'slide': 'slide:p01-validate', 'text': '下流ほど絞る', 'owner_issue': '#4',
         'planned_items': ['template:00_core#hop-table', 'lint:L16'], 'status': '未着手', 'tier': 'core'},
        {'id': 'p01-validate.R2', 'slide': 'slide:p01-validate', 'text': 'Entra の上限', 'owner_issue': '#21',
         'planned_items': ['deferred:idp-entra'], 'status': '後回し', 'tier': 'full'},
        {'id': 'p01-validate.R3', 'slide': 'slide:p01-validate', 'text': '組織の判断', 'owner_issue': '#22',
         'planned_items': ['none:out-of-scope'], 'status': '扱わない', 'tier': 'full',
         'assumption': ASSUMPTION, 'breaks_when': BREAKS},
    ],
    'teaching': [{'slide': 'slide:p01-background', 'use': ['review:contrasts/four-lifetimes'], 'note': 'x'}],
}
DONE_FILES = {
    'templates/00_core.md': '## ホップごとの表 <a id="hop-table"></a>\n<!-- req:p01-validate.R1 -->\n## 次 <a id="lifecycle"></a>\n',
    'tools/claim_lint/RULES.md': '| ID | 内容 |\n|---|---|\n| L16 | 下流ほど絞る（req:p01-validate.R1） |\n| L17 | x |\n',
}


def finish(reqs):
    reqs = copy.deepcopy(reqs)
    sha = {s['id']: tc.slide_sha(s) for s in WEB}
    for c in reqs['classification']:
        c.setdefault('sha', sha.get(c['slide'][6:], '000000000000'))
        c.setdefault('reviewed_on', '2026-11-22')
    reqs['summary'] = dict(tc.summary_of([c['kind'] for c in reqs['classification']], reqs['requirements']))
    return reqs


def build(root, slides=None, web=None, items=None, reqs=None, fix=True, write_new_items=True, files=None, raw=None):
    items = copy.deepcopy(ITEMS if items is None else items)
    reqs = copy.deepcopy(REQS if reqs is None else reqs)
    if fix:
        reqs = finish(reqs)
    for d in ('deck', 'docs', os.path.join('templates', 'trace')):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    with open(os.path.join(root, 'deck', 'slide_ids.json'), 'w', encoding='utf-8') as f:
        json.dump(SLIDES if slides is None else slides, f)
    with open(os.path.join(root, 'docs', 'slides.json'), 'w', encoding='utf-8') as f:
        json.dump(WEB if web is None else web, f, ensure_ascii=False)
    with open(os.path.join(root, tc.ITEMS_FILE), 'w', encoding='utf-8') as f:
        yaml.safe_dump(items, f, allow_unicode=True, sort_keys=False)
    with open(os.path.join(root, tc.REQ_FILE), 'w', encoding='utf-8') as f:
        f.write(raw if raw is not None else yaml.safe_dump(reqs, allow_unicode=True, sort_keys=False))
    flagged = [c['slide'] for c in reqs.get('classification', []) if isinstance(c, dict) and c.get('review_required')]
    with open(os.path.join(root, tc.REVIEW_REQUIRED_FILE), 'w', encoding='utf-8') as f:
        yaml.safe_dump({'slides': [{'slide': s, 'reason': 'test'} for s in flagged]}, f, allow_unicode=True)
    for rel, text in (files or {}).items():
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        with open(os.path.join(root, rel), 'w', encoding='utf-8') as f:
            f.write(text)
    if write_new_items:
        tc.main(['--root', str(root), '--write-new-items'])
    return str(root)


def run(root, capsys, *extra):
    capsys.readouterr()
    code = tc.main(['--root', root, *extra])
    return code, capsys.readouterr().out


def with_req(change, index=0):
    reqs = copy.deepcopy(REQS)
    change(reqs['requirements'][index])
    return reqs


# ------------------------------------------------------------------ pass
def test_fixture_passes(tmp_path, capsys):
    code, out = run(build(tmp_path), capsys)
    assert code == 0, out
    assert 'by status: 未着手 1, 実装済み 0, 後回し 1, 扱わない 1' in out
    assert 'tier core: 未着手 1, 実装済み 0, 後回し 0, 扱わない 0 (total 1)' in out
    assert 'by owner issue: #4 1, #21 1, #22 1' in out
    assert '扱わない: 1 / 3 (33.3%)' in out


def test_repository_trace_passes(capsys):
    code, out = run(tc.DEFAULT_ROOT, capsys)
    assert code == 0, out


# ------------------------------------------------------------------ (a) slide set and content
def test_new_slide_without_trace_fails(tmp_path, capsys):
    slides = SLIDES + [{'n': 4, 'id': 'p02-new', 'part': 'p02', 'title': 'n'}]
    web = WEB + [{'n': 4, 'id': 'p02-new', 'title': 'n', 'text': 'x', 'notes': ''}]
    code, out = run(build(tmp_path, slides=slides, web=web), capsys)
    assert code == 1 and 'slide:p02-new (slide 4) is not classified' in out


def test_removed_slide_fails(tmp_path, capsys):
    code, out = run(build(tmp_path, slides=SLIDES[:2], web=WEB[:2]), capsys)
    assert code == 1 and 'unknown slide:p01-background' in out


def test_changed_slide_content_fails_until_rehashed(tmp_path, capsys):
    root = build(tmp_path)
    web = copy.deepcopy(WEB)
    web[1]['notes'] = 'ノートを書き換えた'
    with open(os.path.join(root, 'docs', 'slides.json'), 'w', encoding='utf-8') as f:
        json.dump(web, f, ensure_ascii=False)
    code, out = run(root, capsys)
    assert code == 1 and 'slide:p01-validate: slide content changed since it was reviewed on 2026-11-22' in out
    assert tc.main(['--root', root, '--update-hash', 'p01-validate', '--reviewed-on', '2026-12-01']) == 0
    code, out = run(root, capsys)
    assert code == 0, out
    assert '"2026-12-01"' in open(os.path.join(root, tc.REQ_FILE), encoding='utf-8').read()


def test_update_hash_needs_date(tmp_path):
    with pytest.raises(SystemExit):
        tc.main(['--root', build(tmp_path), '--update-hash', 'p01-validate'])


def test_missing_sha_fails(tmp_path, capsys):
    reqs = finish(REQS)
    reqs['classification'][1].pop('sha')
    code, out = run(build(tmp_path, reqs=reqs, fix=False), capsys)
    assert code == 1 and 'sha must be 12 lowercase hex digits' in out


def test_duplicate_classification_fails(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['classification'].append({'slide': 'slide:p00-title', 'kind': 'knowledge'})
    code, out = run(build(tmp_path, reqs=reqs), capsys)
    assert code == 1 and 'classified more than once' in out


def test_bad_kind_fails(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['classification'][0]['kind'] = 'divider'
    code, out = run(build(tmp_path, reqs=reqs), capsys)
    assert code == 1 and 'kind must be one of' in out


# ------------------------------------------------------------------ duplicate YAML keys
@pytest.mark.parametrize('inject', [
    lambda t: t.replace("  text: 下流ほど絞る\n", "  text: 下流ほど絞る\n  text: 別の文\n", 1),
    lambda t: t + 'summary: {}\n',
])
def test_duplicate_yaml_key_fails(tmp_path, capsys, inject):
    raw = inject(yaml.safe_dump(finish(REQS), allow_unicode=True, sort_keys=False))
    code, out = run(build(tmp_path, raw=raw, write_new_items=False), capsys)
    assert code == 1 and 'duplicate key' in out


# ------------------------------------------------------------------ (b) every design slide decomposed, teaching
def test_design_slide_without_requirement_fails(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['requirements'] = []
    reqs['teaching'] = [{'slide': 'slide:p01-background', 'use': ['lint:L16']}]
    items = {'items': [i for i in ITEMS['items'] if i['origin'] == 'issue']}
    code, out = run(build(tmp_path, reqs=reqs, items=items), capsys)
    assert code == 1 and 'design-decision slide:p01-validate has no requirement' in out


def test_requirement_on_knowledge_slide_fails(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    r = copy.deepcopy(reqs['requirements'][0])
    r.update(id='p01-background.R1', slide='slide:p01-background')
    reqs['requirements'].append(r)
    code, out = run(build(tmp_path, reqs=reqs), capsys)
    assert code == 1 and 'classified knowledge, not design-decision' in out


def test_knowledge_slide_without_teaching_fails(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['teaching'] = [{'slide': 'slide:p01-validate', 'use': ['review:contrasts/four-lifetimes']}]
    code, out = run(build(tmp_path, reqs=reqs), capsys)
    assert code == 1 and 'knowledge slide:p01-background has no teaching row' in out


def test_duplicate_teaching_row_fails(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['teaching'].append(copy.deepcopy(reqs['teaching'][0]))
    code, out = run(build(tmp_path, reqs=reqs), capsys)
    assert code == 1 and 'has more than one teaching row' in out


def test_teaching_on_structural_slide_fails(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['teaching'].append({'slide': 'slide:p00-title', 'use': ['lint:L16']})
    code, out = run(build(tmp_path, reqs=reqs), capsys)
    assert code == 1 and 'teaching rows are for knowledge or design-decision slides' in out


# ------------------------------------------------------------------ (c) fields
@pytest.mark.parametrize('change, message', [
    (lambda r: r.pop('owner_issue'), 'owner_issue must look like'),
    (lambda r: r.update(planned_items=[]), 'needs at least one planned item'),
    (lambda r: r.update(planned_items=['template:00_core#hop table']), 'malformed planned item'),
    (lambda r: r.update(planned_items=['lint:L99']), 'lint:L99 is not in'),
    (lambda r: r.update(planned_items=['widget:x']), "unknown kind 'widget'"),
    (lambda r: r.update(status='done'), 'status must be one of'),
    (lambda r: r.pop('tier'), 'tier must be one of'),
    (lambda r: r.update(tier='mvp'), 'tier must be one of'),
    (lambda r: r.update(text=''), 'text is empty'),
    (lambda r: r.update(id='p01-validate-R1'), 'id must be <slide-id>.R<n>'),
    (lambda r: r.update(slide='slide:p00-title'), 'slide must be slide:p01-validate'),
    (lambda r: r.update(owner_issue='#8'), 'owner_issue #8 is not the issue of any planned item'),
    (lambda r: r.update(break_condition='x'), "unknown field 'break_condition'"),
    (lambda r: r.update(assumption=ASSUMPTION), 'assumption is only for status 扱わない'),
    (lambda r: r.update(status='後回し'), '後回し needs owner_issue in'),
])
def test_bad_requirement_fails(tmp_path, capsys, change, message):
    code, out = run(build(tmp_path, reqs=with_req(change)), capsys)
    assert code == 1 and message in out, out


@pytest.mark.parametrize('change, message', [
    (lambda r: r.pop('breaks_when'), '扱わない needs breaks_when'),
    (lambda r: r.update(breaks_when='短い'), 'breaks_when is shorter than 20 characters'),
    (lambda r: r.update(assumption='組織の判断', text='組織の判断'), 'shorter than'),
    (lambda r: r.update(text=ASSUMPTION), 'assumption repeats the text'),
    (lambda r: r.update(breaks_when=ASSUMPTION), 'assumption and breaks_when are identical'),
    (lambda r: r.update(planned_items=['none:out-of-scope', 'lint:L16']), 'needs planned_items exactly [none:out-of-scope]'),
    (lambda r: r.update(owner_issue='#6', planned_items=['lint:L16']), '扱わない needs owner_issue #22'),
    (lambda r: r.update(tier='core'), 'status 扱わない needs tier full'),
])
def test_bad_out_of_scope_fails(tmp_path, capsys, change, message):
    code, out = run(build(tmp_path, reqs=with_req(change, 2)), capsys)
    assert code == 1 and message in out, out


def test_none_item_only_for_out_of_scope(tmp_path, capsys):
    def change(r):
        r.update(status='未着手'); r.pop('assumption'); r.pop('breaks_when')
    code, out = run(build(tmp_path, reqs=with_req(change, 2)), capsys)
    assert code == 1 and 'none:out-of-scope is only for status 扱わない' in out


def test_deferred_owner_must_be_deferred_status(tmp_path, capsys):
    code, out = run(build(tmp_path, reqs=with_req(lambda r: r.update(status='未着手'), 1)), capsys)
    assert code == 1 and 'is a deferred issue' in out


def test_deferred_must_be_full_tier(tmp_path, capsys):
    code, out = run(build(tmp_path, reqs=with_req(lambda r: r.update(tier='core'), 1)), capsys)
    assert code == 1 and 'status 後回し needs tier full' in out


# ------------------------------------------------------------------ (d) 実装済み resolves, with reverse references
def done(r):
    r.update(status='実装済み')


def test_implemented_without_artifact_fails(tmp_path, capsys):
    code, out = run(build(tmp_path, reqs=with_req(done)), capsys)
    assert code == 1
    assert '00_core.md does not exist' in out and 'RULES.md does not exist' in out


def test_implemented_with_artifacts_and_markers_passes(tmp_path, capsys):
    code, out = run(build(tmp_path, reqs=with_req(done), files=DONE_FILES), capsys)
    assert code == 0, out
    assert 'tier core: 未着手 0, 実装済み 1' in out


def test_implemented_without_reverse_reference_fails(tmp_path, capsys):
    files = dict(DONE_FILES)
    files['templates/00_core.md'] = '<a id="hop-table"></a>\n本文\n<a id="lifecycle"></a>\n<!-- req:p01-validate.R1 -->\n'
    files['tools/claim_lint/RULES.md'] = '| L16 | x |\n| L17 | req:p01-validate.R1 |\n| L18 | req:p01-validate.R10 |\n'
    code, out = run(build(tmp_path, reqs=with_req(done), files=files), capsys)
    assert code == 1
    assert 'template:00_core#hop-table does not contain the reverse reference req:p01-validate.R1' in out
    assert 'lint:L16 does not contain the reverse reference' in out


def test_implemented_wrong_anchor_fails(tmp_path, capsys):
    files = dict(DONE_FILES, **{'templates/00_core.md': '<a id="lifecycle"></a> req:p01-validate.R1\n'})
    code, out = run(build(tmp_path, reqs=with_req(done), files=files), capsys)
    assert code == 1 and 'has no anchor <a id="hop-table"></a>' in out


def test_implemented_review_item_needs_anchor(tmp_path, capsys):
    def change(r):
        r.update(status='実装済み', owner_issue='#5', planned_items=['review:contrasts/signed-vs-enforced'])
    files = {'templates/review/contrasts/signed-vs-enforced.md': 'req:p01-validate.R1\n'}
    code, out = run(build(tmp_path, reqs=with_req(change), files=files), capsys)
    assert code == 1 and 'names no #anchor' in out


def test_implemented_registry_marker_in_property(tmp_path, capsys):
    def change(r):
        r.update(status='実装済み', owner_issue='#3', planned_items=['registry:claims#volatility'])
    schema = {'$defs': {'claim': {'properties': {
        'volatility': {'type': 'integer', '$comment': 'req:p01-validate.R1'}, 'on_revoke': {}}}}}
    files = {'templates/registry/claims.schema.json': json.dumps(schema)}
    code, out = run(build(tmp_path, reqs=with_req(change), files=files), capsys)
    assert code == 0, out
    schema['$defs']['claim']['properties']['volatility'].pop('$comment')
    schema['$defs']['claim']['properties']['on_revoke']['$comment'] = 'req:p01-validate.R1'
    files = {'templates/registry/claims.schema.json': json.dumps(schema)}
    code, out = run(build(tmp_path, reqs=with_req(change), files=files), capsys)
    assert code == 1 and 'does not contain the reverse reference' in out


def test_implemented_unbuilt_kind_fails(tmp_path, capsys):
    items = copy.deepcopy(ITEMS)
    items['items'].append({'ref': 'guide:split-slide', 'issue': '#10', 'origin': 'proposed', 'title': 'guide'})

    def change(r):
        r.update(status='実装済み', owner_issue='#10', planned_items=['guide:split-slide'])
    code, out = run(build(tmp_path, items=items, reqs=with_req(change)), capsys)
    assert code == 1 and 'kind guide has no artifact to resolve yet' in out


# calib:errors#<slug> -> research/template-design/calibration/errors.md, checked against the answer key (#12)
CALIB_KEY_TEXT = 'errors:\n- {id: A01, issue_example: 1}\n- {id: A03, issue_example: 8}\n- {id: C01}\n'
CALIB_OK = ('<a id="nested-act-authz"></a>\n## nested-act-authz（#12 の例 1）\n- 正解の ID：`A01`\n<!-- req:p01-validate.R1 -->\n'
            '<a id="exchange-widens"></a>\n## exchange-widens（#12 の例 8）\n- 正解の ID：`A03`\n')


# the calib:errors# items in the order of the #12 body: the k-th is example k (planned_items.yaml)
CALIB_ORDER = ['nested-act-authz', 'req-wl-rewrite', 'external-at-inside', 'txn-as-at', 'act-without-peer-auth',
               'tctx-unchecked', 'tenant-unchecked', 'exchange-widens', 'freshness-unmitigated', 'rt-unprotected']


def _calib(ref, order=CALIB_ORDER):
    items = copy.deepcopy(ITEMS)
    for slug in order:
        items['items'].append({'ref': 'calib:errors#' + slug, 'issue': '#12', 'origin': 'issue', 'title': 'calibration'})
    if ref not in [i['ref'] for i in items['items']]:
        items['items'].append({'ref': ref, 'issue': '#12', 'origin': 'issue', 'title': 'calibration'})

    def change(r):
        r.update(status='実装済み', owner_issue='#12', planned_items=[ref])
    return items, with_req(change)


def _calib_files(index, key=CALIB_KEY_TEXT):
    files = {'research/template-design/calibration/errors.md': index}
    if key is not None:
        files['research/template-design/calibration/seeded_errors.yaml'] = key
    return files


def test_implemented_calib_resolves_to_the_index_and_the_answer_key(tmp_path, capsys):
    items, reqs = _calib('calib:errors#nested-act-authz')
    code, out = run(build(tmp_path, items=items, reqs=reqs, files=_calib_files(CALIB_OK)), capsys)
    assert code == 0, out


def test_implemented_calib_name_must_match_the_example_number(tmp_path, capsys):
    # PR #101 check: a part named exchange-widens (example 8) that said 「#12 の例 1」 and `A01` passed
    swapped = '<a id="exchange-widens"></a>\n## exchange-widens（#12 の例 1）\n- 正解の ID：`A01`\n<!-- req:p01-validate.R1 -->\n'
    items, reqs = _calib('calib:errors#exchange-widens')
    code, out = run(build(tmp_path, items=items, reqs=reqs, files=_calib_files(swapped)), capsys)
    assert code == 1 and 'is example 8 of #12' in out, out
    # the order of planned_items.yaml gives the number: with nested-act-authz planned second, its part (例 1) fails
    items, reqs = _calib('calib:errors#nested-act-authz', order=['req-wl-rewrite', 'nested-act-authz'])
    code, out = run(build(tmp_path, items=items, reqs=reqs, files=_calib_files(CALIB_OK)), capsys)
    assert code == 1 and 'is example 2 of #12' in out, out
    # every 「#12 の例 N」 of the part counts, not only the first
    two = CALIB_OK.replace('- 正解の ID：`A01`', '- 正解の ID：`A01`（#12 の例 8 とは別）')
    items, reqs = _calib('calib:errors#nested-act-authz')
    code, out = run(build(tmp_path, items=items, reqs=reqs, files=_calib_files(two)), capsys)
    assert code == 1 and '「#12 の例 1・8」' in out, out


@pytest.mark.parametrize('ref, index, key, message', [
    ('calib:errors#nested-act-authz', None, CALIB_KEY_TEXT, 'errors.md does not exist'),
    ('calib:errors', CALIB_OK, CALIB_KEY_TEXT, 'names no #anchor'),
    ('calib:errors#tenant-unchecked', CALIB_OK, CALIB_KEY_TEXT, 'has no anchor <a id="tenant-unchecked"></a>'),
    ('calib:errors#exchange-widens', CALIB_OK, CALIB_KEY_TEXT, 'does not contain the reverse reference req:p01-validate.R1'),
    ('calib:errors#nested-act-authz', CALIB_OK, None, 'seeded_errors.yaml does not exist'),
    ('calib:errors#nested-act-authz', CALIB_OK.replace('`A01`', '`A09`'), CALIB_KEY_TEXT, 'error A09 is not in'),
    ('calib:errors#nested-act-authz', CALIB_OK.replace('`A01`', '`A03`'), CALIB_KEY_TEXT, 'error A03 is issue_example 8, not 1'),
    ('calib:errors#nested-act-authz', CALIB_OK.replace('`A01`', 'A01'), CALIB_KEY_TEXT, 'no error ID'),
    ('calib:errors#nested-act-authz', CALIB_OK.replace('（#12 の例 1）', ''), CALIB_KEY_TEXT, 'no 「#12 の例 N」'),
])
def test_implemented_calib_fails(tmp_path, capsys, ref, index, key, message):
    items, reqs = _calib(ref)
    files = _calib_files(index, key) if index is not None else {'research/template-design/calibration/seeded_errors.yaml': key}
    code, out = run(build(tmp_path, items=items, reqs=reqs, files=files), capsys)
    assert code == 1 and message in out, out


def _render_done(r):
    r.update(status='実装済み', owner_issue='#19', planned_items=['render:payload-schema'])


def test_implemented_render_resolves_to_render_md(tmp_path, capsys):
    # render:<table> -> the <a id="<table>"></a> part of tools/claim_lint/RENDER.md (#19)
    code, out = run(build(tmp_path, reqs=with_req(_render_done)), capsys)
    assert code == 1 and 'RENDER.md does not exist' in out
    files = {'tools/claim_lint/RENDER.md': '## 4. Schema <a id="payload-schema"></a>\nreq:p01-validate.R1\n'}
    code, out = run(build(tmp_path, reqs=with_req(_render_done), files=files), capsys)
    assert code == 0, out
    files = {'tools/claim_lint/RENDER.md': '## 4. Schema <a id="payload-schema"></a>\nx\n## 5 <a id="next"></a>\nreq:p01-validate.R1\n'}
    code, out = run(build(tmp_path, reqs=with_req(_render_done), files=files), capsys)
    assert code == 1 and 'render:payload-schema does not contain the reverse reference req:p01-validate.R1' in out


# ------------------------------------------------------------------ (e) tier filter, summary, generated list
def test_require_done_for_core(tmp_path, capsys):
    root = build(tmp_path)
    code, out = run(root, capsys, '--tier', 'core', '--require-done')
    assert code == 1 and 'p01-validate.R1: still 未着手 (tier core)' in out
    code, out = run(root, capsys, '--tier', 'full', '--require-done')
    assert code == 0, out


def test_stale_summary_fails(tmp_path, capsys):
    reqs = finish(REQS)
    reqs['summary']['requirements'] = 99
    code, out = run(build(tmp_path, reqs=reqs, fix=False), capsys)
    assert code == 1 and 'summary block is stale' in out


def test_stale_new_items_fails(tmp_path, capsys):
    code, out = run(build(tmp_path, write_new_items=False), capsys)
    assert code == 1 and 'new_items.md: stale' in out


def test_unused_proposed_item_fails(tmp_path, capsys):
    items = copy.deepcopy(ITEMS)
    items['items'].append({'ref': 'lint:L99', 'issue': '#6', 'origin': 'proposed', 'title': 'x'})
    code, out = run(build(tmp_path, items=items), capsys)
    assert code == 1 and 'proposed item lint:L99 is used by no requirement' in out


def test_dump_round_trip(tmp_path):
    data = finish(REQS)
    text = tc.dump_requirements(data, [s['id'] for s in SLIDES])
    back = tc.yaml_load(text)
    assert back['requirements'] == data['requirements']
    assert back['classification'] == data['classification']
    assert back['teaching'] == data['teaching']
    assert back['summary'] == dict(data['summary'])


def test_yaml_template_version_is_first_line_comment():
    # templates/CONTRIBUTING.md: YAML line 1 is the comment "# template_version: X.Y.Z" (not a key),
    # so a yaml-language-server modeline can still follow among the header comments.
    data = finish(REQS)
    first = tc.dump_requirements(data, [s['id'] for s in SLIDES]).splitlines()[0]
    assert first.startswith('# template_version: ')
    found = 0
    for d, _, names in os.walk(os.path.join(tc.DEFAULT_ROOT, 'templates')):   # every YAML under templates/ (#16, PR #31)
        for name in sorted(names):
            if name.endswith(('.yaml', '.yml')):
                found += 1
                with open(os.path.join(d, name), encoding='utf-8') as f:
                    assert f.readline().startswith('# template_version: '), os.path.join(d, name)
    assert found >= 9   # trace 3, catalog 2, examples 3, casestudy-deviations 1


# ------------------------------------------------------------------ gate 1 (#16): tier_confirmed, review_required
def test_tiers_are_a_proposal_without_block(tmp_path, capsys):
    code, out = run(build(tmp_path), capsys)
    assert code == 0 and 'tiers: proposal (no tier_confirmed block)' in out
    assert 'with a review: item: core 0 / 1, full 0 / 2' in out


def test_tier_confirmed_block(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['tier_confirmed'] = confirmed_block()
    code, out = run(build(tmp_path, reqs=reqs, files={'gate1.md': 'x'}), capsys)
    assert code == 0, out
    assert 'tiers: confirmed on 2026-11-22 by author (record: gate1.md)' in out


def confirmed_block(core=('p01-validate.R1',)):
    return {'confirmed_on': '2026-11-22', 'by': 'author', 'record': 'gate1.md', 'core_count': len(core), 'core_sha': tc.core_sha(core)}


def test_tier_confirmed_needs_snapshot(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['tier_confirmed'] = {'confirmed_on': '2026-11-22', 'by': 'author', 'record': 'gate1.md'}
    code, out = run(build(tmp_path, reqs=reqs, files={'gate1.md': 'x'}), capsys)
    assert code == 1 and 'tier_confirmed needs core_count and core_sha' in out


REASON = '関門 2（#9）で Full の欄に移したため、MVP の範囲から外す'


def downgrade(changed_on='2026-12-01', reason=REASON, frm='core', to='full'):
    return [{'id': 'p01-validate.R1', 'from': frm, 'to': to, 'changed_on': changed_on, 'reason': reason}]


def test_tier_change_after_confirmation_needs_a_record(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['tier_confirmed'] = confirmed_block()
    reqs['requirements'][0]['tier'] = 'full'      # downgrade after confirmation, no record
    code, out = run(build(tmp_path, reqs=reqs, files={'gate1.md': 'x'}), capsys)
    assert code == 1 and 'tiers changed since they were confirmed' in out
    reqs['tier_changes'] = downgrade()
    code, out = run(build(tmp_path, reqs=reqs, files={'gate1.md': 'x'}), capsys)
    assert code == 0, out
    assert 'tier changes since confirmation: 1' in out


@pytest.mark.parametrize('change, message', [
    (dict(reason='短い'), 'reason needs at least'),
    (dict(reason='あ' * 25), 'reason needs at least'),                       # repeated character
    (dict(reason='Full の欄に移したため、MVP の範囲から外すことにした'), 'reason needs at least'),   # no #NN / PR / 関門
    (dict(changed_on='2020-01-01'), 'changed_on must be a date on or after confirmed_on'),
    (dict(frm='full', to='core'), 'is full at this point, not core'),        # direction does not match the data
])
def test_tier_change_rows_are_validated(tmp_path, capsys, change, message):
    reqs = copy.deepcopy(REQS)
    reqs['tier_confirmed'] = confirmed_block()
    reqs['requirements'][0]['tier'] = 'full'
    reqs['tier_changes'] = downgrade(**change)
    code, out = run(build(tmp_path, reqs=reqs, files={'gate1.md': 'x'}), capsys)
    assert code == 1 and message in out, out


def test_tier_changes_survive_the_tools_own_writer(tmp_path, capsys):
    """B1 (PR #31): the tool writes tier_changes; YAML 1.1 must not turn a key into a boolean on the way back."""
    reqs = copy.deepcopy(REQS)
    reqs['tier_confirmed'] = confirmed_block()
    reqs['requirements'][0]['tier'] = 'full'
    reqs['tier_changes'] = downgrade()
    root = build(tmp_path, reqs=reqs, files={'gate1.md': 'x'})
    with open(os.path.join(root, tc.REQ_FILE), 'w', encoding='utf-8') as f:      # written by the tool's own writer
        f.write(tc.dump_requirements(finish(reqs), [x['id'] for x in SLIDES]))
    code, out = run(root, capsys)
    assert code == 0, out
    assert tc.main(['--root', root, '--update-hash', 'p01-validate', '--reviewed-on', '2026-12-02']) == 0
    code, out = run(root, capsys)
    assert code == 0, out
    back = tc.yaml_load(open(os.path.join(root, tc.REQ_FILE), encoding='utf-8').read())
    assert back['tier_changes'] == downgrade()


def _no_boolean_keys(node, where):
    if isinstance(node, dict):
        for k, v in node.items():
            assert not isinstance(k, bool), f'{where}: a key was read as a boolean (YAML 1.1 on/off/yes/no/y/n)'
            _no_boolean_keys(v, where)
    elif isinstance(node, list):
        for v in node:
            _no_boolean_keys(v, where)


def test_templates_yaml_have_no_yaml11_boolean_keys():
    for d, _, names in os.walk(os.path.join(tc.DEFAULT_ROOT, 'templates')):
        for name in names:
            if name.endswith(('.yaml', '.yml')):
                path = os.path.join(d, name)
                _no_boolean_keys(tc.yaml_load(open(path, encoding='utf-8').read()), path)


def test_snapshot_tiers_writes_block(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['tier_confirmed'] = {'confirmed_on': '2026-11-22', 'by': 'author', 'record': 'gate1.md'}
    root = build(tmp_path, reqs=reqs, files={'gate1.md': 'x'})
    with pytest.raises(SystemExit):                                              # date and author are required
        tc.main(['--root', root, '--snapshot-tiers'])
    assert tc.main(['--root', root, '--snapshot-tiers', '--confirmed-on', '2026-11-22', '--by', 'author']) == 0
    code, out = run(root, capsys)
    assert code == 0, out


def test_snapshot_tiers_refuses_without_reconfirm(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['tier_confirmed'] = confirmed_block()
    reqs['requirements'][0]['tier'] = 'full'
    reqs['tier_changes'] = downgrade()
    root = build(tmp_path, reqs=reqs, files={'gate1.md': 'x'})
    args = ['--root', root, '--snapshot-tiers', '--by', 'author']
    assert tc.main(args + ['--confirmed-on', '2026-12-05']) == 1                  # changes exist, no --reconfirm
    assert tc.main(args + ['--confirmed-on', '2026-11-30', '--reconfirm']) == 1   # before the last change
    assert tc.main(args + ['--confirmed-on', '2026-12-05', '--reconfirm']) == 0
    data = tc.yaml_load(open(os.path.join(root, tc.REQ_FILE), encoding='utf-8').read())
    assert 'tier_changes' not in data and data['tier_confirmed']['confirmed_on'] == '2026-12-05'
    assert data['tier_confirmed']['previous'].startswith('2026-11-22 by author: core 1')
    code, out = run(root, capsys)
    assert code == 0, out


def test_review_required_flag_removed_fails(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['classification'][1]['review_required'] = True
    reqs['requirements'] = [reqs['requirements'][0]]
    reqs['requirements'][0]['planned_items'] = ['template:00_core#hop-table', 'review:contrasts/signed-vs-enforced']
    root = build(tmp_path, reqs=reqs)                    # the fixed list now names p01-validate
    reqs['classification'][1].pop('review_required')     # remove only the flag
    data = finish(reqs)
    with open(os.path.join(root, tc.REQ_FILE), 'w', encoding='utf-8') as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)
    code, out = run(root, capsys)
    assert code == 1 and 'is listed in templates' in out.replace('\\', '/') and 'has no review_required: true' in out


def test_review_required_flag_not_in_list_fails(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    root = build(tmp_path, reqs=reqs)                    # empty fixed list
    reqs['classification'][1]['review_required'] = True
    with open(os.path.join(root, tc.REQ_FILE), 'w', encoding='utf-8') as f:
        yaml.safe_dump(finish(reqs), f, allow_unicode=True, sort_keys=False)
    code, out = run(root, capsys)
    assert code == 1 and 'has review_required: true but is not listed' in out


def test_repository_review_required_list_is_the_ten_slides():
    data = tc.yaml_load(open(os.path.join(tc.DEFAULT_ROOT, tc.REVIEW_REQUIRED_FILE), encoding='utf-8').read())
    assert [r['slide'][6:] for r in data['slides']] == [
        'p04-design-checklist', 'p06-flow-checklist', 'p07-data-layer-checklist', 'p09-checklist', 'p10-agent-checklist',
        'p11-pre-add-questions-1', 'p11-pre-add-questions-2', 'p12-antipatterns-1', 'p12-antipatterns-2', 'p12-review-viewpoints']


def test_tier_confirmed_block_errors(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['tier_confirmed'] = {'confirmed_on': '2026-13-40', 'by': 'author', 'record': 'missing.md'}
    code, out = run(build(tmp_path, reqs=reqs), capsys)
    assert code == 1
    assert 'tier_confirmed.confirmed_on must be a date' in out and "tier_confirmed.record 'missing.md' does not exist" in out
    reqs['tier_confirmed'] = {'on': '2026-11-22'}
    code, out = run(build(tmp_path, reqs=reqs), capsys)
    assert code == 1 and 'tier_confirmed must be a mapping with confirmed_on, by, record' in out


def test_tier_confirmed_survives_canonical_dump():
    data = copy.deepcopy(finish(REQS))
    data['tier_confirmed'] = {'confirmed_on': '2026-11-22', 'by': 'author', 'record': 'gate1.md'}
    text = tc.dump_requirements(data, [s['id'] for s in SLIDES])
    assert tc.yaml_load(text)['tier_confirmed'] == data['tier_confirmed']


def test_review_required_slide_needs_a_review_item(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['classification'][1]['review_required'] = True
    code, out = run(build(tmp_path, reqs=reqs), capsys)
    assert code == 1
    assert 'p01-validate.R1: the slide is review_required, but no planned item is review:' in out


def test_review_required_slide_passes_with_review_item(tmp_path, capsys):
    reqs = copy.deepcopy(REQS)
    reqs['classification'][1]['review_required'] = True
    reqs['requirements'] = [reqs['requirements'][0]]
    reqs['requirements'][0]['planned_items'] = ['template:00_core#hop-table', 'review:contrasts/signed-vs-enforced']
    code, out = run(build(tmp_path, reqs=reqs), capsys)
    assert code == 0, out
    assert 'with a review: item: core 1 / 1, full 0 / 0' in out
    assert 'review_required: true' in tc.dump_requirements(finish(reqs), [s['id'] for s in SLIDES])


@pytest.mark.parametrize('ref, ok', [
    ('registry:claims#volatility', True), ('registry:claims', False), ('registry:widgets#x', False),
    ('lint:L1a', True), ('lint:R3b', True), ('lint:L5#x', False), ('lint:NEW-foo', False),
    ('template:modules/M_token_validation#jwks-cache', True), ('template:../x', False),
    ('test:negative_tests#alg-none', True), ('test:other#x', False), ('catalog:token_kinds', True),
    ('deferred:idp-entra', True), ('deferred:Idp', False), ('none:out-of-scope', True), ('none:other', False),
])
def test_parse_ref(ref, ok):
    if ok:
        tc.parse_ref(ref)
    else:
        with pytest.raises(ValueError):
            tc.parse_ref(ref)
