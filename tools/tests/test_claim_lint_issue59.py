# -*- coding: utf-8 -*-
"""Tests of #59: the false-positive candidates of the pilot (#9) and the reasons of the warnings kept on purpose.

- L15 (candidate 2, fixed): an opaque refresh token bound by mTLS / DPoP is not asked for a cnf row. Pass and fail cases
  use the AGENT_RT row of pilot C (tools/tests/fixtures/claim_lint/pilot-c-agent-rt.yaml). The frozen record C keeps
  the rule as recorded (frozen_designs.yaml rules_as_recorded)
- candidates 4-6 (intended): the way RULES.md 「#59 で決めた書き方」 says to write them passes, the misreading still fails,
  on a copy of pilot B
- accepted_warnings (catalog_answers.yaml): the reason is attached, nothing is dropped, and a stale entry, an entry for
  an error or an info, a duplicate or an entry without a reason is a warning (ACCEPT)
The decisions are an LLM's, not a person's (#20). research/template-design/rules-59.md has the table."""
import copy
import datetime
import os
import shutil
import sys

import pytest
import yaml

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from claim_lint import core, render  # noqa: E402

EXAMPLE = os.path.join(ROOT, 'templates', 'examples', 'scenario-a')
PILOT_B = os.path.join(ROOT, 'research', 'pilot', 'scenario-b')
PILOT_C = os.path.join(ROOT, 'research', 'pilot', 'scenario-c')
FIXTURE_RT = os.path.join(TOOLS, 'tests', 'fixtures', 'claim_lint', 'pilot-c-agent-rt.yaml')
FILES = ('claims', 'token_types', 'catalog_answers', 'hops')
TODAY = datetime.date(2026, 12, 19)


def load(design):
    return {k: core.load_yaml(os.path.join(design, k + '.yaml')) for k in FILES}


def lint(tmp_path, docs, src=EXAMPLE):
    d = tmp_path / 'design'
    d.mkdir(parents=True, exist_ok=True)
    for k, v in docs.items():
        with open(d / (k + '.yaml'), 'w', encoding='utf-8') as f:
            yaml.safe_dump(v, f, allow_unicode=True, sort_keys=False)
    for n in os.listdir(src):
        if n.startswith('claim_request_'):
            shutil.copy(os.path.join(src, n), d / n)
    return core.run(str(d), today=TODAY)


def by(res, rule, severity=None):
    return [f for f in res['findings'] if f['rule'] == rule and (severity is None or f['severity'] == severity)]


def tt(docs, tid):
    return next(t for t in docs['token_types']['token_types'] if t['id'] == tid)


def claim(docs, cid):
    return next(c for c in docs['claims']['claims'] if c['id'] == cid)


def agent_rt():
    return copy.deepcopy(core.load_yaml(FIXTURE_RT)['token_types'][0])


# ------------------------------------------------------------------ candidate 2: L15 and an opaque refresh token
def test_l15_opaque_rt_bound_by_mtls_needs_no_cnf_row(tmp_path):
    """Pass: the pilot C row (opaque, mtls, no claim carries in it)."""
    d = load(EXAMPLE)
    d['token_types']['token_types'].append(agent_rt())
    assert not [f for f in by(lint(tmp_path, d), 'L15') if f['target'] == 'token_type AGENT_RT']


def test_l15_opaque_rt_bound_by_dpop_needs_no_cnf_row(tmp_path):
    d = load(EXAMPLE)
    rt = agent_rt()
    rt['sender_constraint'] = 'dpop'
    d['token_types']['token_types'].append(rt)
    assert not [f for f in by(lint(tmp_path, d), 'L15') if f['target'] == 'token_type AGENT_RT']


def test_l15_jwt_rt_bound_without_cnf_row_still_fails(tmp_path):
    """Fail: the same row as a JWT carries claims, so the binding must be a cnf row."""
    d = load(EXAMPLE)
    rt = agent_rt()
    rt['format'] = 'jwt'
    d['token_types']['token_types'].append(rt)
    msgs = [f['message'] for f in by(lint(tmp_path, d), 'L15', 'warn') if f['target'] == 'token_type AGENT_RT']
    assert msgs and 'cnf の行がない' in msgs[0]


