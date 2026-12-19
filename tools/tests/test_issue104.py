# -*- coding: utf-8 -*-
"""#104: the schema of catalog_answers.yaml, the two rows added to the subject-state matrix (logout, delegation-revoked)
with the grace of one minor version, propagation_delay: unbounded (L5), and the per-IdP client_auth list (L75)."""
import copy
import glob
import json
import os
import shutil
import sys

import jsonschema
import pytest
import yaml

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import catalog_check  # noqa: E402
import new_design  # noqa: E402
from claim_lint import core  # noqa: E402

EXAMPLE = os.path.join(ROOT, 'templates', 'examples', 'scenario-a')
SCHEMA = os.path.join(ROOT, 'templates', 'registry', 'catalog_answers.schema.json')
NEW = ['subject-states/delegation-revoked', 'subject-states/logout']


def by(res, rule, severity=None):
    return [f for f in res['findings'] if f['rule'] == rule and (severity is None or f['severity'] == severity)]


def copy_example(tmp_path):
    dst = tmp_path / 'scenario-a'
    shutil.copytree(EXAMPLE, dst)
    return dst


def edit(path, fn):
    doc = core.load_yaml(str(path))
    fn(doc)
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding='utf-8')


# ------------------------------------------------------------------ 1. the schema
def test_every_catalog_answers_file_of_the_repository_and_the_skeleton_pass_the_schema(tmp_path):
    schema = json.load(open(SCHEMA, encoding='utf-8'))
    jsonschema.Draft202012Validator.check_schema(schema)
    v = jsonschema.Draft202012Validator(schema)
    files = [p for p in glob.glob(os.path.join(ROOT, '**', 'catalog_answers*.yaml'), recursive=True)
             if os.sep + 'designs' + os.sep not in p and '.frozen-test-' not in p]
    assert len(files) >= 13
    assert new_design.main([str(tmp_path / 'new')]) == 0
    files.append(str(tmp_path / 'new' / 'catalog_answers.yaml'))
    for p in files:
        errs = list(v.iter_errors(core.load_yaml(p)))
        assert not errs, (p, [e.message for e in errs[:3]])
    assert 'catalog_answers.schema.json' in (tmp_path / 'new' / 'catalog_answers.yaml').read_text(encoding='utf-8').split('\n')[1]


def test_a_misspelled_key_is_a_schema_error_and_a_blank_value_is_left_to_the_rules(tmp_path):
    d = copy_example(tmp_path)
    edit(d / 'catalog_answers.yaml', lambda doc: doc.update(subject_state=doc.pop('subject_states')))
    res = core.run(str(d), profile='lite')
    assert [f['target'] for f in by(res, 'SCHEMA')] == ['catalog_answers:(root)']
    assert by(res, 'R4', 'warn')  # the rule still says the section is missing (Lite: warn)
    d2 = copy_example(tmp_path / 'b')
    edit(d2 / 'catalog_answers.yaml', lambda doc: doc['answers'][0].update(answer=None))
    res = core.run(str(d2))
    assert not by(res, 'SCHEMA') and not by(res, 'TODO')
    assert by(res, 'R2', 'error')


def test_the_editor_bundles_the_schema():
    import build_claims_viewer
    assert 'catalog_answers' in build_claims_viewer.schemas()


# ------------------------------------------------------------------ 2. the rows of the matrix
def test_the_new_states_are_asked_with_a_warning_during_their_minor_version(tmp_path):
    d = copy_example(tmp_path)
    edit(d / 'catalog_answers.yaml', lambda doc: [doc['subject_states']['states'].pop(s) for s in NEW])
    res = core.run(str(d))
    assert sorted(f['target'] for f in by(res, 'R4', 'warn')) == NEW
    assert not by(res, 'R4', 'error')
    # from the next minor version on, the missing state is an error (the same grace as R2)
    seeds = core.load_yaml(os.path.join(ROOT, 'templates', 'catalog', 'seeds.yaml'))
    from claim_lint import coverage
    doc = core.load_yaml(str(d / 'catalog_answers.yaml'))
    tts = core.load_yaml(str(d / 'token_types.yaml'))['token_types']
    later = coverage.rule_r4(doc, tts, os.path.join(ROOT, 'templates', 'catalog'), 'full', current=(0, 4, 0))
    assert sorted(f['target'] for f in later if f['severity'] == 'error') == NEW
    assert coverage.asked_states(seeds)['subject-states/logout'] == '0.3.0'
    assert coverage.asked_states(seeds)['subject-states/suspended'] is None


