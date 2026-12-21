# -*- coding: utf-8 -*-
"""claim_lint rules added to close core requirements of the trace (#22): parts of L12 and L13, and L24, L34, L41, L45, L60.

Each rule is a separate function so that other rule modules (semantic.py, purpose.py) stay untouched. All of them are new
and enter as **warn** (RULES.md: a new rule starts as warn; a later major version may raise it to error). They were adopted
by measuring false positives on the examples A and B, the pilots B and C and the eight calibration designs
(research/template-design/core-misc.md). Like every claim_lint rule, they read declarations only: whether a receiver
really does what its declaration says is a runtime question (#8).

  L12 (nested act in a check)   a receiver's check (claims enforced_at[].check, hops validates.checks) names a nested act
                                (act.act, 内側の act, 入れ子の act, その内側が) and the same sentence has no word that refuses
                                or keeps it out of the decision (案 N24 of templates/review/triage.yaml)
  L13 (both identities)         the use case needs both "誰の権限で" (q-sub) and "どのエージェント・クライアントか" (q-agent),
                                and the adopted claims that answer one of them have no enforced_at at all
  L24 (ID and amount as number) an adopted claim used as an identifier, or holding money (data_category user.financial),
                                is typed number / integer (a JSON number above 2^53 loses digits in common parsers)
  L34 (reserved names)          a claim the design defines collides with a name or prefix that an IdP of the design keeps
                                for itself (tools/claim_lint/idp_reserved.yaml, with the source and the date it was read)
  L41 (token pass-through)      a hop passes on the token it received (same token type as its upstream hop) without an
                                exchange, and no exchange or reissue starts from it (the receiver is not an STS)
  L45 (full token in logs)      an adopted token type says log_policy: 記録する (the whole token is logged)
  L60 (restrictive claims)      a claim marked restrictive: true (a receiver that ignores it widens access) has a consumer
                                without enforced_at, no consumer at all, or an on_missing other than 拒否
  R6b (core-misc-pass2)         a subject kind answered 該当 in pairwise.subject_kinds has no represented_by (registry rows)
  L55 (core-misc-pass2)         a hop whose caller is an agent (caller_kind: agent) presents a token type without an adopted
                                act claim (research/template-design/core-misc-pass2.md)
"""
import re

from .semantic import ADOPTED, WARN, _F, _empty, upstreams

# ------------------------------------------------------------------ L12: a nested act read in a check (案 N24)
NESTED_ACT = re.compile(r'act\s*\.\s*act|内側の\s*act|入れ子の\s*act|その内側(?:が|の)')
# words that refuse the nested act or keep it out of the decision: these sentences are correct designs (control A to D)
KEEP_OUT = re.compile(r'拒否|拒む|拒絶|reject|使わない|照合しない|読まない|記録だけ|記録のみ|残すだけ|監査にだけ|監査だけ|判断に使わない|認可に使わない')
SENTENCE = re.compile(r'[。\n]')


def _sentences(text):
    return [s.strip() for s in SENTENCE.split(str(text or '')) if s.strip()]


def _nested_act_sentences(text):
    out = []
    for s in _sentences(text):
        if NESTED_ACT.search(s) and 'act' in s and not KEEP_OUT.search(s):
            out.append(s)
    return out


def rule_l12_nested_act_in_checks(x):
    for c in x.adopted():
        for e in c.get('enforced_at') or []:
            if not isinstance(e, dict) or _empty(e.get('check')):
                continue
            x.count('L12-N24')
            for s in _nested_act_sentences(e.get('check')):
                x.add('L12', c.get('id'), f"受け手 {e.get('service')} の照合（enforced_at の check）が入れ子の act を読んでいる：「{s[:80]}」。"
                                          '今の代理者は最も外側の act だけで、入れ子の act は監査の記録としてだけ扱う（RFC 8693 §4.1）。'
                                          '読まないなら同じ文に「記録だけ」「拒否」などと書く', WARN)
    for h in x.hops:
        checks = (h.get('validates') or {}).get('checks') or []
        if not checks:
            continue
        x.count('L12-N24')
        for item in checks:
            for s in _nested_act_sentences(item):
                x.add('L12', f"hop {h.get('id')}", f"ホップの受け手の照合（validates.checks）が入れ子の act を読んでいる：「{s[:80]}」。"
                                                   '今の代理者は最も外側の act だけで、入れ子の act は監査の記録としてだけ扱う（RFC 8693 §4.1）。'
                                                   '読まないなら同じ文に「記録だけ」「拒否」などと書く', WARN)


