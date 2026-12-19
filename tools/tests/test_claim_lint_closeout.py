# -*- coding: utf-8 -*-
"""Tests of the closing rules of claim_lint (tools/claim_lint/closeout.py, research/template-design/core-misc.md): parts of
L12 and L13, and L24, L34, L41, L45, L60. Each rule has a fail case (the counterexample) and a pass case (the correct
design). The examples A and B are correct designs: no closing rule fires on them. The false-positive measurement on the
pilots and the calibration designs is recorded in core-misc.md and kept by tools/calibration_check.py (LINT_LATER)."""
import copy
import datetime
import json
import os
import sys

import pytest

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from claim_lint import closeout, core  # noqa: E402

FILES = ('claims', 'token_types', 'catalog_answers', 'hops')
TODAY = datetime.date(2026, 12, 19)
EX = {s: os.path.join(ROOT, 'templates', 'examples', 'scenario-' + s) for s in ('a', 'b')}
_BASE = {s: {k: core.load_yaml(os.path.join(d, k + '.yaml')) for k in FILES} for s, d in EX.items()}
RULES = ('L12', 'L13', 'L24', 'L34', 'L41', 'L45', 'L60')


def docs(s='b'):
    return copy.deepcopy(_BASE[s])


def run(d, s='b'):
    return closeout.run(d, 'full', EX[s], ROOT, os.path.join(ROOT, 'templates', 'catalog'), TODAY)


def found(d, rule, s='b'):
    return sorted(f['target'] for f in run(d, s)[0] if f['rule'] == rule)


def claim(d, cid):
    return next(c for c in d['claims']['claims'] if c['id'] == cid)


def hop(d, hid):
    return next(h for h in d['hops']['hops'] if h['id'] == hid)


def new_claim(d, **kw):
    c = copy.deepcopy(claim(d, 'C-employee-id'))
    for k in ('answers', 'does_not_answer', 'enforced_at', 'identifier_properties', 'usage', 'restrictive'):
        c.pop(k, None)
    c.update(kw)
    d['claims']['claims'].append(c)
    return c


@pytest.mark.parametrize('s', ('a', 'b'))
def test_examples_have_no_closing_finding(s):
    findings, checked = run(docs(s), s)
    assert findings == []
    assert all(f['severity'] == 'warn' for f in findings)
    assert checked.get('L12-N24', 0) > 0 and checked.get('L24', 0) > 0 and checked.get('L45', 0) > 0


def test_core_runs_the_closing_rules_and_counts_them():
    res = core.run(EX['b'], today=TODAY)
    assert not [f for f in res['findings'] if f['rule'] in ('L24', 'L34', 'L41', 'L45', 'L60')]
    assert res['checked'].get('L12-N24', 0) > 0 and res['checked'].get('L13-both', 0) == 1 and res['checked'].get('L45', 0) > 0


# ------------------------------------------------------------------ L12: nested act in a check
def test_l12_fails_on_the_old_h15_check_and_passes_on_the_fixed_one():
    d = docs()
    h = hop(d, 'H15')
    assert any('認可に使わない' in c for c in h['validates']['checks'])  # the fixed text (pass case)
    assert found(d, 'L12') == []
    h['validates']['checks'] = [c.replace('最も外側の act.sub が invoice-mcp（今の代理者）。内側の act（agent:expense）は監査の記録だけで、認可に使わない',
                                          '最も外側の act.sub が invoice-mcp で、その内側が agent:expense') for c in h['validates']['checks']]
    assert found(d, 'L12') == ['hop H15']


def test_l12_reads_enforced_at_checks():
    d = docs()
    c = claim(d, 'C-employee-id')
    c['enforced_at'] = [{'service': 'invoices', 'check': 'act.act.sub が許可リストの依頼元にある'}]
    assert found(d, 'L12') == ['C-employee-id']
    c['enforced_at'] = [{'service': 'invoices', 'check': 'act.act.sub は監査の記録だけに残し、認可に使わない'}]
    assert found(d, 'L12') == []


# ------------------------------------------------------------------ L13: both identities decide
def test_l13_fails_when_the_caller_answer_has_no_enforced_at():
    d = docs()
    assert found(d, 'L13') == []
    for c in d['claims']['claims']:
        if 'q-agent' in (c.get('answers') or []):
            c.pop('enforced_at', None)
    assert found(d, 'L13') == ['q-agent']


def test_l13_is_silent_when_only_one_question_is_needed():
    d = docs()
    for c in d['claims']['claims']:
        if 'q-agent' in (c.get('answers') or []):
            c.pop('enforced_at', None)
    d['catalog_answers']['questions']['q-agent'] = {'needed': False, 'reason': 'エージェントもクライアントも区別しない'}
    assert found(d, 'L13') == []


# ------------------------------------------------------------------ L24: identifiers and amounts are strings
def test_l24_identifier_as_integer_fails_and_as_string_passes():
    d = docs()
    new_claim(d, id='C-x-id', name='x_id', usage='identifier', type='integer')
    assert found(d, 'L24') == ['C-x-id']
    claim(d, 'C-x-id')['type'] = 'string'
    assert found(d, 'L24') == []


