# -*- coding: utf-8 -*-
"""Tests of core pass 3 (research/template-design/core-pass3.md): the last three core requirements of the trace. Each check
has a fail case (the counterexample) and a pass case (the correct design):

  R18   an IdP that issues custom claims names who can change its issuance configuration: idp[].config_writers with roles
        and codeowners_path, and no role that is everyone (p11-ownership.R3)
  R19   a custom claim named like a reserved name of the IdP is reported with what the IdP does on the collision, from
        idp_reserved_collision of templates/catalog/issue_events.yaml (p02-check-before-creating.R6)
  catalogue  idp_reserved_collision: Keycloak per name, as recorded from Keycloak 26.8.0 on 2026-12-21
        (tools/tests/fixtures/claim_lint/keycloak/mapper-*.json); Okta, Entra and Cognito unknown; catalog_check checks the
        shape (nothing here runs Keycloak)
  R1    slide 61's gate: the answers are required on the rows put on the token only, so a row whose answers are missing
        cannot be put on the token (p04-design-checklist.R13)
"""
import copy
import datetime
import json
import os
import re
import shutil
import sys

import pytest
import yaml

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
from claim_lint import core, registry_rules  # noqa: E402
import catalog_check as cc  # noqa: E402

FILES = ('claims', 'token_types', 'catalog_answers', 'hops')
TODAY = datetime.date(2026, 12, 21)
CATALOG = os.path.join(ROOT, 'templates', 'catalog')
EX = {s: os.path.join(ROOT, 'templates', 'examples', 'scenario-' + s) for s in ('a', 'b')}
_BASE = {s: {k: core.load_yaml(os.path.join(d, k + '.yaml')) for k in FILES} for s, d in EX.items()}
KC_FIX = os.path.join(ROOT, 'tools', 'tests', 'fixtures', 'claim_lint', 'keycloak')


def docs(s='a'):
    return copy.deepcopy(_BASE[s])


def reg(d, rule, s='a'):
    """The findings of one rule of registry_rules on the documents (in memory), and the opportunities it counted."""
    fs, checked = registry_rules.run(d, 'full', EX[s], ROOT, CATALOG, TODAY)
    return [f for f in fs if f['rule'] == rule], checked.get(rule, 0)


def claim(d, cid):
    return next(c for c in d['claims']['claims'] if c['id'] == cid)


def lint(tmp_path, s, d):
    out = tmp_path / ('design-' + s)
    out.mkdir(parents=True, exist_ok=True)
    for k, v in d.items():
        with open(out / (k + '.yaml'), 'w', encoding='utf-8') as f:
            yaml.safe_dump(v, f, allow_unicode=True, sort_keys=False)
    for n in os.listdir(EX[s]):
        if n.startswith('claim_request_'):
            shutil.copy(os.path.join(EX[s], n), out / n)
    return core.run(str(out), today=TODAY)


# ------------------------------------------------------------------ R18: who can change the issuance configuration
@pytest.mark.parametrize('s', ('a', 'b'))
def test_r18_examples_name_the_config_writers(s):
    got, n = reg(docs(s), 'R18', s)
    assert got == [] and n == 1


def test_r18_fails_without_config_writers():
    d = docs('a')
    del d['catalog_answers']['idp']['config_writers']
    got, _ = reg(d, 'R18')
    assert len(got) == 1 and got[0]['severity'] == 'warn' and got[0]['target'] == 'idp'
    assert 'config_writers' in got[0]['message'] and 'slide:p11-ownership' in got[0]['message']


@pytest.mark.parametrize('key', ('roles', 'codeowners_path'))
def test_r18_fails_when_roles_or_the_codeowners_path_is_empty(key):
    d = docs('b')
    d['catalog_answers']['idp']['config_writers'][key] = [] if key == 'roles' else ''
    got, _ = reg(d, 'R18', 'b')
    assert len(got) == 1 and key in got[0]['message']


@pytest.mark.parametrize('who', ('*', 'All', '全員'))
def test_r18_fails_when_everyone_can_change_it(who):
    d = docs('a')
    d['catalog_answers']['idp']['config_writers']['roles'].append(who)
    got, _ = reg(d, 'R18')
    assert len(got) == 1 and '誰でも' in got[0]['message']


def test_r18_reads_the_whole_value_not_the_text():
    """A role whose words merely mention everyone (all-hands review of the IdP team) is not parsed: no finding."""
    d = docs('a')
    d['catalog_answers']['idp']['config_writers']['roles'] = ['IdP 運用チーム（全員ではなく、当番の 2 名）', 'all-idp-admins']
    assert reg(d, 'R18')[0] == []


def test_r18_not_asked_of_an_idp_without_custom_claims():
    d = docs('a')
    del d['catalog_answers']['idp']['config_writers']
    for c in d['claims']['claims']:
        if c.get('namespace'):
            c['decision'] = '却下'
    got, n = reg(d, 'R18')
    assert got == [] and n == 0


