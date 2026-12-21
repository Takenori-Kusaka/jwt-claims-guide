# -*- coding: utf-8 -*-
"""Tests of the parts of core-6 pass 2 (tools/claim_lint/pass2.py, drift D15; research/template-design/core-6-pass2.md).

Each part reads an optional column added for the last core requirements of #6. Every part has a fail fixture (the
counterexample of the requirement, written with the new column: the seeded error of the #12 calibration sets where there is
one, otherwise a worked example changed in one place) and a pass fixture (the correct design). All parts are warn.

The false-positive measurement of core-6-pass2.md is repeated here: on the worked examples A and B (which fill the new
columns) no part reports a warning; on the pilot records and the four control designs (which cannot change) every warning of
a part is a missing new column, never a finding about the design."""
import copy
import datetime
import json
import os
import shutil
import sys

import pytest
import yaml

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from claim_lint import core, drift, keycloak, pass2  # noqa: E402
import calibration_check  # noqa: E402

EX_A = os.path.join(ROOT, 'templates', 'examples', 'scenario-a')
EX_B = os.path.join(ROOT, 'templates', 'examples', 'scenario-b')
PILOT_B = os.path.join(ROOT, 'research', 'pilot', 'scenario-b')
PILOT_C = os.path.join(ROOT, 'research', 'pilot', 'scenario-c')
FILES = ('claims', 'token_types', 'catalog_answers', 'hops')
TODAY = datetime.date(2026, 12, 19)
KC = os.path.join(TOOLS, 'tests', 'fixtures', 'claim_lint', 'keycloak')
NS = 'https://claims.example.com/'


def p2(res, part=None, severity='warn'):
    return [f for f in res['findings'] if f.get('part') and f['severity'] == severity and (part is None or f['part'] == part)]


def docs_of(d):
    return {k: core.load_yaml(os.path.join(d, k + '.yaml')) for k in FILES}


def lint(tmp_path, src, change=None, name='design'):
    d = tmp_path / name
    shutil.copytree(src, d)
    if change:
        docs = docs_of(str(d))
        change(docs)
        for k, v in docs.items():
            with open(d / (k + '.yaml'), 'w', encoding='utf-8') as f:
                yaml.safe_dump(v, f, allow_unicode=True, sort_keys=False)
    return core.run(str(d), today=TODAY)


def row(docs, part, rid):
    return next(r for r in docs[part][part] if r['id'] == rid)


def targets(res, part):
    return sorted(f['target'] for f in p2(res, part))


@pytest.fixture(scope='module')
def calib(tmp_path_factory):
    base = tmp_path_factory.mktemp('calib2')
    out = {}
    for d in ('seeded-b', 'control-a', 'control-b', 'control-c', 'control-d'):
        calibration_check.materialize(d, str(base / d))
        out[d] = str(base / d)
    return out


# ------------------------------------------------------------------ false positives
@pytest.mark.parametrize('path', [EX_A, EX_B])
def test_no_warning_on_the_worked_examples(path):
    res = core.run(path, today=TODAY)
    assert not p2(res), p2(res)


@pytest.mark.parametrize('path', [PILOT_B, PILOT_C])
def test_pilots_keep_their_record(path):
    """The frozen records: the parts that ask a column added after them are in rules_not_run (pilot B), so nothing new."""
    res = core.run(path, today=TODAY)
    assert not p2(res), p2(res)


def test_frozen_record_leaves_out_parts_only(tmp_path):
    """rules_not_run names parts: the warnings of the part are left out, and the FROZEN info names them."""
    res = core.run(PILOT_B, today=TODAY)
    info = [f for f in res['findings'] if f['rule'] == 'FROZEN']
    assert info and 'L37 C-groups' in info[0]['message'] and 'L8 token_type INTERNAL_TOKEN' in info[0]['message']
    found, left = core.without_later_rules(
        [dict(rule='L37', severity='warn', target='x', message='m', part='L37.absent_effect'),
         dict(rule='L37', severity='warn', target='y', message='m')],
        {'matches': True, 'rules_match': True, 'rules_not_run': ['L37.absent_effect']})
    assert [f['target'] for f in found] == ['y'] and [f['target'] for f in left] == ['x']