def test_l24_amount_as_number_fails():
    d = docs()
    new_claim(d, id='C-limit', name='approval_limit', usage='authz', type='number', data_category=['user.financial'])
    assert found(d, 'L24') == ['C-limit']


# ------------------------------------------------------------------ L34: names an IdP keeps for itself
def test_l34_auth0_reserved_name_and_namespace():
    d = docs()
    d['catalog_answers']['idp'] = {'name': 'auth0', 'version': 'cloud'}
    assert found(d, 'L34') == []  # the names of example B are in the organization's namespace
    new_claim(d, id='C-roles2', name='roles', namespace=None)
    new_claim(d, id='C-ns', name='dept', namespace='https://tenant.auth0.com/')
    assert found(d, 'L34') == ['C-ns', 'C-roles2']


def test_l34_cognito_prefix_and_its_exceptions():
    d = docs()
    d['catalog_answers']['idp'] = {'name': 'cognito', 'version': '2026'}
    new_claim(d, id='C-cog', name='cognito:dept', namespace=None)
    new_claim(d, id='C-cog-groups', name='cognito:groups', namespace=None)
    assert found(d, 'L34') == ['C-cog']


def test_l34_is_silent_for_an_idp_without_a_list():
    d = docs()  # keycloak: no primary-source list
    new_claim(d, id='C-roles2', name='roles', namespace=None)
    assert found(d, 'L34') == []


# ------------------------------------------------------------------ L41: a received token passed on without exchange
def _passing_hop(d, to='docs'):
    up = hop(d, 'H4')
    h = {'id': 'H99', 'from': up['to'], 'to': to, 'kind': 'service', 'upstream': 'H4', 'token_type': up['token_type'],
         'aud': [to], 'scope': [], 'custom_claims': []}
    d['hops']['hops'].append(h)
    return h


def test_l41_passing_the_received_token_on_fails():
    d = docs()
    _passing_hop(d)
    assert found(d, 'L41') == ['hop H99']


def test_l41_handing_the_token_to_the_sts_passes():
    d = docs()
    ex = next(h for h in d['hops']['hops'] if h.get('kind') in ('exchange', 'reissue') and h.get('exchanger'))
    _passing_hop(d, to=ex['exchanger'])
    assert found(d, 'L41') == []


def test_l41_txn_token_travels_on():
    d = docs()
    h = _passing_hop(d)
    txn = next(t['id'] for t in d['token_types']['token_types'] if t.get('kind') == 'txn_token')
    hop(d, 'H4')['token_type'] = txn
    h['token_type'] = txn
    assert found(d, 'L41') == []


# ------------------------------------------------------------------ L45: the whole token in logs
def test_l45_logging_the_whole_token_fails():
    d = docs()
    t = next(t for t in d['token_types']['token_types'] if t.get('decision') == '採用')
    t['log_policy'] = '記録する'
    assert found(d, 'L45') == [f"token_type {t['id']}"]
    t['log_policy'] = '記録しない'
    assert found(d, 'L45') == []


# ------------------------------------------------------------------ L60: restrictive claims are enforced by every receiver
def test_l60_restrictive_claim_unenforced_fails_and_enforced_passes():
    d = docs()
    c = new_claim(d, id='C-ip-allow', name='ip_allow', type='array', restrictive=True, consumers=['orders', 'ledger'],
                  on_missing='既定値')
    c['enforced_at'] = [{'service': 'orders', 'check': '接続元の IP が ip_allow に含まれる'}]
    got = [f for f in run(d)[0] if f['rule'] == 'L60']
    assert len(got) == 2 and all(f['target'] == 'C-ip-allow' and f['severity'] == 'warn' for f in got)
    assert any('ledger' in f['message'] for f in got) and any('on_missing' in f['message'] for f in got)
    c['enforced_at'].append({'service': 'ledger', 'check': '接続元の IP が ip_allow に含まれる'})
    c['on_missing'] = '拒否'
    assert found(d, 'L60') == []
    c['consumers'] = []
    assert found(d, 'L60') == ['C-ip-allow']


def test_restrictive_is_an_optional_boolean_column_of_the_registry():
    schema = json.load(open(os.path.join(ROOT, 'templates', 'registry', 'claims.schema.json'), encoding='utf-8'))
    prop = schema['$defs']['claim']['properties']['restrictive']
    assert prop['type'] == 'boolean' and 'req:p11-pre-add-questions-2.R7' in prop['$comment']
    assert 'restrictive' not in schema['$defs']['claim'].get('required', [])


def test_closing_rules_are_warn_and_documented():
    rules_md = open(os.path.join(TOOLS, 'claim_lint', 'RULES.md'), encoding='utf-8').read()
    for r in RULES + ('L61',):
        assert f'| {r}' in rules_md.split('## 締めくくりの規則', 1)[1].split('\n## ', 1)[0], r