# ------------------------------------------------------------------ L13: the caller's and the user's identity both decide
def rule_l13_both_identities(x):
    qs = x.answers.get('questions')
    if not isinstance(qs, dict):
        return  # L13 (purpose.py) already reports the missing section
    need = {q: isinstance(qs.get(q), dict) and qs[q].get('needed') is True for q in ('q-sub', 'q-agent')}
    if not all(need.values()):
        return
    x.count('L13-both')
    for q, label in (('q-sub', '利用者（誰の権限で）'), ('q-agent', '呼び出し元のエージェント・クライアント')):
        rows = [c for c in x.adopted() if q in (c.get('answers') or [])]
        if rows and not any(c.get('enforced_at') for c in rows):
            x.add('L13', q, f"{label}の問い {q} に答える採用のクレーム（{'・'.join(c.get('id') for c in rows)}）のどれにも、"
                            '認可の判断に使う宣言（enforced_at）がない。呼び出し元のサービスと利用者は、それぞれの ID で認可する'
                            '（NIST SP 800-228 upd1 REC-API-12）', WARN)


# ------------------------------------------------------------------ L24: identifiers and amounts are strings
NUMBER_TYPES = {'number', 'integer'}


def _types(c):
    t = c.get('type')
    return set(t) if isinstance(t, list) else {t}


def rule_l24(x):
    for c in x.adopted():
        cats = [str(d) for d in c.get('data_category') or []]
        money = [d for d in cats if d == 'user.financial' or d.startswith('user.financial.')]
        ident = c.get('usage') == 'identifier' or bool(c.get('identifier_properties'))
        if not (ident or money):
            continue
        x.count('L24')
        if _types(c) & NUMBER_TYPES:
            why = '識別子' if ident else f"金額・口座など（data_category {'・'.join(money)}）"
            x.add('L24', c.get('id'), f"{why}のクレームを {c.get('type')} で運ぶ。JSON の数値は 2^53 を超えると多くの実装で桁が落ちるので、"
                                      'ID・金額は文字列で運ぶ（追加前の問い 8）', WARN)


# ------------------------------------------------------------------ L34: names an IdP keeps for itself
def _full_name(c):
    ns, n = c.get('namespace'), str(c.get('name') or '')
    return (str(ns) + n) if ns else n


def _reserved_blocks(x):
    """idps (also read by L2) and l34_only of tools/claim_lint/idp_reserved.yaml."""
    import os
    from .semantic import HERE, _load
    extra = _load(os.path.join(HERE, 'idp_reserved.yaml')).get('l34_only') or {}
    return {**extra, **(x.reserved or {})}


def _namespace_reserved(ns, values):
    ns = str(ns or '').lower()
    for v in values:
        v = str(v).lower()
        host = re.match(r'https?://([^/]+)', ns)
        if ns.startswith(v) or (host and (host.group(1) == v or host.group(1).endswith('.' + v))):
            return v
    return None


def rule_l34(x):
    blocks = _reserved_blocks(x)
    for ent in x.idps:
        if ent['kind'] == 'self_built':
            continue
        block = blocks.get(ent['name'])
        if not block:
            continue  # no list read in a primary source: nothing to compare with (L2 reports info for the hooks)
        imm = set(block.get('immutable') or [])
        pre = tuple(block.get('prefixes') or []) + tuple(block.get('suppress_only_prefixes') or [])
        exc = set(block.get('prefix_exceptions') or [])
        nss = block.get('reserved_namespaces') or []
        src = (block.get('source') or {}).get('url', '')
        scope = ent['token_types']
        for c in x.adopted():
            if scope is not None and not scope & set(c.get('carried_in') or []):
                continue
            if c.get('idp_defined') or c.get('registered_ref') or c.get('decision') == '既定どおり':
                continue  # the IdP's own claim (a default it issues), or a registered name used as registered: not a name the design made up
            x.count('L34')
            full = _full_name(c)
            if full in imm or (bool(pre) and full.startswith(pre) and full not in exc):
                x.add('L34', c.get('id'), f"設計が定めるクレーム {full} が、IdP {ent['name']} の予約の名前・接頭辞と衝突する"
                                          f"（tools/claim_lint/idp_reserved.yaml、{src}）。自組織の名前空間の名前にする", WARN)
            bad = _namespace_reserved(c.get('namespace'), nss) if c.get('namespace') else None
            if bad:
                x.add('L34', c.get('id'), f"クレーム {full} の名前空間が、IdP {ent['name']} の予約（{bad}）に当たる"
                                          f"（tools/claim_lint/idp_reserved.yaml、{src}）。自組織のドメインの名前空間にする", WARN)


# ------------------------------------------------------------------ L41: a received token passed on without exchange
PROPAGATED_KINDS = {'txn_token'}  # made to travel inside the trust domain (draft-ietf-oauth-transaction-tokens-11 §1.3)
PASS_KINDS = ('service', 'entry')


def _svc(name):
    """'gateway（入口）' -> 'gateway': the leading name of a hops.yaml from / to / exchanger."""
    return re.split(r'[（(]', str(name or ''), maxsplit=1)[0].strip().lower()