def test_controls_get_missing_columns_only(calib):
    """On the correct designs of the calibration sets every warning of a part is a new column that is not written."""
    for d in ('control-a', 'control-b', 'control-c', 'control-d'):
        res = core.run(calib[d], today=TODAY)
        for f in p2(res):
            assert pass2.NEW_COLUMN in f['message'], (d, f)


# ------------------------------------------------------------------ L37: what a missing authz claim allows
def test_l37_absent_effect_fail_default_grant(tmp_path):
    """p03-custom-claim-injection.R1, p06-issuance-hook.R1: a missing claim read as a default permission set."""
    res = lint(tmp_path, EX_A, lambda d: row(d, 'claims', 'C-roles').update(absent_effect='grants_default'))
    assert targets(res, 'L37.absent_effect') == ['C-roles'] and 'fail-open' in p2(res, 'L37.absent_effect')[0]['message']


def test_l37_absent_effect_fail_everything(tmp_path):
    """p07-data-layer-checklist.R10: a missing claim lets every row through."""
    res = lint(tmp_path, EX_A, lambda d: row(d, 'claims', 'C-roles').update(absent_effect='grants_all'))
    assert targets(res, 'L37.absent_effect') == ['C-roles']


def test_l37_absent_effect_missing_column(tmp_path):
    """p04-absent-null-false-empty.R2, p04-forward-compatibility.R2, p06-flow-checklist.R2: the column is asked."""
    res = lint(tmp_path, EX_A, lambda d: row(d, 'claims', 'C-roles').pop('absent_effect'))
    assert targets(res, 'L37.absent_effect') == ['C-roles'] and pass2.NEW_COLUMN in p2(res, 'L37.absent_effect')[0]['message']


def test_l37_absent_effect_pass_rejected_or_nothing(tmp_path):
    res = lint(tmp_path, EX_A, lambda d: row(d, 'claims', 'C-roles').update(on_missing='拒否', absent_effect='grants_all'))
    assert not p2(res, 'L37.absent_effect')
    assert not p2(core.run(EX_A, today=TODAY), 'L37.absent_effect')


def test_l37_db_only(tmp_path):
    """p07-data-layer-checklist.R10: not only DDM / RLS. Fail: the tenant claim is enforced by the database only."""
    def change(d):
        c = row(d, 'claims', 'C-tenant-id')
        c['enforced_at'] = [e for e in c['enforced_at'] if e['service'] == 'postgres']
    assert targets(lint(tmp_path, EX_A, change), 'L37.db_only') == ['C-tenant-id']
    assert not p2(core.run(EX_A, today=TODAY), 'L37.db_only')


# ------------------------------------------------------------------ L9: the tenant that filters the rows
def _tf(**kw):
    def change(d):
        row(d, 'hops', 'H3')['tenant_filter'].update(kw)
    return change


def test_l9_tenant_filter_request_parameter(tmp_path):
    """p03-entra-oid-tid.R4 (B06): the rows are filtered by a request parameter."""
    res = lint(tmp_path, EX_A, _tf(source='request_parameter'))
    assert targets(res, 'L9.tenant_filter') == ['hop H3'] and 'source: request_parameter' in p2(res, 'L9.tenant_filter')[0]['message']


def test_l9_tenant_filter_bypass_rls(tmp_path):
    """B06: the pool role has BYPASSRLS."""
    res = lint(tmp_path, EX_A, _tf(bypass_rls=True))
    assert targets(res, 'L9.tenant_filter') == ['hop H3'] and 'BYPASSRLS' in p2(res, 'L9.tenant_filter')[0]['message']


def test_l9_tenant_filter_not_the_tenant_binding(tmp_path):
    res = lint(tmp_path, EX_A, _tf(claim='C-user-id'))
    assert targets(res, 'L9.tenant_filter') == ['hop H3'] and 'tenant_binding.claim' in p2(res, 'L9.tenant_filter')[0]['message']