def test_l15_bound_access_token_without_cnf_row_still_fails(tmp_path):
    """Fail: an access token (here the opaque kind does not matter) is presented to resource servers."""
    d = load(EXAMPLE)
    rt = agent_rt()
    rt.update(id='AGENT_AT_X', kind='access_token')
    d['token_types']['token_types'].append(rt)
    assert [f for f in by(lint(tmp_path, d), 'L15', 'warn') if f['target'] == 'token_type AGENT_AT_X']


def test_l15_public_client_part_still_reads_an_opaque_rt(tmp_path):
    """The other half of L15 (public client RT without rotation + reuse detection or binding) is unchanged."""
    d = load(EXAMPLE)
    d['token_types']['issuance_profile']['client_type']['value'] = 'public'
    rt = agent_rt()
    rt.pop('sender_constraint')
    d['token_types']['token_types'].append(rt)
    msgs = [f['message'] for f in by(lint(tmp_path, d), 'L15', 'warn') if f['target'] == 'token_type AGENT_RT']
    assert msgs and '公開クライアント' in msgs[0]


def test_pilot_c_record_keeps_l15_as_recorded_and_a_copy_gets_the_fix(tmp_path):
    res = core.run(PILOT_C, today=TODAY)
    assert [f['target'] for f in by(res, 'L15', 'warn')] == ['token_type AGENT_RT']
    notice = by(res, 'FROZEN', 'info')
    assert len(notice) == 1 and '後に直した規則 L15 を、記録した時の形で当てる' in notice[0]['message']
    copy_ = tmp_path / 'scenario-c'
    shutil.copytree(PILOT_C, copy_)
    assert not by(core.run(str(copy_), today=TODAY), 'L15')


def test_rules_as_recorded_needs_the_pinned_files():
    frozen = {'matches': True, 'rules_match': True, 'rules_as_recorded': ['L15']}
    assert core.rules_as_recorded(frozen) == ['L15']
    assert core.rules_as_recorded(dict(frozen, matches=False)) == []
    assert core.rules_as_recorded(dict(frozen, rules_match=False)) == []   # claims.yaml, hops.yaml or token_types.yaml changed
    assert core.rules_as_recorded(None) == []


# ------------------------------------------------------------------ candidates 4-6: intended, on a copy of pilot B
@pytest.fixture()
def pilot_b():
    return load(PILOT_B)


def test_c4_phantom_with_claims_in_the_idp_at_warns_and_jwt_with_reissue_does_not(tmp_path, pilot_b):
    assert not [f for f in by(lint(tmp_path / 'jwt', pilot_b, PILOT_B), 'L62') if f['target'] == 'E-phantom.1']
    d = copy.deepcopy(pilot_b)
    d['token_types']['issuance_profile']['at_format']['value'] = 'phantom'
    assert [f for f in by(lint(tmp_path / 'phantom', d, PILOT_B), 'L62', 'warn') if f['target'] == 'E-phantom.1']


def test_c5_same_meaning_for_a_registered_name_and_the_difference_in_identifier_properties(tmp_path, pilot_b):
    d = copy.deepcopy(pilot_b)
    props = {'stable': False, 'reassignable': True, 'pairwise': False, 'id_scheme': 'email'}
    claim(d, 'C-sub-unread')['identifier_properties'] = props   # protocol row: L3 does not read it
    res = lint(tmp_path / 'ok', d, PILOT_B)
    assert not [f for f in by(res, 'L1b', 'error') if 'C-sub-unread' in f['target']]
    assert not [f for f in by(res, 'L3') if f['target'] == 'C-sub-unread']
    d2 = copy.deepcopy(d)
    claim(d2, 'C-sub-unread')['description'] = 'Okta ではログイン名、Entra ではアプリごとの仮名'
    assert [f for f in by(lint(tmp_path / 'desc', d2, PILOT_B), 'L1b', 'error') if f['target'] == 'C-sub・C-sub-unread']
    d3 = copy.deepcopy(d)
    claim(d3, 'C-sub-unread')['usage'] = 'identifier'
    assert [f for f in by(lint(tmp_path / 'id', d3, PILOT_B), 'L3', 'error') if f['target'] == 'C-sub-unread']


def test_c6_pinning_the_entra_tenant_with_tenant_binding_reads_the_design_as_multitenant(tmp_path, pilot_b):
    assert not by(lint(tmp_path / 'iss', pilot_b, PILOT_B), 'L9')
    d = copy.deepcopy(pilot_b)
    tt(d, 'ENTRA_AT')['tenant_binding'] = {'by': ['iss']}
    errs = by(lint(tmp_path / 'tb', d, PILOT_B), 'L9', 'error')
    assert len(errs) == 6 and all('issuers の iss の完全一致' in f['message'] for f in errs)


