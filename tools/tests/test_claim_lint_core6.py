# -*- coding: utf-8 -*-
"""Tests of the parts added for the core requirements of #6 (research/template-design/core-6-rules.md). Every part has a
fail fixture (the counterexample of research/template-design/trace-6.md: a seeded error of the #12 calibration sets where
there is one, otherwise the worked example changed in one place) and a pass fixture (the clean design). All parts are warn.

The false-positive measurement of core-6-rules.md is repeated here: no part reports anything on the worked examples A and
B, the pilot records B and C, or the four control designs of the calibration sets."""
import copy
import datetime
import os
import shutil
import subprocess
import sys

import pytest
import yaml

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from claim_lint import core, diff  # noqa: E402
import calibration_check  # noqa: E402

EX_A = os.path.join(ROOT, 'templates', 'examples', 'scenario-a')
EX_B = os.path.join(ROOT, 'templates', 'examples', 'scenario-b')
FILES = ('claims', 'token_types', 'catalog_answers', 'hops')
TODAY = datetime.date(2026, 12, 19)
CORE6 = {'L16': ('読まない', 'ホップの max_lifetime', 'upstream を書かず'), 'L27': ('組織の内部のトークン',),
         'L1a': ('意味の足りる登録名',), 'L3': ('アプリごとの値',), 'L4': ('サービスはトークンを再発行せず',),
         'L5': ('リフレッシュで計算し直さない',), 'L6': ('組織の名前空間',), 'L31': ('組織の名前空間',),
         'L15': ('ログアウトで失効させる手段',)}


def core6(res):
    """The findings of the core-6 parts (all warn) in a lint result."""
    return [f for f in res['findings'] if f['severity'] == 'warn' and any(k in f['message'] for k in CORE6.get(f['rule'], ()))]


def docs_of(d):
    return {k: core.load_yaml(os.path.join(d, k + '.yaml')) for k in FILES}


def lint(tmp_path, src, change=None):
    d = tmp_path / 'design'
    shutil.copytree(src, d)
    if change:
        docs = docs_of(str(d))
        change(docs)
        for k, v in docs.items():
            with open(d / (k + '.yaml'), 'w', encoding='utf-8') as f:
                yaml.safe_dump(v, f, allow_unicode=True, sort_keys=False)
    return core.run(str(d), today=TODAY)


def row(docs, part, rid):
    key = {'claims': 'claims', 'token_types': 'token_types', 'hops': 'hops'}[part]
    return next(r for r in docs[part][key] if r['id'] == rid)


@pytest.fixture(scope='module')
def calib(tmp_path_factory):
    """The calibration designs as claim_lint sees them (materialized: plain names, no marker)."""
    base = tmp_path_factory.mktemp('calib')
    out = {}
    for d in ('seeded-a', 'seeded-b', 'seeded-d', 'control-a', 'control-b', 'control-c', 'control-d'):
        calibration_check.materialize(d, str(base / d))
        out[d] = core.run(str(base / d), today=TODAY)
    return out


def hits(res, rule, target, text):
    return [f for f in core6(res) if f['rule'] == rule and f['target'] == target and text in f['message']]


# ------------------------------------------------------------------ no false positive on the correct designs
@pytest.mark.parametrize('path', [EX_A, EX_B, os.path.join(ROOT, 'research', 'pilot', 'scenario-b'),
                                  os.path.join(ROOT, 'research', 'pilot', 'scenario-c')])
def test_no_core6_finding_on_examples_and_pilots(path):
    res = core.run(path, today=TODAY)
    assert not core6(res), core6(res)


@pytest.mark.parametrize('design', ['control-a', 'control-b', 'control-c', 'control-d'])
def test_no_core6_finding_on_controls(calib, design):
    assert not core6(calib[design]), core6(calib[design])