def test_l9_tenant_filter_token_not_received(tmp_path):
    def change(d):
        row(d, 'hops', 'H3')['tenant_filter'].update(token_type='IDT')
        row(d, 'claims', 'C-tenant-id')['carried_in'] = ['AT', 'IDT']
    res = lint(tmp_path, EX_A, change)
    assert any('受け取るホップがない' in f['message'] for f in p2(res, 'L9.tenant_filter'))


def test_l9_tenant_filter_missing(tmp_path):
    res = lint(tmp_path, EX_A, lambda d: row(d, 'hops', 'H3').pop('tenant_filter'))
    assert targets(res, 'L9.tenant_filter') == ['hop H3']


def test_l9_tenant_filter_txn_context(calib, tmp_path):
    """p06-flow-browser-to-db.R5 (seeded-b): shipment-svc receives PARTNER_AT and the Txn-Token, and filters by the AT."""
    def wrong(d):
        row(d, 'hops', 'H14')['tenant_filter'] = {'source': 'token_claim', 'claim': 'C-client-id', 'token_type': 'PARTNER_AT', 'bypass_rls': False}
    res = lint(tmp_path, calib['seeded-b'], wrong, 'wrong')
    assert any(f['target'] == 'hop H14' and 'tctx' in f['message'] for f in p2(res, 'L9.tenant_filter'))

    def right(d):
        row(d, 'hops', 'H14')['tenant_filter'] = {'source': 'token_claim', 'claim': 'C-tenant-id', 'token_type': 'TXN_TOKEN', 'bypass_rls': False}
    res = lint(tmp_path, calib['seeded-b'], right, 'right')
    assert 'hop H14' not in targets(res, 'L9.tenant_filter')


def test_l9_tenant_filter_pass():
    assert not p2(core.run(EX_A, today=TODAY), 'L9.tenant_filter')


# ------------------------------------------------------------------ L3: lookup keys
def test_l3_match_key_mutable(tmp_path):
    """p04-immutable-identifiers.R1 (C08): the service looks the subject up by a login name / e-mail."""
    def change(d):
        row(d, 'claims', 'C-roles').setdefault('enforced_at', []).append(
            {'service': 'saas-api', 'check': '利用者のロールを台帳で引く', 'against': ['data_layer'], 'key': 'C-email'})
    res = lint(tmp_path, EX_A, change)
    assert targets(res, 'L3.match_key') == ['C-roles'] and '変わりうる値' in p2(res, 'L3.match_key')[0]['message']


def test_l3_match_key_without_row(tmp_path):
    """D11: the key has no registry row (emp_no)."""
    def change(d):
        row(d, 'claims', 'C-roles').setdefault('enforced_at', []).append(
            {'service': 'saas-api', 'check': '社員番号で引く', 'against': ['data_layer'], 'key': 'C-emp-no'})
    res = lint(tmp_path, EX_A, change)
    assert targets(res, 'L3.match_key') == ['C-roles'] and '台帳に無い' in p2(res, 'L3.match_key')[0]['message']


def test_l3_match_key_display_value_lookup(tmp_path):
    """C08 written as a row: preferred_username (display) used to look up the stored data."""
    def change(d):
        c = row(d, 'claims', 'C-email')
        c['enforced_at'] = [{'service': 'saas-api', 'check': 'メールで利用者を引く', 'against': ['data_layer']}]
    res = lint(tmp_path, EX_A, change)
    assert targets(res, 'L3.match_key') == ['C-email']


def test_l3_tenant_from_mutable_value(tmp_path):
    """p06-flow-multitenant-saas.R1 (B08): the tenant is decided from the e-mail domain."""
    def change(d):
        h = row(d, 'hops', 'H4')
        h['added_claims'] = [{'claim': 'C-tenant-id', 'source': 'upstream_claims', 'from': ['C-email'],
                              'reason': 'メールのドメインからテナントを決める'}]
    res = lint(tmp_path, EX_B, change)
    assert targets(res, 'L3.match_key') == ['hop H4']


def test_l3_tenant_binding_mutable(tmp_path):
    def change(d):
        row(d, 'token_types', 'AT')['tenant_binding']['claim'] = 'C-email'
    res = lint(tmp_path, EX_A, change)
    assert 'token_type AT' in targets(res, 'L3.match_key')