def test_r18_per_idp_of_a_list():
    d = docs('b')
    block = d['catalog_answers']['idp']
    d['catalog_answers']['idp'] = [dict(block, token_types=['KC_AT', 'AGENT_AT', 'TASK_AT'])]
    assert reg(d, 'R18', 'b')[0] == []
    del d['catalog_answers']['idp'][0]['config_writers']
    got, _ = reg(d, 'R18', 'b')
    assert [f['target'] for f in got] == ['idp[keycloak]']


def test_config_writers_is_in_the_schema_with_bounded_arrays():
    schema = json.load(open(os.path.join(ROOT, 'templates', 'registry', 'catalog_answers.schema.json'), encoding='utf-8'))
    cw = schema['$defs']['idp']['properties']['config_writers']
    assert 'req:p11-ownership.R3' in cw['$comment']
    for k in ('roles', 'codeowners'):
        assert cw['properties'][k]['maxItems'] == 20
    assert cw['additionalProperties'] is False


# ------------------------------------------------------------------ R19: a custom claim named like a reserved name
@pytest.mark.parametrize('s', ('a', 'b'))
def test_r19_examples_do_not_collide(s):
    got, n = reg(docs(s), 'R19', s)
    assert got == [] and n >= 4


@pytest.mark.parametrize('name, word', (('azp', '上書き'), ('aud', '上書き'), ('jti', '捨てられ'), ('scope', '捨てられ'),
                                        ('iss.sub', '捨てられ')))
def test_r19_reports_a_collision_with_the_measured_behaviour(name, word):
    d = docs('a')
    c = claim(d, 'C-user-id')
    c['namespace'], c['name'] = None, name
    got, _ = reg(d, 'R19')
    assert [f['target'] for f in got] == ['C-user-id']
    assert word in got[0]['message'] and '実測' in got[0]['message'] and '26.8.0' in got[0]['message']


def test_r19_reports_a_name_below_a_reserved_name_by_path():
    d = docs('a')
    c = claim(d, 'C-user-id')
    c['namespace'], c['name'], c['path'] = None, 'tenant', ['iss', 'tenant']
    got, _ = reg(d, 'R19')
    assert [f['target'] for f in got] == ['C-user-id']


def test_r19_says_when_the_behaviour_is_read_in_the_source_only():
    d = docs('a')
    c = claim(d, 'C-user-id')
    c['namespace'], c['name'] = None, 'nonce'
    got, _ = reg(d, 'R19')
    assert got and 'ソースの読み' in got[0]['message']


def test_r19_leaves_registered_and_idp_rows_and_namespaced_names():
    d = docs('a')
    claim(d, 'C-user-id')['name'] = 'sub'  # https://claims.example.com/sub: in the organization's namespace
    assert reg(d, 'R19')[0] == []
    d = docs('a')
    claim(d, 'C-sub')['decision'] = '採用'  # sub with registered_ref: the registered claim used as registered
    assert reg(d, 'R19')[0] == []


def test_r19_not_run_for_an_idp_without_a_per_name_record():
    """Auth0 (documented: the custom claim is dropped) and Cognito are compared by L34; Okta and Entra are unknown."""
    for idp in ('auth0', 'okta', 'entra', 'cognito'):
        d = docs('a')
        d['catalog_answers']['idp']['name'] = idp
        c = claim(d, 'C-user-id')
        c['namespace'], c['name'] = None, 'azp'
        got, n = reg(d, 'R19')
        assert got == [] and n == 0, idp


def test_frozen_pilots_do_not_run_r18_r19():
    frozen = core.load_yaml(os.path.join(TOOLS, 'claim_lint', 'frozen_designs.yaml'))
    for e in frozen['designs']:
        assert {'R18', 'R19'} <= set(e['rules_not_run']), e['path']
        res = core.run(os.path.join(ROOT, *e['path'].split('/')), today=TODAY)
        assert not [f for f in res['findings'] if f['rule'] in ('R18', 'R19') and f['severity'] != 'info'], e['path']


# ------------------------------------------------------------------ catalogue: idp_reserved_collision
def _section():
    d, findings = cc.load()
    assert findings == []
    return d, d['issue_events']['idp_reserved_collision']


def _kc(name):
    rec = json.load(open(os.path.join(KC_FIX, name), encoding='utf-8'))
    return rec, (json.loads(rec['payload_json']) if 'payload_json' in rec else None)


