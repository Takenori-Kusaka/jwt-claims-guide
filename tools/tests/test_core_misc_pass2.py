# -*- coding: utf-8 -*-
"""Tests of core-misc-pass2 (research/template-design/core-misc-pass2.md): the last core requirements of #2, #4, #5, #16,
#17 and #18. Each check has a fail case (the counterexample) and a pass case (the correct design):

  R6b   a subject kind answered 該当 names the registry rows that represent it (p05-three-principals.R1)
  L55   a hop whose caller is an agent presents a token type with an adopted act (p12-antipatterns-2.R7)
  R3b   Cognito: client credentials mapped to custom claims needs the trigger event version V3_0 (p03-cognito-pre-token-hook.R2)
  L14   a draft-dependent row names the draft with its revision, and that revision is the latest one read (p10-guidance-standards.R2)
  catalogue  every issuance whose hook is called says what happens when the hook fails (p06-issuance-hook.R2)
  M_idp_keycloak  the reserved names, the case of attribute names and the mapper failure are written (p03-custom-claim-injection.R2,
        p04-case-and-characters.R4), from the Keycloak 26.8.0 source and the tokens recorded from Keycloak 26.8.0 on 2026-12-21
        (tools/tests/fixtures/claim_lint/keycloak/mapper-*.json, measure_mappers.py); nothing here runs Keycloak
  perspectives  every stage table of the review uses the 25 questions (p12-review-viewpoints.R19)
"""
import copy
import datetime
import json
import os
import re
import sys

import pytest

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from claim_lint import closeout, core, coverage, purpose  # noqa: E402
import catalog_check as cc  # noqa: E402

FILES = ('claims', 'token_types', 'catalog_answers', 'hops')
TODAY = datetime.date(2026, 12, 19)
EX = {s: os.path.join(ROOT, 'templates', 'examples', 'scenario-' + s) for s in ('a', 'b')}
_BASE = {s: {k: core.load_yaml(os.path.join(d, k + '.yaml')) for k in FILES} for s, d in EX.items()}


def docs(s='b'):
    return copy.deepcopy(_BASE[s])


def closing(d, rule, s='b'):
    fs, checked = closeout.run(d, 'full', EX[s], ROOT, os.path.join(ROOT, 'templates', 'catalog'), TODAY)
    return sorted(f['target'] for f in fs if f['rule'] == rule), checked


def claim(d, cid):
    return next(c for c in d['claims']['claims'] if c['id'] == cid)


def hop(d, hid):
    return next(h for h in d['hops']['hops'] if h['id'] == hid)


# ------------------------------------------------------------------ R6b
@pytest.mark.parametrize('s', ('a', 'b'))
def test_r6b_examples_name_the_rows_of_each_kind(s):
    got, checked = closing(docs(s), 'R6b', s)
    assert got == [] and checked.get('R6b', 0) >= 1


def test_r6b_fails_without_represented_by_or_with_an_unknown_row():
    d = docs('b')
    sk = d['catalog_answers']['pairwise']['subject_kinds']
    del sk['ワークロード']['represented_by']
    sk['利用者']['represented_by'] = ['C-sub', 'C-nowhere']
    got, _ = closing(d, 'R6b')
    assert got == ['subject_kinds:ワークロード', 'subject_kinds:利用者']


def test_r6b_does_not_ask_a_kind_answered_out_of_scope():
    d = docs('a')
    assert d['catalog_answers']['pairwise']['subject_kinds']['ワークロード']['answer'] == '対象外'
    got, checked = closing(d, 'R6b', 'a')
    assert got == [] and checked['R6b'] == 1


def test_r6b_frozen_pilots_do_not_run_it():
    for p in ('research/pilot/scenario-b', 'research/pilot/scenario-c'):
        res = core.run(os.path.join(ROOT, p), today=TODAY)
        assert not [f for f in res['findings'] if f['rule'] == 'R6b']


# ------------------------------------------------------------------ L55
def test_l55_example_b_agent_hop_carries_act():
    got, checked = closing(docs('b'), 'L55')
    assert got == [] and checked['L55'] == 1
    assert hop(docs('b'), 'H14')['caller_kind'] == 'agent'


