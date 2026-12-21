# -*- coding: utf-8 -*-
"""Shards of the test run for the matrix of .github/workflows/trace.yml (followups-1).

With the environment variable TEST_SHARD=<i>/<n> (1 <= i <= n), only the test files of shard i are run; without it,
everything runs as before. The split is by file, so a module-scoped fixture is built in one shard only. Every shard
collects the same files and computes the same split, so each collected file belongs to exactly one shard: no test is
dropped and none runs twice. Files are given to the shard with the least work so far (longest first), using the seconds
measured on one machine (WEIGHTS; a new file counts as DEFAULT_WEIGHT until it is measured). The weights only balance the
shards; a wrong weight makes one shard slower, it never drops a test.
"""
import os

import pytest

# seconds of `python -m pytest -q <file>` on one machine (2026-12-21, Windows, Python 3.14); only the ratio matters. The
# browser files (Playwright) are skipped in this workflow, so they weigh 1
WEIGHTS = {
    'test_build_claims_viewer.py': 32,
    'test_calibration_check.py': 7,
    'test_catalog_check.py': 2,
    'test_claim_lint.py': 102,
    'test_claim_lint_closeout.py': 7,
    'test_claim_lint_core6.py': 77,
    'test_claim_lint_core6_pass2.py': 158,
    'test_claim_lint_coverage.py': 229,
    'test_claim_lint_diff.py': 14,
    'test_claim_lint_drift.py': 30,
    'test_claim_lint_issue59.py': 70,
    'test_claim_lint_multi_idp.py': 402,
    'test_claim_lint_purpose.py': 4,
    'test_claim_lint_render.py': 53,
    'test_claim_lint_semantic.py': 280,
    'test_claims_detail_ui.py': 1,
    'test_claims_editor_ui.py': 1,
    'test_claims_editor_ux.py': 1,
    'test_claims_review_ui.py': 1,
    'test_core_misc_pass2.py': 10,
    'test_core_pass3.py': 30,
    'test_count_lite_fields.py': 2,
    'test_issue104.py': 24,
    'test_new_design.py': 49,
    'test_registry_rules.py': 102,
    'test_registry_rules_pass2.py': 119,
    'test_registry_v1.py': 25,
    'test_review_check.py': 149,
    'test_review_record.py': 88,
    'test_review_triage.py': 166,
    'test_row_hash.py': 3,
    'test_runtime.py': 11,
    'test_slide_ids.py': 2,
    'test_template_check.py': 2,
    'test_trace_check.py': 11,
    'test_variant_compare.py': 32,
    'test_viewer.py': 1,
    'test_yaml_comment_truncation.py': 3,
}
DEFAULT_WEIGHT = 30


def _shard():
    v = os.environ.get('TEST_SHARD', '').strip()
    if not v:
        return None
    i, n = (int(x) for x in v.split('/'))
    if not 1 <= i <= n:
        raise pytest.UsageError(f'TEST_SHARD={v}: want i/n with 1 <= i <= n')
    return i, n


def assign(files, n):
    """{file: shard number 1..n}: longest file first, to the shard with the least weight so far (ties: lower number)."""
    load = [0.0] * n
    out = {}
    for f in sorted(files, key=lambda f: (-WEIGHTS.get(f, DEFAULT_WEIGHT), f)):
        k = min(range(n), key=lambda j: (load[j], j))
        out[f] = k + 1
        load[k] += WEIGHTS.get(f, DEFAULT_WEIGHT)
    return out


def pytest_collection_modifyitems(config, items):
    sh = _shard()
    if not sh:
        return
    i, n = sh
    files = sorted({os.path.basename(str(it.fspath)) for it in items})
    where = assign(files, n)
    keep, drop = [], []
    for it in items:
        (keep if where[os.path.basename(str(it.fspath))] == i else drop).append(it)
    if drop:
        config.hook.pytest_deselected(items=drop)
    items[:] = keep
    mine = [f for f in files if where[f] == i]
    print(f'\nTEST_SHARD {i}/{n}: {len(mine)} of {len(files)} files, {len(keep)} of {len(keep) + len(drop)} tests: {" ".join(mine)}')