def test_asked_from_on_a_state_counts_only_when_the_list_names_it(tmp_path):
    from claim_lint import coverage
    seeds = core.load_yaml(os.path.join(ROOT, 'templates', 'catalog', 'seeds.yaml'))
    bad = copy.deepcopy(seeds)
    sl = next(s for s in bad['seed_lists'] if s['id'] == 'subject-states')
    sl['items'][0]['asked_from'] = '0.3.0'  # invited: an existing row cannot soften R4
    assert coverage.asked_states(bad)['subject-states/invited'] is None
    docs = {'seeds': bad}
    errs = catalog_check.check_asked_states(docs, (0, 3, 0))
    assert any('invited' in e['target'] for e in errs)
    sl['_added'] = {'0.3.0': ['invited']}  # listed, but not appended
    assert any('末尾' in e['message'] for e in catalog_check.check_asked_states(docs, (0, 3, 0)))
    assert catalog_check.check_asked_states({'seeds': seeds}, (0, 3, 0)) == []
    assert catalog_check.check_asked_states({'seeds': seeds}, (0, 2, 0))  # later than the registry


def test_the_frozen_pilots_are_not_asked_the_new_states():
    for name in ('scenario-b', 'scenario-c'):
        res = core.run(os.path.join(ROOT, 'research', 'pilot', name), profile='full' if name == 'scenario-b' else 'lite')
        assert not [f for f in by(res, 'R4') if f['target'] in NEW]
        assert any('subject-states/logout' in f['message'] for f in by(res, 'FROZEN', 'info'))


# ------------------------------------------------------------------ 4. unbounded
def test_unbounded_propagation_delay_is_an_l5_error_against_a_tolerance_in_seconds(tmp_path):
    d = copy_example(tmp_path)

    def put(doc):
        c = next(c for c in doc['claims'] if c['id'] == 'C-roles')
        c['propagation_delay'] = 'unbounded'
    edit(d / 'claims.yaml', put)
    res = core.run(str(d))
    assert not by(res, 'SCHEMA')
    assert [f['target'] for f in by(res, 'L5', 'error')] == ['C-roles']
    assert 'unbounded' in by(res, 'L5', 'error')[0]['message']


# ------------------------------------------------------------------ 5. client_auth per IdP
def test_the_client_auth_list_has_a_source_and_a_date_for_every_idp():
    doc = core.load_yaml(os.path.join(TOOLS, 'claim_lint', 'idp_client_auth.yaml'))
    allowed = json.load(open(os.path.join(ROOT, 'templates', 'registry', 'token_types.schema.json'), encoding='utf-8'))
    allowed = set(allowed['$defs']['issuance_profile']['properties']['client_auth']['allOf'][1]['properties']['value']['enum'])
    assert set(doc['idps']) == {'keycloak', 'entra', 'okta', 'cognito', 'auth0'}
    for name, b in doc['idps'].items():
        assert b['methods'] and set(b['methods']) <= allowed - {'none'}, name
        assert not set(b['methods']) & set(b.get('not_found') or []), name
        assert set(b.get('conditions') or {}) <= set(b['methods']), name
        for s in b['sources']:
            assert s['url'].startswith('https://') and s['verified_on'] < s['review_by'], name


def test_l75_warns_on_a_method_the_idp_does_not_list_and_reads_the_exception(tmp_path):
    d = copy_example(tmp_path)
    assert not by(core.run(str(d)), 'L75')
    edit(d / 'catalog_answers.yaml', lambda doc: doc.update(idp={'name': 'cognito', 'version': '2026'}))
    edit(d / 'token_types.yaml', lambda doc: doc['issuance_profile']['client_auth'].update(value='private_key_jwt'))
    res = core.run(str(d))
    assert [(f['severity'], f['target']) for f in by(res, 'L75')] == [('warn', 'issuance_profile.client_auth')]
    edit(d / 'token_types.yaml', lambda doc: doc['issuance_profile']['client_auth'].update(
        exceptions=[{'idp': 'cognito', 'value': 'client_secret_basic', 'rationale': 'Cognito は共有の秘密しか受けない（文書）'}]))
    assert not by(core.run(str(d)), 'L75')