def test_l55_fails_when_the_agent_token_has_no_act():
    d = docs('b')
    claim(d, 'C-act')['carried_in'] = ['TASK_AT']  # the agent now calls with a token without act
    got, _ = closing(d, 'L55')
    assert got == ['hop H14']


def test_l55_fails_when_an_agent_borrows_the_user_token():
    d = docs('b')
    hop(d, 'H2')['caller_kind'] = 'agent'  # an agent calling the gateway with the user's KC_AT
    got, _ = closing(d, 'L55')
    assert got == ['hop H2']


def test_l55_does_not_read_the_from_text():
    d = docs('b')
    del hop(d, 'H14')['caller_kind']
    claim(d, 'C-act')['carried_in'] = ['TASK_AT']
    got, checked = closing(d, 'L55')
    assert got == [] and checked.get('L55', 0) == 0


# ------------------------------------------------------------------ R3b: Cognito trigger event version
def cognito(version=None, mapped=True):
    block = {'name': 'cognito', 'token_types': ['COGNITO_AT'],
             'trigger_list': [{'trigger': 'TokenGeneration_HostedAuth', 'events': ['I01']},
                              {'trigger': 'TokenGeneration_ClientCredentials', 'events': ['I05']} if mapped else
                              {'trigger': 'TokenGeneration_ClientCredentials', 'out_of_scope': {'assumption': 'x', 'breaks_when': 'y'}}]}
    if version:
        block['trigger_event_version'] = version
    return {'name': 'cognito', 'block': block, 'token_types': {'COGNITO_AT'}, 'kind': None, 'target': 'idp[cognito]'}


CUSTOMS = [{'id': 'C-tenant', 'carried_in': ['COGNITO_AT']}]
ANSWERS = {'I05': {'answer': '該当', 'token_types': ['COGNITO_AT']}, 'I01': {'answer': '該当', 'token_types': ['COGNITO_AT']}}


@pytest.mark.parametrize('version,n', ((None, 1), ('V1_0', 1), ('V2_0', 1), ('V3_0', 0)))
def test_r3b_cognito_client_credentials_needs_v3(version, n):
    out = coverage._r3b_cognito_version(cognito(version), CUSTOMS, ANSWERS, [])
    assert len(out) == n and all(f['rule'] == 'R3b' and f['severity'] == 'warn' for f in out)


def test_r3b_cognito_not_asked_without_m2m_or_custom_claims():
    assert coverage._r3b_cognito_version(cognito(mapped=False), CUSTOMS, ANSWERS, []) == []
    assert coverage._r3b_cognito_version(cognito(), [{'id': 'C-x', 'carried_in': ['OTHER']}], ANSWERS, []) == []
    no = dict(ANSWERS, I05={'answer': '対象外'})
    assert coverage._r3b_cognito_version(cognito(), CUSTOMS, no, []) == []


def test_r3b_cognito_version_through_the_rule():
    """End to end on the multi-IdP fixture (pilot B moved to five IdPs): map client credentials to I05 for Cognito."""
    fx = os.path.join(TOOLS, 'tests', 'fixtures', 'claim_lint', 'pilot-b-migrated')
    d = {k: core.load_yaml(os.path.join(fx, k + '.yaml')) for k in FILES}
    cog = next(e for e in d['catalog_answers']['idp'] if e['name'] == 'cognito')
    cc_item = next(t for t in cog['trigger_list'] if t['trigger'] == 'TokenGeneration_ClientCredentials')
    claims = d['claims']['claims']
    some = coverage.custom_claims(claims, os.path.join(ROOT, 'templates', 'catalog'))[0]
    added = copy.deepcopy(some)  # a custom claim that the Cognito hook adds to the M2M token
    added.update(id='C-cognito-m2m', carried_in=['COGNITO_AT'], issue_events=None)
    claims.append(added)
    catalog = []
    for name in ('issue_events', 'use_events'):
        catalog += core.catalog_events(core.load_yaml(os.path.join(ROOT, 'templates', 'catalog', name + '.yaml')))

    def r3b(doc):
        return [f for f in coverage.rule_r3b(claims, doc, catalog, os.path.join(ROOT, 'templates', 'catalog'),
                                             d['token_types']['token_types']) if f['target'] == 'idp[cognito]']
    before = r3b(d['catalog_answers'])
    cc_item.pop('out_of_scope')
    cc_item['events'] = ['I05']
    ans = next(a for a in d['catalog_answers']['answers'] if a['event'] == 'I05')
    ans.update(answer='該当', token_types=sorted(set(ans.get('token_types') or []) | {'COGNITO_AT'}))
    after = r3b(d['catalog_answers'])
    assert len(after) == len(before) + 1 and 'V3_0' in after[-1]['message']
    cog['trigger_event_version'] = 'V3_0'
    assert len(r3b(d['catalog_answers'])) == len(before)