def rule_l41(x):
    started = {u for h in x.hops if h.get('kind') in ('exchange', 'reissue') for u in upstreams(h)}
    exchangers = {_svc(h.get('exchanger')) for h in x.hops if h.get('kind') in ('exchange', 'reissue') and h.get('exchanger')}
    for h in x.hops:
        if h.get('kind') not in PASS_KINDS or not h.get('token_type'):
            continue
        tid = h.get('token_type')
        if (x.tt.get(tid) or {}).get('kind') in PROPAGATED_KINDS:
            continue
        for u in upstreams(h):
            up = x.hop.get(u)
            if not up or up.get('token_type') != tid:
                continue
            x.count('L41')
            if h.get('id') in started or _svc(h.get('to')) in exchangers:
                continue  # the holder hands its token to the STS as subject_token: an exchange or reissue starts here
            x.add('L41', f"hop {h.get('id')}", f"上流 {u} で受け取った {tid} を、交換・作り直しをせずに次の受け手（{h.get('to')}）へ渡している。"
                                               '受け取ったトークンは上流へそのまま渡さず、宛先ごとに交換する（slide:p12-antipatterns-2）', WARN)


# ------------------------------------------------------------------ L45: the whole token in logs
def rule_l45(x):
    for t in x.tts:
        if t.get('decision') not in ADOPTED:
            continue
        x.count('L45')
        if t.get('log_policy') == '記録する':
            x.add('L45', f"token_type {t.get('id')}", 'トークン全体をログに記録する（log_policy: 記録する）。種別・発行者・jti かハッシュだけを残す'
                                                     '（NIST IR 8587 §5.3.1.7、slide:p12-antipatterns-2）', WARN)


# ------------------------------------------------------------------ L60: restrictive claims are enforced by every receiver
def rule_l60(x):
    for c in x.adopted():
        if c.get('restrictive') is not True:
            continue
        x.count('L60')
        cid = c.get('id')
        consumers = list(c.get('consumers') or [])
        if not consumers:
            x.add('L60', cid, '制限のクレーム（restrictive: true）に、読む受け手（consumers）がいない。読まない受け手では制限が効かない', WARN)
        have = {str(e.get('service')) for e in c.get('enforced_at') or [] if isinstance(e, dict)}
        for s in consumers:
            if s not in have:
                x.add('L60', cid, f'制限のクレーム（restrictive: true）を読む受け手 {s} の enforced_at（どう照合するか）がない。'
                                  '知らない受け手が無視すると制限が外れる', WARN)
        if c.get('on_missing') != '拒否':
            x.add('L60', cid, f"制限のクレーム（restrictive: true）が無いときに拒否しない（on_missing: {c.get('on_missing')}）。"
                              '発行の失敗で欠けると制限が外れる', WARN)


# ------------------------------------------------------------------ R6b: how each subject kind is represented (p05-three-principals.R1)
def rule_r6b(x):
    from . import coverage
    found, n = coverage.rule_r6b(x.answers, x.claims)
    x.findings += found
    if n:
        x.checked['R6b'] = x.checked.get('R6b', 0) + n


# ------------------------------------------------------------------ L55: an agent calls with a token without act (p12-antipatterns-2.R7)
def rule_l55(x):
    """A hop whose caller is an agent (caller_kind: agent) presents a token type that carries no adopted act claim: the
    agent uses the user's token as the user, and no receiver can tell that an agent acts (slide:p12-antipatterns-2)."""
    for h in x.hops:
        if h.get('caller_kind') != 'agent':
            continue
        x.count('L55')
        tt = h.get('token_type')
        if not tt:
            x.add('L55', f"hop {h.get('id')}", '呼び出し元がエージェント（caller_kind: agent）のホップに token_type がない。エージェントが提示するトークンを書く')
            continue
        acts = [c for c in x.adopted() if c.get('name') == 'act' and _empty(c.get('namespace')) and tt in (c.get('carried_in') or [])]
        if not acts:
            x.add('L55', f"hop {h.get('id')}", f'呼び出し元がエージェント（caller_kind: agent）なのに、提示する {tt} に act（委任の主体。RFC 8693 §4.1）の'
                                               '採用の行が無い。エージェントが利用者のトークンを借りて本人として呼ぶ形になる。交換で act を持つトークンを取る')


RULES = [rule_l12_nested_act_in_checks, rule_l13_both_identities, rule_l24, rule_l34, rule_l41, rule_l45, rule_l60,
         rule_r6b, rule_l55]


class _X:
    def __init__(self, sem):
        self.s = sem
        self.claims, self.tts, self.tt, self.hops, self.hop = sem.claims, sem.tts, sem.tt, sem.hops, sem.hop
        self.answers, self.idps, self.reserved = sem.answers, sem.idps, sem.reserved
        self.findings, self.checked = [], {}

    def adopted(self):
        return [c for c in self.claims if c.get('decision') in ADOPTED]

    def add(self, rule, target, message, severity=WARN):
        self.findings.append(_F(rule, severity, target, message))

    def count(self, rule):
        self.checked[rule] = self.checked.get(rule, 0) + 1


def run(docs, profile, design_dir, root, catalog_dir, today=None):
    from .semantic import Ctx
    x = _X(Ctx(docs, profile, design_dir, root, catalog_dir, today))
    for r in RULES:
        r(x)
    return x.findings, x.checked
