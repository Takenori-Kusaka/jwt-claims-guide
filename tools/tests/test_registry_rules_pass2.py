# -*- coding: utf-8 -*-
"""Tests of the registry rules R15-R17 (#3, core-3 pass 2: tools/claim_lint/registry_rules.py). Each check has a fail case
(a counterexample: one change to a worked example that the check reports) and a pass case (the worked example as written,
or the declaration the check accepts). Measured false positives: research/template-design/core-3-pass2.md."""
import copy
import datetime
import os
import shutil
import sys

import yaml

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from claim_lint import core  # noqa: E402

EXAMPLES = {k: os.path.join(ROOT, 'templates', 'examples', 'scenario-' + k) for k in ('a', 'b')}
FILES = ('claims', 'token_types', 'catalog_answers', 'hops')
TODAY = datetime.date(2026, 12, 19)
_BASE = {s: {k: core.load_yaml(os.path.join(d, k + '.yaml')) for k in FILES} for s, d in EXAMPLES.items()}
RULES = ('R15', 'R16', 'R17')


def base(s):
    return copy.deepcopy(_BASE[s])


def lint(tmp_path, s, docs):
    d = tmp_path / ('design-' + s)
    d.mkdir(parents=True, exist_ok=True)
    for k, v in docs.items():
        with open(d / (k + '.yaml'), 'w', encoding='utf-8') as f:
            yaml.safe_dump(v, f, allow_unicode=True, sort_keys=False)
    for n in os.listdir(EXAMPLES[s]):
        if n.startswith('claim_request_'):
            shutil.copy(os.path.join(EXAMPLES[s], n), d / n)
    return core.run(str(d), today=TODAY)


def found(res, rule, target=None, text=None, severity='warn'):
    return [f for f in res['findings'] if f['rule'] == rule and f['severity'] == severity
            and (target is None or str(f['target']) == target) and (text is None or text in f['message'])]


def claim(docs, cid):
    return next(c for c in docs['claims']['claims'] if c['id'] == cid)


def tt(docs, tid):
    return next(t for t in docs['token_types']['token_types'] if t['id'] == tid)


def hop(docs, hid):
    return next(h for h in docs['hops']['hops'] if h['id'] == hid)


def answer(docs, event):
    return next(a for a in docs['catalog_answers']['answers'] if a['event'] == event)


# ------------------------------------------------------------------ pass: the worked examples
def test_examples_have_no_warning_of_r15_to_r17(tmp_path):
    for s in ('a', 'b'):
        res = lint(tmp_path, s, base(s))
        assert [f for f in res['findings'] if f['rule'] in RULES and f['severity'] == 'warn'] == [], s
        assert all(res['checked'].get(r) for r in RULES if s == 'b'), res['checked']   # B gives every rule an opportunity


# ------------------------------------------------------------------ R15 (p05-one-request-carries.R1・R7, p02-delegation-client.R5,
# p05-confused-deputy.R1, p10-four-questions.R1)
def test_r15_txn_token_asks_req_wl_and_peer(tmp_path):
    d = base('b')
    d['catalog_answers']['questions']['q-peer']['channel'] = None
    assert found(lint(tmp_path, 'b', d), 'R15', 'q-peer', 'channel')
    d['catalog_answers']['questions']['q-req-wl']['needed'] = False
    assert found(lint(tmp_path, 'b', d), 'R15', 'q-req-wl')


def test_r15_delegation_needs_act(tmp_path):
    d = base('b')
    claim(d, 'C-act')['carried_in'] = ['AGENT_AT']
    claim(d, 'C-act')['enforced_at'] = [e for e in claim(d, 'C-act').get('enforced_at') or [] if e.get('service') != 'invoices']
    res = lint(tmp_path, 'b', d)
    assert found(res, 'R15', 'hop H15', 'on_behalf が無く')        # asks for the new column
    hop(d, 'H15')['on_behalf'] = True
    assert found(lint(tmp_path, 'b', d), 'R15', 'hop H15', 'act の行が無い')
    hop(d, 'H15')['on_behalf'] = False                           # the subject's own client: no act needed
    assert not found(lint(tmp_path, 'b', d), 'R15', 'hop H15')


def test_r15_delegation_asks_q_actor(tmp_path):
    d = base('b')
    d['catalog_answers']['questions']['q-actor'] = {'needed': False, 'reason': '代理の操作は無いとした（反例）'}
    assert found(lint(tmp_path, 'b', d), 'R15', 'q-actor')