def test_l3_match_key_pass(tmp_path):
    def change(d):
        row(d, 'claims', 'C-roles').setdefault('enforced_at', []).append(
            {'service': 'saas-api', 'check': '利用者のロールを台帳で引く', 'against': ['data_layer'], 'key': 'C-user-id'})
    assert not p2(lint(tmp_path, EX_A, change), 'L3.match_key')


# ------------------------------------------------------------------ L4: only the organization's issuers write claims
def test_l4_writer_ref_service_writes(tmp_path):
    """p04-single-issuer.R1, p06-flow-multitenant-saas.R4: a service (not an issuer) writes the tenant."""
    def change(d):
        row(d, 'claims', 'C-tenant-id')['authoritative_writer'][0]['writer_ref'] = 'saas-api'
    res = lint(tmp_path, EX_A, change)
    assert targets(res, 'L4.writer_ref') == ['C-tenant-id'] and 'saas-api' in p2(res, 'L4.writer_ref')[0]['message']


def test_l4_writer_ref_modifier(tmp_path):
    def change(d):
        row(d, 'claims', 'C-tenant-id')['modifiers'] = [{'stage': '④', 'writer': 'orders のミドルウェア', 'writer_ref': 'orders', 'action': '上書き'}]
    res = lint(tmp_path, EX_B, change)
    assert targets(res, 'L4.writer_ref') == ['C-tenant-id']


def test_l4_writer_ref_missing(tmp_path):
    res = lint(tmp_path, EX_A, lambda d: row(d, 'claims', 'C-v')['authoritative_writer'][0].pop('writer_ref'))
    assert targets(res, 'L4.writer_ref') == ['C-v']


def test_l4_writer_ref_pass():
    assert not p2(core.run(EX_B, today=TODAY), 'L4.writer_ref')


# ------------------------------------------------------------------ L43: Txn-Token transport and contents
def test_l43_hop_transport(tmp_path):
    """p06-transaction-tokens.R2 (B03): the Txn-Token in the Authorization header on one hop."""
    res = lint(tmp_path, EX_B, lambda d: row(d, 'hops', 'H9').update(transport='authorization_bearer'))
    assert targets(res, 'L43.hop_transport') == ['hop H9']
    res = lint(tmp_path, EX_B, lambda d: row(d, 'hops', 'H9').update(transport='txn_token_header'), 'ok')
    assert not p2(res, 'L43.hop_transport')


def _embedded(tid):
    def change(d):
        c = copy.deepcopy(row(d, 'claims', 'C-txn'))
        c.update(id='C-subject-token', name='subject_token', embedded_token=tid, usage='protocol')
        d['claims']['claims'].append(c)
    return change


def test_l43_embedded_access_token(tmp_path):
    """p06-transaction-tokens.R2: the external access token inside the Txn-Token (§13.4)."""
    res = lint(tmp_path, EX_B, _embedded('KC_AT'))
    assert targets(res, 'L43.embedded') == ['C-subject-token']


def test_l43_embedded_pass(tmp_path):
    res = lint(tmp_path, EX_B, _embedded('IDT'))
    assert not p2(res, 'L43.embedded')


# ------------------------------------------------------------------ L17: one validator, one kind
def test_l17_accepts_mixed(tmp_path):
    """p06-return-results.R2, p06-transaction-tokens.R2 (B03): one validator takes the AT and the Txn-Token."""
    res = lint(tmp_path, EX_B, lambda d: row(d, 'hops', 'H9')['validates'].update(accepts=['TXN', 'INT_AT']))
    assert targets(res, 'L17.accepts') == ['hop H9'] and '種類の違うトークン' in p2(res, 'L17.accepts')[0]['message']


def test_l17_accepts_missing(tmp_path):
    res = lint(tmp_path, EX_B, lambda d: row(d, 'hops', 'H9')['validates'].pop('accepts'))
    assert targets(res, 'L17.accepts') == ['hop H9'] and pass2.NEW_COLUMN in p2(res, 'L17.accepts')[0]['message']