def test_trigger_event_version_is_in_the_schema():
    s = json.load(open(os.path.join(ROOT, 'templates', 'registry', 'catalog_answers.schema.json'), encoding='utf-8'))
    assert s['$defs']['idp']['properties']['trigger_event_version']['enum'][:3] == ['V1_0', 'V2_0', 'V3_0']


# ------------------------------------------------------------------ L14: the revision of the draft
def l14(d):
    x = purpose.X(d, ROOT)
    purpose.rule_l14(x)
    return x


def test_l14_example_b_names_the_latest_revision():
    x = l14(docs('b'))
    assert x.findings == [] and x.checked['L14-state'] >= 4


def test_l14_older_revision_is_reported_with_the_date_read():
    d = docs('b')
    c = claim(d, 'C-txn')
    c['spec_version'] = ['draft-ietf-oauth-transaction-tokens-10']
    c['refs'] = [r for r in c['refs'] if 'draft-' not in str(r.get('id'))] + \
        [{'kind': 'spec', 'id': 'draft-ietf-oauth-transaction-tokens-10 §9.2', 'url': 'https://example.invalid/'}]
    x = l14(d)
    msgs = [f['message'] for f in x.findings if f['target'] == 'C-txn']
    assert len(msgs) == 1 and '-11' in msgs[0] and '2026-12-19' in msgs[0]


def test_l14_an_older_revision_cited_as_history_is_not_reported():
    # PR #122 review: a row that names the latest revision and, as history, an older one ("-10 から -11 で変わった")
    # is up to date; only the newest revision of each draft is compared
    d = docs('b')
    c = claim(d, 'C-txn')
    c['spec_version'] = ['draft-ietf-oauth-transaction-tokens-11（draft-ietf-oauth-transaction-tokens-10 から読み直した）']
    assert [f for f in l14(d).findings if f['target'] == 'C-txn'] == []


def test_l14_row_without_a_versioned_draft_name():
    d = docs('b')
    c = claim(d, 'C-req-wl')
    c['spec_version'] = ['Transaction Tokens（草案）']
    c['refs'] = [r for r in c['refs'] if 'draft-' not in str(r.get('id'))]
    x = l14(d)
    assert [f['target'] for f in x.findings] == ['C-req-wl']
    assert 'draft-…-NN' in x.findings[0]['message']


def test_l14_draft_not_in_the_list_is_not_compared():
    d = docs('b')
    claim(d, 'C-tctx')['spec_version'] = ['draft-ietf-oauth-transaction-tokens-11', 'draft-example-unlisted-01']
    assert l14(d).findings == []


def test_l14_latest_list_has_dates_and_sources():
    dc = core.load_yaml(os.path.join(TOOLS, 'claim_lint', 'draft_claims.yaml'))
    assert re.match(r'^\d{4}-\d{2}-\d{2}$', dc['latest_checked_on'])
    for name, v in dc['latest'].items():
        assert re.match(r'^\d{2}$', v['rev']) and v['url'].startswith('https://datatracker.ietf.org/doc/' + name)
    # the drafts the designs name are listed at a revision not older than the one they use
    for name, rev in purpose.VERSIONED_DRAFT.findall(json.dumps(_BASE['b']['claims'], ensure_ascii=False)):
        if name in dc['latest']:
            assert int(rev) <= int(dc['latest'][name]['rev'])