def test_l9_hint_only_when_multitenant_is_answered_no(tmp_path):
    d = load(EXAMPLE)   # scenario A is multitenant: no hint
    tt(d, 'AT').pop('tenant_binding')
    tt(d, 'IDT')['tenant_binding'] = {'by': ['iss']}
    assert [f for f in by(lint(tmp_path, d), 'L9', 'error') if 'issuers の iss の完全一致' not in f['message']]


# ------------------------------------------------------------------ accepted_warnings
def example_warn(docs, tmp_path):
    res = lint(tmp_path / 'base', docs)
    w = by(res, 'L11', 'warn')
    assert w, core.format_table(res)
    return res, w[0]


def test_accepted_warning_keeps_the_warning_and_attaches_the_reason(tmp_path):
    d = load(EXAMPLE)
    before, w = example_warn(d, tmp_path)
    reason = 'scope は API ゲートウェイの粗い判定にだけ使い、細かい判断は PDP に問う'
    d['catalog_answers']['accepted_warnings'] = [{'rule': 'L11', 'target': w['target'], 'reason': reason}]
    res = lint(tmp_path / 'after', d)
    assert res['counts'] == before['counts']
    got = [f for f in by(res, 'L11', 'warn') if f['target'] == w['target']]
    assert got and got[0]['accepted_reason'] == reason and got[0]['message'].endswith(f'（残す理由：{reason}）')
    assert not by(res, 'ACCEPT')
    assert f'残す理由：{reason}' in core.format_table(res)
    shown = render.sec_ci_result(None, res)['tables'][0]['rows']
    assert any(r['rule'] == 'L11' and reason in r['message'] for r in shown)


@pytest.mark.parametrize('entry, says', [
    ({'rule': 'L15', 'target': 'token_type NOPE', 'reason': '十分に長い理由をここに書いておく'}, '今の warn のどれにも当たらない'),
    ({'rule': 'R8', 'target': 'AT', 'reason': '十分に長い理由をここに書いておく'}, 'info には理由が要らない'),
    ({'rule': 'L11', 'target': 'C-scope', 'reason': '短い'}, 'reason がない'),
    ({'rule': 'L11', 'target': 'C-scope'}, 'reason がない'),
    ({'rule': 'L11'}, 'rule と target'),
])
def test_an_entry_that_explains_no_current_warning_is_itself_a_warning(tmp_path, entry, says):
    d = load(EXAMPLE)
    d['catalog_answers']['accepted_warnings'] = [entry]
    res = lint(tmp_path, d)
    acc = by(res, 'ACCEPT', 'warn')
    assert len(acc) == 1 and says in acc[0]['message']
    assert not [f for f in res['findings'] if 'accepted_reason' in f]


def test_an_error_cannot_be_accepted(tmp_path):
    d = load(EXAMPLE)
    d['token_types']['token_types'][0].pop('rationale')   # R1 error on the first token type
    first = d['token_types']['token_types'][0]['id']
    d['catalog_answers']['accepted_warnings'] = [{'rule': 'R1', 'target': f'token_type {first}', 'reason': '十分に長い理由をここに書いておく'}]
    res = lint(tmp_path, d)
    errs = [f for f in by(res, 'R1', 'error') if f['target'] == f'token_type {first}']
    assert errs and all('accepted_reason' not in f for f in errs)
    acc = by(res, 'ACCEPT', 'warn')
    assert len(acc) == 1 and 'error には理由を付けて残せない' in acc[0]['message']


def test_a_second_entry_for_the_same_warning_is_a_warning(tmp_path):
    d = load(EXAMPLE)
    e = {'rule': 'L11', 'target': 'C-scope', 'reason': '十分に長い理由をここに書いておく'}
    d['catalog_answers']['accepted_warnings'] = [e, dict(e)]
    res = lint(tmp_path, d)
    assert [f['message'] for f in by(res, 'ACCEPT')] == ['同じ warn の行が 2 つある。理由は 1 行にまとめる']


def test_no_key_and_an_empty_list_add_nothing(tmp_path):
    d = load(EXAMPLE)
    a = lint(tmp_path / 'a', d)
    d['catalog_answers']['accepted_warnings'] = []
    b = lint(tmp_path / 'b', d)
    assert a['counts'] == b['counts'] and not by(b, 'ACCEPT')