# ------------------------------------------------------------------ L16 (3): hop lifetime, no upstream, per receiver
def test_l16_hop_lifetime_d15(calib):
    # D15: H30 declares 300 s although it carries PAY_MSG_CTX (3600 s), hiding the longer lifetime from the upstream comparison
    assert hits(calib['seeded-d'], 'L16', 'hop H30', '後のホップ H20 の寿命（3600 秒）')
    # B14: PARTNER_AT of 86400 s passed on by hops that declare 600 s
    assert hits(calib['seeded-b'], 'L16', 'hop H3', '運ぶ PARTNER_AT の max_lifetime（86400 秒）')


def test_l16_minted_shorter_than_type_passes(tmp_path):
    # an exchange may mint a token shorter than the type's maximum (test_claim_lint_semantic.test_l16_narrowing_exchange_pass)
    def f(d):
        d['hops']['hops'].append({'id': 'H4', 'from': 'saas-api', 'to': 'orders', 'kind': 'exchange', 'upstream': 'H2', 'token_type': 'AT',
                                  'aud': ['saas-api'], 'scope': ['openid'], 'max_lifetime': 120, 'custom_claims': ['C-tenant-id'],
                                  'exchanger': 'Keycloak', 'validates': {'mode': 'local', 'checks': ['署名']}})
    assert not [x for x in core6(lint(tmp_path, EX_A, f)) if x['target'] == 'hop H4']


def test_l16_no_upstream_b11_d12(calib):
    # B11: shipment-svc calls billing-svc with its own SVC_AT; D12: assessment-svc calls document-svc with mTLS only
    assert hits(calib['seeded-b'], 'L16', 'hop H10', 'upstream を書かず別の種別 SVC_AT')
    assert hits(calib['seeded-d'], 'L16', 'hop H19', 'upstream を書かずトークンなし')


def test_l16_receivers_a09(calib):
    # A09: STAFF_AT (with groups, read by agent-sts and refund-tool) goes straight to the tools on the fallback path
    assert hits(calib['seeded-a'], 'L16', 'hop H12', '読まない')
    assert hits(calib['seeded-a'], 'L16', 'hop H13', '読まない')


def test_l16_receivers_example(tmp_path):
    def f(d):
        row(d, 'claims', 'C-roles')['consumers'] = ['reporting-svc']
    assert [x for x in core6(lint(tmp_path, EX_A, f)) if x['target'] == 'hop H2' and '読まない saas-api' in x['message']]


# ------------------------------------------------------------------ L27: internal tokens declare required_claims
def test_l27_internal_token_without_required_claims(tmp_path):
    def f(d):
        row(d, 'token_types', 'INT_AT').pop('required_claims')
    res = lint(tmp_path, EX_B, f)
    assert hits(res, 'L27', 'token_type INT_AT', 'required_claims がない')


# ------------------------------------------------------------------ L5: not recomputed on refresh
def test_l5_value_not_recomputed_on_refresh(tmp_path):
    def f(d):
        row(d, 'claims', 'C-roles')['recompute_trigger'] = ['login']
    res = lint(tmp_path, EX_A, f)
    assert hits(res, 'L5', 'C-roles', 'RT の寿命（36000 秒）')


def test_l5_value_recomputed_on_refresh_passes():
    assert not [x for x in core6(core.run(EX_A, today=TODAY)) if x['rule'] == 'L5']


# ------------------------------------------------------------------ L15: logout revokes the RT of a public client
def test_l15_public_rt_without_logout(tmp_path):
    def f(d):
        d['token_types']['issuance_profile']['client_type']['value'] = 'public'
        row(d, 'token_types', 'RT')['revocation'] = [{'method': 'exp_only', 'delay_seconds': None}]
    assert hits(lint(tmp_path, EX_A, f), 'L15', 'token_type RT', 'ログアウトで失効させる手段')


def test_l15_public_rt_with_logout_passes(tmp_path):
    def f(d):
        d['token_types']['issuance_profile']['client_type']['value'] = 'public'
    assert not [x for x in core6(lint(tmp_path, EX_A, f)) if x['rule'] == 'L15']