# ------------------------------------------------------------------ catalogue: hook_on_failure
def test_every_hooked_issuance_says_what_a_failure_does():
    docs_, findings = cc.load()
    assert findings == []
    n = 0
    for e in docs_['issue_events']['events']:
        for name in cc.IDPS:
            b = e['idp'][name]
            if b.get('hook_invoked') in ('yes', 'conditional'):
                n += 1
                assert b['hook_on_failure']['result'] in cc.HOOK_FAILURE
    assert n >= 20
    kc = next(e for e in docs_['issue_events']['events'] if e['id'] == 'I01')['idp']['keycloak']['hook_on_failure']
    assert kc['result'] == 'fails' and 'github.com/keycloak/keycloak/blob/26.8.0' in kc['source_refs'][0]['url']
    assert 'mapper-probe.json' in kc['source_refs'][1]['id']  # the recorded measurement (2026-12-21)


def test_catalog_check_requires_hook_on_failure():
    docs_, _ = cc.load()
    bad = copy.deepcopy(docs_)
    i01 = next(e for e in bad['issue_events']['events'] if e['id'] == 'I01')
    del i01['idp']['keycloak']['hook_on_failure']
    i02 = next(e for e in bad['issue_events']['events'] if e['id'] == 'I02')
    i02['idp']['auth0']['hook_on_failure'] = {'result': 'fails', 'note': '出どころの無い値'}
    msgs = [f['message'] for f in cc.run(docs=bad)['findings'] if f['severity'] == 'error']
    assert any('hook_on_failure（' in m for m in msgs)
    assert any('出どころ' in m and 'hook_on_failure' in m for m in msgs)


# ------------------------------------------------------------------ M_idp_keycloak 11.: written from the 26.8.0 source
def _limits():
    text = open(os.path.join(ROOT, 'templates', 'modules', 'M_idp_keycloak.md'), encoding='utf-8').read()
    a = text.index('<a id="limits"></a>')
    return text[a:text.index('<a id="token-preview"></a>')]


# OIDCAttributeMapperHelper (tag 26.8.0): the claims with a setter (overwritten) and the claims set by the server (ignored)
KC_OVERWRITE = ('sub', 'azp', 'acr', 'auth_time', 'aud')
KC_IGNORED = ('jti', 'typ', 'iat', 'exp', 'iss', 'scope', 'nonce', 'session_state')


def test_keycloak_limits_write_the_reserved_names_case_and_failure():
    part = _limits()
    row = next(l for l in part.splitlines() if l.startswith('| 予約名との衝突'))
    for n in KC_OVERWRITE + KC_IGNORED:
        assert f'`{n}`' in row, n
    assert '上書き' in row and '無視' in row
    case = next(l for l in part.splitlines() if l.startswith('| 大小の扱い'))
    assert '完全一致' in case and 'クレームの無いトークンが出る' in case
    fail = next(l for l in part.splitlines() if l.startswith('| マッパーの失敗'))
    assert '実測した' in fail and 'fails' in fail and 'mapper-probe.json' in fail
    assert '実測' in row and 'mapper-reserved.at.json' in row and '実測' in case and 'mapper-case.at.json' in case
    assert 'req:p03-custom-claim-injection.R2' in part and 'req:p04-case-and-characters.R4' in part
    assert part.count('blob/26.8.0/') >= 3  # the source is pinned to the tag the measurements used
    for idp in ('Cognito', 'Okta', 'Entra', 'Auth0'):
        assert idp in part


# ------------------------------------------------------------------ Keycloak 26.8.0: the recorded mapper measurements
KC_FIX = os.path.join(ROOT, 'tools', 'tests', 'fixtures', 'claim_lint', 'keycloak')


def _kc(name):
    rec = json.load(open(os.path.join(KC_FIX, name), encoding='utf-8'))
    if 'payload_json' in rec:
        assert 'Keycloak 26.8.0' in rec['_note'] and rec['issued_on'] == '2026-12-21'
        return rec, json.loads(rec['header_json']), json.loads(rec['payload_json'])
    return rec, None, None


