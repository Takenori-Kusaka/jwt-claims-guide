# -*- coding: utf-8 -*-
"""Tests of the registry rules R11-R14 (#3, core-3: tools/claim_lint/registry_rules.py). Each check has a fail case
(a counterexample: one change to a worked example that the check reports) and a pass case (the worked example as
written, or the declaration the check accepts). Measured false positives: research/template-design/core-3-registry.md."""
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
RULES = ('R11', 'R12', 'R13', 'R14')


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


def adopt_like(docs, src, new_id, kind, **cols):
    """A new adopted token type made from an adopted row (so that the other columns are valid)."""
    t = copy.deepcopy(tt(docs, src))
    t.update(id=new_id, kind=kind, **cols)
    docs['token_types']['token_types'].append(t)
    return t


# ------------------------------------------------------------------ pass: the worked examples
def test_examples_have_no_new_warning_but_the_accepted_one(tmp_path):
    a = lint(tmp_path, 'a', base('a'))
    assert [f for f in a['findings'] if f['rule'] in RULES and f['severity'] == 'warn'] == []
    b = lint(tmp_path, 'b', base('b'))
    left = [f for f in b['findings'] if f['rule'] in RULES and f['severity'] == 'warn']
    assert {(f['rule'], f['target']) for f in left} == {('R12', 'token_type EXT_AT')}
    assert all(f.get('accepted_reason') for f in left)   # the reason written in accepted_warnings


# ------------------------------------------------------------------ R11
def test_r11_retire_shorter_than_acceptance(tmp_path):
    d = base('b')
    t = tt(d, 'INT_AT')
    t['key_rotation']['retire_after_seconds'] = 1
    assert found(lint(tmp_path, 'b', d), 'R11', 'token_type INT_AT', 'retire_after_seconds')


def test_r11_publish_before_refetch(tmp_path):
    d = base('b')
    t = tt(d, 'INT_AT')
    t['key_rotation']['publish_before_use_seconds'] = 1
    assert found(lint(tmp_path, 'b', d), 'R11', 'token_type INT_AT', 'publish_before_use_seconds')


def test_r11_refetch_interval_zero(tmp_path):
    d = base('b')
    tt(d, 'INT_AT')['unknown_kid']['refetch_min_interval_seconds'] = 0
    assert found(lint(tmp_path, 'b', d), 'R11', 'token_type INT_AT', 'refetch_min_interval_seconds')


# ------------------------------------------------------------------ R12
def test_r12_access_token_typ(tmp_path):
    d = base('a')
    tt(d, 'AT')['typ'] = 'JWT'   # Keycloak can choose at+jwt (idp_claims.yaml at_typ_selectable: true)
    res = lint(tmp_path, 'a', d)
    assert found(res, 'R12', 'token_type AT', 'at+jwt')


def test_r12_access_token_typ_fixed_by_idp_is_info(tmp_path):
    d = base('a')
    tt(d, 'AT')['typ'] = 'JWT'
    for e in d['catalog_answers']['idp'] if isinstance(d['catalog_answers']['idp'], list) else [d['catalog_answers']['idp']]:
        e['name'] = 'entra'   # Entra fixes typ JWT
    res = lint(tmp_path, 'a', d)
    assert not found(res, 'R12', 'token_type AT', 'at+jwt')
    assert found(res, 'R12', 'token_type AT', 'at+jwt', severity='info')


def test_r12_access_token_required_claim_missing(tmp_path):
    d = base('a')
    t = tt(d, 'AT')
    t['typ'] = 'JWT'
    t['required_claims'] = [c for c in t['required_claims'] if c != 'jti']
    assert found(lint(tmp_path, 'a', d), 'R12', 'token_type AT', 'jti')


def test_r12_client_id_deviation_recorded_is_not_warned(tmp_path):
    d = base('a')   # the example rejects client_id and records the deviation (C-client-id)
    tt(d, 'AT')['typ'] = 'JWT'
    res = lint(tmp_path, 'a', d)
    assert not found(res, 'R12', 'token_type AT', 'client_id')


def test_r12_txn_token_required(tmp_path):
    d = base('b')
    t = tt(d, 'TXN')
    t['required_claims'] = [c for c in t['required_claims'] if c != 'req_wl']
    assert found(lint(tmp_path, 'b', d), 'R12', 'token_type TXN', 'req_wl')


def test_r12_jarm(tmp_path):
    d = base('b')
    adopt_like(d, 'TXN', 'JARMX', 'jarm_response', typ='JWT', required_claims=['iss', 'aud'], max_lifetime=900)
    res = lint(tmp_path, 'b', d)
    assert found(res, 'R12', 'token_type JARMX', 'exp')
    assert found(res, 'R12', 'token_type JARMX', '600')


def test_r12_jarm_pass(tmp_path):
    d = base('b')
    adopt_like(d, 'TXN', 'JARMX', 'jarm_response', typ='JWT', required_claims=['iss', 'aud', 'exp'], max_lifetime=600)
    assert not found(lint(tmp_path, 'b', d), 'R12', 'token_type JARMX')


def test_r12_set_exp(tmp_path):
    d = base('b')
    adopt_like(d, 'LOGOUT', 'SETX', 'security_event_token', typ='secevent+jwt', required_claims=['iss', 'iat', 'jti', 'exp'])
    assert found(lint(tmp_path, 'b', d), 'R12', 'token_type SETX', 'exp')
    d = base('b')
    adopt_like(d, 'LOGOUT', 'SETX', 'security_event_token', typ='secevent+jwt', required_claims=['iss', 'iat', 'jti'])
    assert not found(lint(tmp_path, 'b', d), 'R12', 'token_type SETX')