def test_catalogue_keycloak_matches_the_recorded_tokens():
    """Every name the catalogue marks measured behaves so in the tokens recorded from Keycloak 26.8.0 (2026-12-21):
    overwritten names carry the mapper's value; ignored names keep Keycloak's value and are named in the warning log."""
    _, sec = _section()
    kc = sec['keycloak']
    assert kc['version'] == '26.8.0' and kc['result'] == 'by_name'
    probe, _ = _kc('mapper-probe.json')
    sent = probe['setup']['reserved']
    logged = {re.search(r"Claim '([^']+)' is non-modifiable", l).group(1) for l in probe['server_log'] if 'non-modifiable' in l}
    measured = {n: v['result'] for n, v in kc['names'].items() if v['basis'] == 'measured'}
    assert set(measured) == {n for n in sent if n not in ('plan', 'iss.sub')}  # every name the probe sent, nothing more
    for rec in ('mapper-reserved.at.json', 'mapper-reserved.idt.json'):
        _, tok = _kc(rec)
        for n, result in measured.items():
            v = tok.get(n)
            v = v[0] if isinstance(v, list) else v  # AT aud: the mapper's value, then account from the audience mapper
            assert (v == sent[n]) == (result == 'overwritten'), (rec, n)
        assert not any('mapper-iss-sub' in json.dumps(v) for v in tok.values())  # nested: ignored
    assert {n for n, r in measured.items() if r == 'ignored'} == logged
    assert kc['nested'] == {'result': 'ignored', 'basis': 'measured'}
    assert any('mapper-reserved.at.json' in r['id'] for r in kc['source_refs'])


def test_catalogue_does_not_guess_unmeasured_idps():
    _, sec = _section()
    for idp in ('okta', 'entra', 'cognito'):
        assert sec[idp]['result'] == 'unknown' and 'names' not in sec[idp] and 'basis' not in sec[idp], idp
        assert '実測していない' in sec[idp]['note'], idp
    assert sec['auth0']['basis'] == 'documented' and 'create-custom-claims' in sec['auth0']['source_refs'][0]['url']
    assert 'req:p02-check-before-creating.R6' in sec['_trace']


@pytest.mark.parametrize('broken, text', (
    (lambda s: s.pop('okta'), 'result'),
    (lambda s: s['okta'].update(names={'iss': {'result': 'ignored', 'basis': 'measured'}}), 'unknown に names'),
    (lambda s: s['auth0'].pop('source_refs'), '出どころ'),
    (lambda s: s['keycloak']['names'].update(iss={'result': 'fails', 'basis': 'measured'}), '名前ごとの result'),
    (lambda s: s['keycloak']['names'].update(iss={'result': 'ignored', 'basis': 'guess'}), '名前ごとの result'),
))
def test_catalog_check_rejects_a_broken_collision_record(broken, text):
    d, _ = _section()
    bad = copy.deepcopy(d)
    broken(bad['issue_events']['idp_reserved_collision'])
    msgs = [f['message'] for f in cc.run(docs=bad)['findings'] if f['severity'] == 'error']
    assert any(text in m for m in msgs), msgs


def test_catalog_check_requires_the_section():
    d, _ = _section()
    bad = copy.deepcopy(d)
    del bad['issue_events']['idp_reserved_collision']
    assert any('idp_reserved_collision' in f['message'] for f in cc.run(docs=bad)['findings'] if f['severity'] == 'error')


# ------------------------------------------------------------------ R1: slide 61's gate (p04-design-checklist.R13)
def test_r1_a_row_put_on_the_token_without_an_answer_fails(tmp_path):
    d = docs('a')
    del claim(d, 'C-user-id')['volatility']  # 「載せるか」: unanswered
    res = lint(tmp_path, 'a', d)
    assert [f for f in res['findings'] if f['rule'] == 'R1' and f['target'] == 'C-user-id' and f['severity'] == 'error']


def test_r1_the_same_row_not_put_on_the_token_passes(tmp_path):
    d = docs('a')
    c = claim(d, 'C-v')
    del c['volatility']
    c['decision'], c['rejection_kind'] = '却下', '不要'
    c.setdefault('assumption', '構造の版を使う受け手がいない前提で、まだ載せない')
    c.setdefault('revisit_trigger', '受け手が構造の版を読むようになったとき')
    res = lint(tmp_path, 'a', d)
    assert not [f for f in res['findings'] if f['rule'] == 'R1' and f['target'] == 'C-v']


def test_the_gate_is_written_where_r13_points():
    readme = open(os.path.join(ROOT, 'templates', 'registry', 'README.md'), encoding='utf-8').read()
    part = readme[readme.index('<a id="slide-61-map"></a>'):readme.index('<a id="lifetime-layers"></a>')]
    assert 'req:p04-design-checklist.R13' in part and '1 つでも答えられない項目があれば載せない' in part
    rules = open(os.path.join(TOOLS, 'claim_lint', 'RULES.md'), encoding='utf-8').read()
    r1 = next(l for l in rules.splitlines() if l.startswith('| R1 |'))
    assert 'req:p04-design-checklist.R13' in r1
