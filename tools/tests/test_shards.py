# -*- coding: utf-8 -*-
"""The shards of .github/workflows/trace.yml (tools/tests/conftest.py): every test file is in exactly one shard, and the
workflow's matrix runs every shard."""
import os
import re

import conftest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FILES = sorted(f for f in os.listdir(HERE) if f.startswith('test_') and f.endswith('.py'))


def test_every_file_is_in_exactly_one_shard():
    for n in (1, 2, 3, 4, 7):
        where = conftest.assign(FILES, n)
        assert sorted(where) == FILES and set(where.values()) <= set(range(1, n + 1))


def test_weights_name_existing_files_and_cover_them():
    """A stale weight is harmless (it only balances), but a missing one hides a slow file in DEFAULT_WEIGHT."""
    assert set(conftest.WEIGHTS) <= set(FILES)
    assert set(FILES) - set(conftest.WEIGHTS) <= {'test_shards.py'}


def test_workflow_runs_every_shard():
    with open(os.path.join(ROOT, '.github', 'workflows', 'trace.yml'), encoding='utf-8') as f:
        text = f.read()
    shards = [int(x) for x in re.search(r'shard: \[([0-9, ]+)\]', text).group(1).split(',')]
    n = int(re.search(r'TEST_SHARD: \$\{\{ matrix\.shard \}\}/(\d+)', text).group(1))
    assert shards == list(range(1, n + 1))