def test_l17_accepts_pass():
    assert not p2(core.run(EX_B, today=TODAY), 'L17.accepts')


# ------------------------------------------------------------------ L8: while the issuer is down
def _fallback(token_type):
    def change(d):
        row(d, 'token_types', 'TXN')['on_issuer_unavailable'] = {'action': 'fallback', 'fallback_hops': ['H90']}
        h = copy.deepcopy(row(d, 'hops', 'H10'))
        h.update(id='H90', token_type=token_type, upstream=None, note='TTS が止まったときの縮退の経路')
        h.pop('upstream')
        if token_type is None:
            h['forwarded_headers'] = [{'name': 'X-User-Id', 'claim': 'C-user-id', 'strip_inbound': True, 'written_only_by': 'orders'}]
        d['hops']['hops'].append(h)
    return change


def test_l8_issuer_down_unsigned_fallback(tmp_path):
    """p06-header-forwarding.R1, p06-flow-checklist.R8 (B16): while the TTS is down, identity travels in headers."""
    res = lint(tmp_path, EX_B, _fallback(None))
    f = p2(res, 'L8.issuer_down')
    assert [x['target'] for x in f] == ['hop H90'] and 'C-user-id' in f[0]['message']


def test_l8_issuer_down_missing(tmp_path):
    res = lint(tmp_path, EX_B, lambda d: row(d, 'token_types', 'TXN').pop('on_issuer_unavailable'))
    assert targets(res, 'L8.issuer_down') == ['token_type TXN']


def test_l8_issuer_down_pass(tmp_path):
    res = lint(tmp_path, EX_B, _fallback('TXN'))
    assert not p2(res, 'L8.issuer_down')
    assert not p2(core.run(EX_B, today=TODAY), 'L8.issuer_down')


# ------------------------------------------------------------------ L6: trace context
def _trace(cid):
    def change(d):
        row(d, 'claims', cid).setdefault('integrity_until', []).append(
            {'place': 'trace', 'target': 'tracestate の組織のメンバー', 'trust_boundary': 'トレースの基盤（外部のベンダーに送る）'})
    return change


def test_l6_trace_personal(tmp_path):
    """p06-audit-trail.R5: the user ID in tracestate (W3C Trace Context §6.2)."""
    assert targets(lint(tmp_path, EX_B, _trace('C-user-id')), 'L6.trace') == ['C-user-id']


def test_l6_trace_pass(tmp_path):
    assert not p2(lint(tmp_path, EX_B, _trace('C-txn')), 'L6.trace')


def test_l18_by_consumer():
    """p11-audit-metrics.R2: example B's deprecated employee_id is read by gateway and payroll."""
    got = {f['target']: f['message'] for f in p2(core.run(EX_B, today=TODAY), 'L18.by_consumer', 'info')}
    assert set(got) == {'consumer gateway', 'consumer payroll'} and 'C-employee-id' in got['consumer payroll']
    assert not p2(core.run(EX_A, today=TODAY), 'L18.by_consumer', 'info')


# ------------------------------------------------------------------ drift D15: a user-editable attribute decides access
def _export():
    with open(os.path.join(KC, 'scenario-a-t1.export.json'), encoding='utf-8') as f:
        return json.load(f)


def _attr_mapper(exp, attr):
    """Scenario A's roles claim written from a user attribute instead of the realm roles (A13 of the calibration set)."""
    web = next(c for c in exp['clients'] if c['clientId'] == 'saas-web')
    m = next(m for m in web['protocolMappers'] if (m.get('config') or {}).get('claim.name', '').endswith('roles'))
    m['protocolMapper'] = 'oidc-usermodel-attribute-mapper'
    m['config']['user.attribute'] = attr
    return exp


def _profile(exp, attrs, policy=None):
    cfg = {'attributes': [{'name': n, 'permissions': {'view': ['admin', 'user'], 'edit': e}} for n, e in attrs.items()]}
    if policy:
        cfg['unmanagedAttributePolicy'] = policy
    exp.setdefault('components', {})['org.keycloak.userprofile.UserProfileProvider'] = [
        {'providerId': 'declarative-user-profile', 'subComponents': {}, 'config': {'kc.user.profile.config': [json.dumps(cfg)]}}]
    return exp