# ------------------------------------------------------------------ L1a: aliases of act and authorization_details
@pytest.mark.parametrize('name', ['actor', 'on_behalf_of', 'authz_details', 'rar'])
def test_l1a_alias_of_registered_name(tmp_path, name):
    def f(d):
        row(d, 'claims', 'C-v')['name'] = name
    res = lint(tmp_path, EX_A, f)
    assert hits(res, 'L1a', 'C-v', f'{name} という名前')


# ------------------------------------------------------------------ L6 / L31: contents of the organization's namespace
def test_namespace_contact_data_a15(calib):
    # A15: the customer's mail address and phone number in every tool token, under the organization's namespace
    assert hits(calib['seeded-a'], 'L6', 'C-customer-contact', '組織の名前空間')


def test_namespace_self_edited_value(tmp_path):
    def f(d):
        row(d, 'claims', 'C-v')['provenance'] = '本人が編集できる値'
    assert hits(lint(tmp_path, EX_A, f), 'L31', 'C-v', 'provenance')


# ------------------------------------------------------------------ L4: only the organization's issuers mint tokens
def test_l4_service_reissues(tmp_path):
    def f(d):
        row(d, 'hops', 'H4')['exchanger'] = 'orders'
    assert hits(lint(tmp_path, EX_B, f), 'L4', 'hop H4', '組織の発行者')


# ------------------------------------------------------------------ L3: pairwise identifiers for external recipients
def test_l3_identifier_to_external_recipient(tmp_path):
    def f(d):
        row(d, 'claims', 'C-user-id')['recipients_external'] = [{'recipient': 'partner-crm', 'purpose': '顧客の照合'}]
    assert hits(lint(tmp_path, EX_A, f), 'L3', 'C-user-id', 'アプリごとの値')


def test_l3_pairwise_identifier_to_external_recipient_passes(tmp_path):
    def f(d):
        c = row(d, 'claims', 'C-user-id')
        c['recipients_external'] = [{'recipient': 'partner-crm', 'purpose': '顧客の照合'}]
        c['identifier_properties']['pairwise'] = True
    assert not [x for x in core6(lint(tmp_path, EX_A, f)) if x['rule'] == 'L3']


# ------------------------------------------------------------------ L10: weakening a required check (diff)
def _git(cwd, *args):
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.com', *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    d = tmp_path / 'repo' / 'design'
    d.mkdir(parents=True)
    for n in ('claims.yaml', 'token_types.yaml'):
        shutil.copy(os.path.join(EX_A, n), d / n)
    _git(tmp_path / 'repo', 'init', '-q')
    _git(tmp_path / 'repo', 'add', '.')
    _git(tmp_path / 'repo', 'commit', '-q', '-m', 'base')
    return d


def _edit(path, fn):
    doc = core.load_yaml(str(path))
    fn(doc)
    with open(path, 'w', encoding='utf-8') as f:
        yaml.safe_dump(doc, f, allow_unicode=True, sort_keys=False)


def _weak(res):
    return [f for f in res['findings'] if f['rule'] == 'L10' and f['severity'] == 'warn' and '外す' in f['message']]


def test_l10_weakening_unchanged_passes(repo):
    assert not _weak(diff.run(str(repo), 'HEAD'))


def test_l10_on_missing_no_longer_reject(repo):
    _edit(repo / 'claims.yaml', lambda d: next(c for c in d['claims'] if c['id'] == 'C-tenant-id').update(on_missing='既定値'))
    assert [f for f in _weak(diff.run(str(repo), 'HEAD')) if f['target'] == 'C-tenant-id']


def test_l10_required_claim_removed(repo):
    def f(d):
        t = next(t for t in d['token_types'] if t['id'] == 'AT')
        t['required_claims'] = [n for n in t['required_claims'] if n != 'aud']
    _edit(repo / 'token_types.yaml', f)
    w = _weak(diff.run(str(repo), 'HEAD'))
    assert [x for x in w if x['target'] == 'token_type AT' and 'aud' in x['message']]