def test_r15_delegation_chain_keeps_nested_act(tmp_path):
    d = base('b')
    tt(d, 'TASK_AT')['max_delegation_depth'] = 1                 # H15 exchanges AGENT_AT (act) into TASK_AT (act)
    assert found(lint(tmp_path, 'b', d), 'R15', 'hop H15', '入れ子の act')
    del tt(d, 'TASK_AT')['max_delegation_depth']
    assert found(lint(tmp_path, 'b', d), 'R15', 'token_type TASK_AT', 'max_delegation_depth が無い')


def test_r15_user_key(tmp_path):
    d = base('b')
    del d['catalog_answers']['questions']['q-user']['key']
    assert found(lint(tmp_path, 'b', d), 'R15', 'q-user', 'key')
    d['catalog_answers']['questions']['q-user']['key'] = ['tid', 'oid']   # Entra's pair is accepted
    assert not found(lint(tmp_path, 'b', d), 'R15', 'q-user')


# ------------------------------------------------------------------ R16
def test_r16_fetch_failure_reason(tmp_path):
    d = base('b')
    tt(d, 'INT_AT')['unknown_kid']['on_fetch_failure'] = 'reject'
    assert found(lint(tmp_path, 'b', d), 'R16', 'unknown_kid', 'INT_AT')
    tt(d, 'INT_AT')['unknown_kid']['on_fetch_failure_reason'] = '支払いの経路は IdP の障害時に閉じる側に倒すと決めた（反例の理由）'
    assert not found(lint(tmp_path, 'b', d), 'R16', 'unknown_kid')


def test_r16_txn_context_declared(tmp_path):
    d = base('b')
    d['claims']['claims'] = [c for c in d['claims']['claims'] if c['id'] not in ('C-tctx', 'C-rctx')]
    assert found(lint(tmp_path, 'b', d), 'R16', 'token_type TXN', 'tctx も rctx も')
    assert not found(lint(tmp_path, 'b', base('b')), 'R16', 'token_type TXN')


def test_r16_non_human_short_lived_and_scoped(tmp_path):
    d = base('b')
    a = answer(d, 'I05')
    a.update(answer='該当', token_types=['INT_AT_DOCS'])
    tt(d, 'INT_AT_DOCS')['max_lifetime'] = 86400
    res = lint(tmp_path, 'b', d)
    assert found(res, 'R16', 'token_type INT_AT_DOCS', 'max_lifetime 86400')
    tt(d, 'INT_AT_DOCS')['max_lifetime'] = 60
    assert not found(lint(tmp_path, 'b', d), 'R16', 'token_type INT_AT_DOCS', 'max_lifetime')


def test_r16_internal_token_contents(tmp_path):
    d = base('b')
    claim(d, 'C-acr')['carried_in'] = [t for t in claim(d, 'C-acr')['carried_in'] if t != 'INT_AT_LEDGER']
    assert found(lint(tmp_path, 'b', d), 'R16', None, 'acr を運ばない')
    d = base('b')
    tt(d, 'INT_AT')['aud'] = []
    assert found(lint(tmp_path, 'b', d), 'R16', 'token_type INT_AT', '内部の aud')


def test_r16_rt_client_rotation(tmp_path):
    d = base('b')
    tt(d, 'RT')['rt_rotation'] = {'rotation': False, 'reuse_detection': 'no'}
    assert found(lint(tmp_path, 'b', d), 'R16', 'token_type RT', 'client_handles_rotation')
    tt(d, 'RT')['rt_rotation']['client_handles_rotation'] = True
    assert not found(lint(tmp_path, 'b', d), 'R16', 'token_type RT')


def test_r16_authorization_details_per_audience(tmp_path):
    d = base('b')
    vv = claim(d, 'C-authorization-details')['value_vocabulary']
    vv['used_by'] = {'https://claims.example.com/rar/payment': ['invoices']}   # invoice-mcp (H14) does not read it
    assert found(lint(tmp_path, 'b', d), 'R16', 'hop H14', 'rar/payment')
    del vv['used_by']
    assert found(lint(tmp_path, 'b', d), 'R16', 'C-authorization-details', 'used_by')