def d15(exp):
    res = drift.run(EX_A, keycloak.normalize(exp))
    return sorted(f['target'] for f in res['findings'] if f['rule'] == 'D15')


def test_d15_user_editable_attribute():
    """p04-split-by-writer.R3, p07-data-layer-checklist.R4 (A13): the user can edit the attribute that becomes roles."""
    assert d15(_profile(_attr_mapper(_export(), 'refund_limit'), {'refund_limit': ['admin', 'user']})) == [f'saas-web:AT:{NS}.roles']


def test_d15_unmanaged_enabled():
    assert d15(_profile(_attr_mapper(_export(), 'refund_limit'), {}, 'ENABLED')) == [f'saas-web:AT:{NS}.roles']


def test_d15_admin_only_and_default_pass():
    assert d15(_profile(_attr_mapper(_export(), 'refund_limit'), {'refund_limit': ['admin']})) == []
    assert d15(_profile(_attr_mapper(_export(), 'refund_limit'), {}, 'ADMIN_EDIT')) == []
    assert d15(_attr_mapper(_export(), 'refund_limit')) == []  # no user profile component: Keycloak's default, not decided
    assert d15(_export()) == []


def test_user_profile_is_imported_only_when_present():
    assert 'user_profile' not in keycloak.normalize(_export())['realm']
    up = keycloak.normalize(_profile(_export(), {'dept': ['admin']}, 'ENABLED'))['realm']['user_profile']
    assert up == {'unmanaged_attribute_policy': 'ENABLED', 'attributes': {'dept': {'view': ['admin', 'user'], 'edit': ['admin']}}}


# ------------------------------------------------------------------ L21.sequence: the diagram names inventory tokens (#4)
def _edit_doc(tmp_path, old, new, count=1):
    d = tmp_path / 'design'
    shutil.copytree(EX_B, d)
    p = d / 'design.md'
    text = p.read_text(encoding='utf-8')
    assert text.count(old) >= count
    p.write_text(text.replace(old, new, count), encoding='utf-8')
    return core.run(str(d), today=TODAY)


def test_l21_sequence_reads_every_arrow_of_scenario_b():
    res = core.run(EX_B, today=TODAY)
    assert res['checked'].get('L21.sequence') == 25 and not p2(res, 'L21.sequence')  # 23 + the 【DPOP】【CLIENTASSERTION】 of the exchange arrow (retro-pr44)


def test_l21_sequence_token_not_in_the_inventory(tmp_path):
    res = _edit_doc(tmp_path, '【TXN】をそのまま渡す', '【TXN_LEDGER】をそのまま渡す')
    found = p2(res, 'L21.sequence')
    assert len(found) == 1 and found[0]['target'].startswith('design.md:') and '【TXN_LEDGER】' in found[0]['message']


def test_l21_sequence_rejected_token(tmp_path):
    res = _edit_doc(tmp_path, '【TXN】をそのまま渡す', '【JARM】をそのまま渡す')
    assert [f['message'] for f in p2(res, 'L21.sequence')] == ['シーケンス図の【JARM】は、目録で却下の種別']


def test_l21_sequence_reads_sequence_diagrams_only():
    text = ('```mermaid\nflowchart LR\n  A[【NOPE】] --> B\n```\n\n```mermaid\n%% note\nsequenceDiagram\n  A->>B: 【AT】\n'
            '  %% 【COMMENTED】\n  B-->>A: 【目録の ID】\n```\n')
    assert pass2.sequence_refs(text) == [(9, 'AT'), (11, '目録の ID')]
    assert pass2.sequence_refs(text.replace('\n', '\r\n')) == [(9, 'AT'), (11, '目録の ID')]


def test_l21_sequence_skips_the_template_placeholder():
    """Pilot C (Lite) left the example arrows of 00_core.md 7. as they are: not a token of the design."""
    res = core.run(PILOT_C, today=TODAY)
    assert not res['checked'].get('L21.sequence') and not p2(res, 'L21.sequence')