# ------------------------------------------------------------------ R13
def test_r13_checklist_answers(tmp_path):
    for col, text in (('prior_art_search', 'prior_art_search'), ('consumer_access_path', 'consumer_access_path'),
                      ('provenance', 'provenance'), ('value_normalization', 'value_normalization')):
        d = base('a')
        del claim(d, 'C-tenant-id')[col]
        assert found(lint(tmp_path, 'a', d), 'R13', 'C-tenant-id', text), col


def test_r13_consumer_access_path_covers_every_consumer(tmp_path):
    d = base('b')
    claim(d, 'C-roles')['consumer_access_path'] = [{'consumer': 'gateway', 'via': 'token_library'}]
    assert found(lint(tmp_path, 'b', d), 'R13', 'C-roles', 'orders')


def test_r13_absent_semantics_null(tmp_path):
    d = base('a')
    del claim(d, 'C-user-id')['absent_semantics']['null']
    assert found(lint(tmp_path, 'a', d), 'R13', 'C-user-id', 'null')


def test_r13_acr_levels(tmp_path):
    d = base('b')
    claim(d, 'C-acr')['value_vocabulary']['levels'].pop('mfa')
    assert found(lint(tmp_path, 'b', d), 'R13', 'C-acr', 'mfa')


def test_r13_roles_vocabulary(tmp_path):
    d = base('a')
    del claim(d, 'C-roles')['value_vocabulary']
    assert found(lint(tmp_path, 'a', d), 'R13', 'C-roles', 'value_vocabulary')


def test_r13_signing_key_scope(tmp_path):
    d = base('a')   # multitenant (tenant claim), as L9 decides
    tt(d, 'AT').pop('signing_key_scope', None)
    assert found(lint(tmp_path, 'a', d), 'R13', 'token_type AT', 'signing_key_scope')


def test_r13_header_encoding(tmp_path):
    d = base('b')
    hop = d['hops']['hops'][0]   # the examples copy no claim to a header: add one
    fh = {'name': 'X-Org-Roles', 'claim': 'C-roles', 'strip_inbound': True, 'written_only_by': '入口だけ（同名の受信ヘッダーは捨てる）'}
    hop['forwarded_headers'] = [fh]
    assert found(lint(tmp_path, 'b', d), 'R13', f"hop {hop['id']}", 'encoding')
    fh['encoding'] = 'JSON の配列を base64url にする'
    assert not found(lint(tmp_path, 'b', d), 'R13', f"hop {hop['id']}", 'encoding')


def test_r13_recompute_trigger(tmp_path):
    d = base('b')
    a = next(x for x in d['catalog_answers']['answers'] if x.get('event') == 'I02')
    assert a['answer'] == '該当'
    target = next(c for c in d['claims']['claims'] if c.get('namespace') and c.get('decision') == '採用'
                  and set(c.get('carried_in') or []) & set(a.get('token_types') or []) and c.get('recompute_trigger'))
    del target['recompute_trigger']
    assert found(lint(tmp_path, 'b', d), 'R13', target['id'], 'recompute_trigger')


def test_r13_ssf_correlation(tmp_path):
    d = base('b')
    t = tt(d, 'INT_AT')
    rev = {'method': 'ssf_caep', 'worst_case_seconds': 60}
    t['revocation'] = [rev]
    assert found(lint(tmp_path, 'b', d), 'R13', 'token_type INT_AT', 'correlate_by')
    rev['correlate_by'] = 'txn'
    assert not found(lint(tmp_path, 'b', d), 'R13', 'token_type INT_AT', 'correlate_by')


# ------------------------------------------------------------------ R14
def test_r14_near_limit(tmp_path):
    d = base('b')
    c = claim(d, 'C-roles')
    c['max_items'], c['typical_items'] = 10, 9
    assert found(lint(tmp_path, 'b', d), 'R14', 'C-roles', 'typical_items')
    c['typical_items'] = 2
    assert not found(lint(tmp_path, 'b', d), 'R14', 'C-roles', 'typical_items')


def test_r14_email_verified(tmp_path):
    d = base('a')
    c = copy.deepcopy(claim(d, 'C-user-id'))
    c.update(id='C-ev', name='email_verified', namespace=None, type='boolean', usage='authz')
    d['claims']['claims'].append(c)
    assert found(lint(tmp_path, 'a', d), 'R14', 'C-ev', 'email_verified')


def test_r14_registered_name(tmp_path):
    d = base('a')
    claim(d, 'C-roles')['prior_art_search']['nearest'] = ['realm_access']
    assert found(lint(tmp_path, 'a', d), 'R14', 'C-roles', 'roles')


def test_r14_identifier_type(tmp_path):
    d = base('a')
    claim(d, 'C-user-id')['type'] = 'integer'
    assert found(lint(tmp_path, 'a', d), 'R14', 'C-user-id', 'integer')


def test_r14_may_vanish(tmp_path):
    d = base('b')
    c = claim(d, 'C-roles')
    c['overflow_strategy'] = '問い合わせに切り替える'
    c['on_missing'] = '無視'
    assert found(lint(tmp_path, 'b', d), 'R14', 'C-roles', '所属なし')


def test_r14_resource_indicator(tmp_path):
    d = base('a')
    t = tt(d, 'AT')
    t['aud'] = list(t['aud']) + ['other-api']
    assert found(lint(tmp_path, 'a', d), 'R14', 'token_type AT', 'resource_indicators')
    d['token_types']['issuance_profile']['request_protection']['value'] = ['resource_indicators']
    assert not found(lint(tmp_path, 'a', d), 'R14', 'token_type AT', 'resource_indicators')