def test_kc_reserved_names_overwritten_or_ignored_as_recorded():
    """p03-custom-claim-injection.R2: Hardcoded claim mappers named after registered claims. sub, azp and aud take the
    mapper's value; jti, typ, exp, iss and scope keep Keycloak's value (the mapper is ignored, a warning in the log);
    iss.sub (below an ignored name) gives nothing; an ordinary name is added. The request does not fail."""
    probe, _, _ = _kc('mapper-probe.json')
    sent = probe['setup']['reserved']
    _, _, at = _kc('mapper-reserved.at.json')
    _, _, idt = _kc('mapper-reserved.idt.json')
    for tok in (at, idt):
        assert tok['sub'] == sent['sub'] and tok['azp'] == sent['azp']  # overwritten
        assert tok['iss'].endswith('/realms/mappers') and tok['iss'] != sent['iss']  # ignored
        for n in ('jti', 'exp', 'typ'):
            assert tok[n] != sent[n], n
        assert tok['plan'] == sent['plan']
        assert not any('mapper-iss-sub' in json.dumps(v) for v in tok.values())  # iss.sub: nothing
    assert at['scope'] != sent['scope'] and 'mapper' not in at['scope']
    assert idt['aud'] == sent['aud']  # the client id in aud is replaced
    assert at['aud'][0] == sent['aud'] and 'mp-reserved' not in at['aud']  # a later audience mapper adds account
    ignored = {re.search(r"Claim '([^']+)' is non-modifiable", l).group(1) for l in probe['server_log'] if 'non-modifiable' in l}
    assert ignored == {'jti', 'typ', 'exp', 'iss', 'scope'} and ignored <= set(KC_IGNORED)
    assert {'sub', 'azp', 'aud'} <= set(KC_OVERWRITE)


def test_kc_attribute_name_case_drops_the_claim_as_recorded():
    """p04-case-and-characters.R4: the user has the attribute tenantId; only the mapper that names it exactly writes
    its claim. tenantid and TENANTID give a token without their claims (no error)."""
    probe, _, _ = _kc('mapper-probe.json')
    assert probe['setup']['stored_user_attributes'] == {'tenantId': ['t1']}
    assert probe['setup']['case'] == {'tenant_exact': 'tenantId', 'tenant_lower': 'tenantid', 'tenant_upper': 'TENANTID'}
    _, _, at = _kc('mapper-case.at.json')
    assert at['tenant_exact'] == 't1'
    assert 'tenant_lower' not in at and 'tenant_upper' not in at


def test_kc_throwing_mapper_fails_the_request_as_recorded():
    """p03-custom-claim-injection.R2 / p06-issuance-hook.R2: a mapper that throws makes the token request fail (500), no
    token is issued; the catalogue's hook_on_failure of Keycloak says fails."""
    probe, _, _ = _kc('mapper-probe.json')
    assert probe['keycloak_version'] == '26.8.0'
    r = probe['throwing_mapper']
    assert r['status'] == 500 and r['body'].get('error') == 'unknown_error' and 'access_token' not in r['body']
    assert any('Uncaught server error' in l and 'jcg-throwing-mapper' in l for l in probe['server_log'])
    for name in ('mapper-reserved.at.json', 'mapper-reserved.idt.json', 'mapper-case.at.json', 'mapper-probe.json'):
        text = open(os.path.join(KC_FIX, name), encoding='utf-8').read()
        assert not re.search(r'eyJ[\w-]+\.eyJ[\w-]+\.[\w-]+', text), name  # no compact token is kept


# ------------------------------------------------------------------ perspectives: every stage uses the 25 questions
def test_every_stage_table_uses_the_25_questions():
    text = open(os.path.join(ROOT, 'templates', 'review', 'perspectives.md'), encoding='utf-8').read()
    stages = ('stage-definition', 'stage-issuance', 'stage-propagation', 'stage-validation', 'stage-authorization', 'stage-operations')
    for st in stages:
        a = text.index(f'<a id="{st}"></a>')
        table = text[a:text.index('根拠：', a)]
        assert re.search(r'`pa-\d{2}`', table), st