def test_r16_namespaced_name_is_registered(tmp_path):
    d = base('b')
    tt(d, 'INT_AT')['required_claims'].append('https://claims.example.com/.not_registered')
    assert found(lint(tmp_path, 'b', d), 'R16', 'token_type INT_AT', 'not_registered')


def test_r16_idp_custom_claim_limit(tmp_path):
    d = base('a')
    d['catalog_answers']['idp']['name'] = 'auth0'
    c = claim(d, 'C-tenant-id')
    c['max_bytes'] = 120000
    assert found(lint(tmp_path, 'a', d), 'R16', None, '100000 バイト')
    c['max_bytes'] = 36
    assert not found(lint(tmp_path, 'a', d), 'R16', None, 'バイトを超える')


# ------------------------------------------------------------------ R17
def test_r17_cnf_single_key(tmp_path):
    d = base('b')
    claim(d, 'C-cnf')['shape'] = 'array'
    assert found(lint(tmp_path, 'b', d), 'R17', 'C-cnf', 'RFC 7800')
    d = base('b')
    for cid, m in (('C-cnf-jkt', 'jkt'), ('C-cnf-x5t', 'x5t#S256')):
        r = copy.deepcopy(claim(d, 'C-cnf'))
        r.update(id=cid, path=['cnf', m], carried_in=['AGENT_AT'])
        d['claims']['claims'].append(r)
    assert found(lint(tmp_path, 'b', d), 'R17', 'token_type AGENT_AT', '2 つ以上')


def test_r17_verified_claims(tmp_path):
    d = base('a')
    c = claim(d, 'C-name')
    c['identity_verified'] = True
    assert found(lint(tmp_path, 'a', d), 'R17', 'C-name', 'verified_claims の外')
    c['path'] = ['verified_claims', 'claims', 'name']
    assert not found(lint(tmp_path, 'a', d), 'R17', 'C-name')
    d = base('a')
    claim(d, 'C-name')['usage'] = 'identifier'                    # a person's attribute used to match: say whether it was proofed
    assert found(lint(tmp_path, 'a', d), 'R17', 'C-name', 'identity_verified')


def test_r17_affiliation_not_from_mail_domain(tmp_path):
    d = base('b')
    c = claim(d, 'C-tenant-id')
    c['verification_method'] = 'メールアドレスのドメインからテナントを決める'
    assert found(lint(tmp_path, 'b', d), 'R17', 'C-tenant-id', 'ドメイン')
    c['verification_method'] = '契約のシステムのテナントの ID。メールのドメインからは決めない'
    assert not found(lint(tmp_path, 'b', d), 'R17', 'C-tenant-id')
    # review of #121: 「メールドメイン」 without の, and a negation outside the domain clause, are still found
    c['verification_method'] = 'メールドメインからテナントを決める'
    assert found(lint(tmp_path, 'b', d), 'R17', 'C-tenant-id', 'ドメイン')
    c['verification_method'] = 'メールアドレスのドメインからテナントを決める（契約のシステムがないため）'
    assert found(lint(tmp_path, 'b', d), 'R17', 'C-tenant-id', 'ドメイン')
    c['verification_method'] = '契約のシステムから付ける（メールのドメインを使わず）'
    assert not found(lint(tmp_path, 'b', d), 'R17', 'C-tenant-id')


def test_r17_access_context_name(tmp_path):
    d = base('b')
    r = copy.deepcopy(claim(d, 'C-tenant-id'))
    r.update(id='C-client-ip', name='ip', usage='display', type='string')
    r.pop('not_meaning', None)
    d['claims']['claims'].append(r)
    assert found(lint(tmp_path, 'b', d), 'R17', 'C-client-ip', '認証時')
    r.update(name='auth_ip', not_meaning='今の接続の IP ではない（認証した時点の値）')
    assert not found(lint(tmp_path, 'b', d), 'R17', 'C-client-ip')


def test_r17_owner_and_source(tmp_path):
    d = base('b')
    claim(d, 'C-tenant-id').pop('source_system', None)
    assert found(lint(tmp_path, 'b', d), 'R17', 'C-tenant-id', 'source_system')


def test_r17_shape(tmp_path):
    d = base('b')
    c = claim(d, 'C-roles')
    c.update(shape='single', type='string')
    assert found(lint(tmp_path, 'b', d), 'R17', 'C-roles', '配列')
    c['shape'] = 'space_delimited'
    assert found(lint(tmp_path, 'b', d), 'R17', 'C-roles', '空白区切り')
