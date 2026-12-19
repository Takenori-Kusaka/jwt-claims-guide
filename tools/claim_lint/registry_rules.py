# -*- coding: utf-8 -*-
"""claim_lint registry rules of the core-3 pass (#3, #2): R11-R14. All start as warn (templates/CONTRIBUTING.md 版の管理:
a warning rule is a minor change; #73: they may become errors in the next major version).

  R11  the values of unknown_kid and key_rotation (slide:p01-key-rotation-jwks)
  R12  typ and the required claims of a token kind, from the primary sources (RFC 9068, the Txn-Token draft, JARM,
       RFC 8417)
  R13  optional columns that a rule makes required under a condition (slide 61's checklist, signing_key_scope of a
       multitenant design, the header encoding of an array, recompute_trigger of a claim carried on refresh, the acr
       levels, the SSF/CAEP correlation)
  R14  values that contradict a rule of the guide (typical_items near max_items, email_verified used as identity
       proof, an IANA name under the organization's namespace, a numeric identifier, a claim that can vanish at a
       limit read as "none", the subject of several IdPs used as the key, an access token for several resources)

The rules read declarations only (RULES.md). Each check is one function, so that the rules of the other passes
(semantic.py) stay apart. tools/claim_lint/RULES.md has the evidence and the false positives measured
(research/template-design/core-3-registry.md).
"""
import os

from . import coverage
from .semantic import ADOPTED, WARN, INFO, Ctx, _F, _empty, _multitenant

SEV = {'R11': WARN, 'R12': WARN, 'R13': WARN, 'R14': WARN}

# token kinds a client makes and verifies with its own registered key (no JWKS rotation of an issuer to follow)
CLIENT_MADE = ('dpop_proof', 'client_assertion', 'jar_request_object')
# RFC 9068 §2.2: REQUIRED claims of a JWT access token
RFC9068_REQUIRED = ('iss', 'exp', 'aud', 'sub', 'client_id', 'iat', 'jti')
# draft-ietf-oauth-transaction-tokens-11 §9.2: REQUIRED
TXN_REQUIRED = ('iat', 'aud', 'exp', 'txn', 'sub', 'scope', 'req_wl')
# JARM (Final) §2.1: the JWT always contains iss, aud, exp; a lifetime of at most 10 minutes is RECOMMENDED
JARM_REQUIRED = ('iss', 'aud', 'exp')
JARM_MAX_LIFETIME = 600
ROLE_NAMES = ('roles', 'groups', 'entitlements')
AUTHZ_OR_ID = ('authz', 'identifier')
NEAR_LIMIT = 0.8      # typical_items / max_items at which a list is reviewed for aggregation (author-proposal)
NEAR_LIMIT_MIN = 10   # lists shorter than this are not "role explosion" (a list of 1-2 values is full by design)
REFRESH_EVENT = 'I02'  # templates/catalog/issue_events.yaml: refresh token re-issuance


def _org(c):
    return c.get('decision') in ADOPTED and bool(c.get('namespace'))


def _jwt(x):
    return [t for t in x.adopted_tts() if t.get('format') == 'jwt']


# ------------------------------------------------------------------ R11: unknown_kid and key_rotation values
def r11_unknown_kid(x):
    """slide:p01-key-rotation-jwks (R3): refetch on an unknown kid with a lower bound on the interval. OpenID Connect
    Core 1.0 §10.1.1: an unfamiliar kid makes the verifier go back to jwks_uri; the bound is the guide's
    (author-proposal). The fallback on a failed refetch (use_last_known) is not checked: `reject` was written in 19
    token types of the four control designs of #12 (research/template-design/core-3-registry.md)."""
    for t in _jwt(x):
        if t.get('kind') in CLIENT_MADE:
            continue
        uk = t.get('unknown_kid')
        if not isinstance(uk, dict):
            continue  # L17 asks for the declaration
        x.count('R11')
        if uk.get('refetch_min_interval_seconds') == 0:
            x.add('R11', f"token_type {t['id']}", 'unknown_kid.refetch_min_interval_seconds が 0。未知の kid のたびに JWKS を取り直し、'
                                                  'でたらめな kid で発行者を叩かせる。取り直しの間隔に下限（秒）を置く（slide:p01-key-rotation-jwks）')


def _idp_rotated(x, t):
    """The keys of the token type are rotated by IdP products (every issuer of the type is an `idp` entry that is not
    the organization's own issuer): the design cannot set publish_before_use / retire_after."""
    ents = x.issuers_of(t.get('id'))
    return bool(ents) and all(e.get('kind') != coverage.SELF_BUILT for e in ents)


def r11_key_rotation(x):
    """slide:p01-key-rotation-jwks (R4): publish a new key before signing with it, and remove an old key only after the
    longest-lived token it signed has expired. OpenID Connect Core 1.0 §10.1.1 (keys are rolled over by adding new keys;
    the JWK Set SHOULD retain recently decommissioned keys for a reasonable period). The bounds are the guide's.
    Each row is compared with its own lifetime: rows that share a jwks_uri may use different keys of one JWK Set."""
    for t in _jwt(x):
        if t.get('kind') in CLIENT_MADE:
            continue
        kr = t.get('key_rotation')
        if not isinstance(kr, dict):
            continue  # R1 asks for it
        x.count('R11')
        tid = f"token_type {t['id']}"
        pub, ret = kr.get('publish_before_use_seconds'), kr.get('retire_after_seconds')
        if pub == 0 and ret == 0:
            if not _idp_rotated(x, t):
                x.add('R11', tid, 'key_rotation の publish_before_use_seconds と retire_after_seconds が 0。鍵を公開と同時に署名に使い、'
                                  '外すと同時に、その鍵で署名したトークンを検証できなくなる。鍵を入れ替えるのが IdP の製品なら、'
                                  'catalog_answers.yaml の idp の token_types にこの種別を書く')
            continue
        need = (t.get('max_lifetime') or 0) + (t.get('max_clock_skew') or 0)
        if isinstance(ret, int) and ret < need:
            x.add('R11', tid, f'key_rotation.retire_after_seconds {ret} 秒が、この種別の受け入れの上限（max_lifetime＋max_clock_skew '
                              f'{need} 秒）より短い。古い鍵で署名した有効なトークンを拒否する')
        ttl = t.get('jwks_cache_ttl')
        interval = (t.get('unknown_kid') or {}).get('refetch_min_interval_seconds')
        waits = [v for v in (ttl, interval) if isinstance(v, int)]
        if isinstance(pub, int) and waits and pub < min(waits):
            x.add('R11', tid, f'key_rotation.publish_before_use_seconds {pub} 秒が、受け手が新しい鍵を取り込むまでの時間'
                              f'（jwks_cache_ttl と未知の kid の取り直しの間隔の短いほう、{min(waits)} 秒）より短い。'
                              '新しい鍵の署名を、取り直しの枠が空くまで拒否する')


# ------------------------------------------------------------------ R12: typ and required claims of a kind
def _typ_fixed(x, t):
    """True when every IdP that issues the token type fixes the header typ (tools/claim_lint/idp_claims.yaml
    at_typ_selectable: false, read in the IdP's documentation): the design cannot choose at+jwt."""
    ents = x.issuers_of(t.get('id'))
    return bool(ents) and all((x.idp_claims.get(e['name']) or {}).get('at_typ_selectable') is False for e in ents)


def r12_access_token(x):
    """RFC 9068 §2.1 (typ at+jwt, MUST include the media type) and §2.2 (REQUIRED iss, exp, aud, sub, client_id, iat,
    jti); §4 (the resource server rejects another typ). slide:p01-id-token-vs-access-token, slide:p02-registered-claims,
    slide:p02-delegation-client (client_id, not azp)."""
    rejected = {c.get('name') for c in x.claims if c.get('decision') == '却下' and c.get('namespace') is None}
    for t in _jwt(x):
        if t.get('kind') != 'access_token':
            continue
        x.count('R12')
        tid = f"token_type {t['id']}"
        fixed = _typ_fixed(x, t)
        sev = INFO if fixed else None
        why = '（この種別を出す IdP は typ を選べない：tools/claim_lint/idp_claims.yaml の at_typ_selectable）' if fixed else ''
        at_jwt = str(t.get('typ', '')).strip().lower() == 'at+jwt'
        if not at_jwt:
            x.add('R12', tid, f"JWT のアクセストークンの typ が at+jwt でない（{t.get('typ')}）。RFC 9068 §2.1・§4：at+jwt で "
                              f'ID トークンと区別し、受け手は他の typ を拒否する{why}', sev)
        if _empty(t.get('required_claims')):
            x.add('R12', tid, 'required_claims がない。RFC 9068 §2.2 の REQUIRED（iss・exp・aud・sub・client_id・iat・jti）を、'
                              f'受け手が欠けたら拒否するクレームとして書く{why}', sev)
            continue
        req = set(t.get('required_claims') or [])
        ac = t.get('audience_claim')
        for n in RFC9068_REQUIRED:
            if n in req or (n == 'aud' and ac and ac in req):
                continue
            if at_jwt:
                continue  # L27 already reports it (error, or info when the deviation is recorded)
            extra = '。azp（ID トークンの発行先）で代えない（slide:p02-delegation-client）' if n == 'client_id' else ''
            if n in rejected:  # the deviation is a decision with refs / assumption / revisit_trigger (R1), as in L27
                x.add('R12', tid, f'RFC 9068 §2.2 の REQUIRED の {n} が無いことを、台帳の却下の行で逸脱として記録している{why}', INFO)
            else:
                x.add('R12', tid, f'RFC 9068 §2.2 の REQUIRED の {n} が required_claims にも、逸脱の記録（台帳の却下の行）にもない{extra}{why}', sev)


def r12_txn_token(x):
    """draft-ietf-oauth-transaction-tokens-11 §9.2: iat, aud, exp, txn, sub, scope, req_wl are REQUIRED.
    slide:p06-transaction-tokens. tctx and rctx (RECOMMENDED) in required_claims are not reported: the four control
    designs of #12 require tctx of their own TTS (research/template-design/core-3-registry.md)."""
    for t in _jwt(x):
        if t.get('kind') != 'txn_token':
            continue
        x.count('R12')
        miss = [n for n in TXN_REQUIRED if n not in set(t.get('required_claims') or [])]
        if miss:
            x.add('R12', f"token_type {t['id']}", f"Txn-Token の REQUIRED の {'・'.join(miss)} が required_claims にない"
                                                  '（draft-ietf-oauth-transaction-tokens-11 §9.2。草案）')


def r12_jarm(x):
    """JARM (Final) §2.1: the response JWT always contains iss, aud, exp; a lifetime of at most 10 minutes is
    RECOMMENDED. slide:p06-return-results."""
    for t in _jwt(x):
        if t.get('kind') != 'jarm_response':
            continue
        x.count('R12')
        tid = f"token_type {t['id']}"
        miss = [n for n in JARM_REQUIRED if n not in set(t.get('required_claims') or [])]
        if miss:
            x.add('R12', tid, f"JARM の応答に必ず入る {'・'.join(miss)} が required_claims にない（JARM §2.1）")
        ml = t.get('max_lifetime')
        if isinstance(ml, int) and ml > JARM_MAX_LIFETIME:
            x.add('R12', tid, f'JARM の応答の max_lifetime {ml} 秒が 10 分（{JARM_MAX_LIFETIME} 秒）を超える（JARM §2.1、RECOMMENDED）')


def r12_set_exp(x):
    """RFC 8417 §2.2: the use of exp in a SET is NOT RECOMMENDED. A design that keeps it says why in accepted_warnings.
    slide:p02-keys-events-identity-assurance."""
    for t in _jwt(x):
        if t.get('kind') != 'security_event_token':
            continue
        x.count('R12')
        rows = [c.get('id') for c in x.claims_in(t['id']) if c.get('namespace') is None and c.get('name') == 'exp']
        if 'exp' in set(t.get('required_claims') or []) or rows:
            x.add('R12', f"token_type {t['id']}", 'SET に exp を入れている（RFC 8417 §2.2：NOT RECOMMENDED）。入れるなら理由を '
                                                  'catalog_answers.yaml の accepted_warnings に書く')


# ------------------------------------------------------------------ R13: optional columns required under a condition
def r13_checklist(x):
    """slide:p04-design-checklist (slide 61) for the claims the organization adds (a namespace): the answers of
    「既存」「ツール」「欠落」「比較」「書き手」 live in optional columns; this rule asks for them."""
    for c in x.claims:
        if not _org(c):
            continue
        x.count('R13')
        cid = c.get('id')
        if _empty(c.get('prior_art_search')):
            x.add('R13', cid, 'prior_art_search がない（組織の名前空間のクレーム）。登録名・仕様・IdP の既存クレームのどこを探し、'
                              'なぜ使わないかを書く（slide:p02-check-before-creating、スライド 61 の「既存」）')
        consumers = [str(v) for v in c.get('consumers') or []]
        if consumers:
            paths = {str(p.get('consumer')) for p in c.get('consumer_access_path') or [] if isinstance(p, dict)}
            missing = [v for v in consumers if v not in paths] if '*' not in paths else []
            if not paths:
                x.add('R13', cid, 'consumer_access_path がない。受け手ごとに、どの仕組み（ライブラリ・ゲートウェイのヘッダー・'
                                  'メッシュのポリシー・CEL など）で読むかを書く（スライド 61 の「ツール」。全員が同じなら consumer: "*"）')
            elif missing:
                x.add('R13', cid, f"consumer_access_path に受け手 {'・'.join(missing)} がない（consumers のすべてを書く。スライド 61 の「ツール」）")
        if c.get('usage') not in AUTHZ_OR_ID:
            continue
        if _empty(c.get('provenance')):
            x.add('R13', cid, f"provenance がない（usage {c.get('usage')}）。発行者が確かめた値か、本人・呼び出し側の申告かを書く"
                              '（スライド 61 の「書き手」。申告の値は L31 が認可・識別子に使わせない）')
        if c.get('type') == 'string' and _empty(c.get('value_normalization')):
            x.add('R13', cid, 'value_normalization がない（認可・識別子の文字列）。大小・Unicode の正規化と比べ方（exact か）を書く'
                              '（スライド 61 の「比較」）')
        need = ['absent', 'null'] + (['empty_array'] if c.get('shape') == 'array' else []) \
            + (['false'] if c.get('type') == 'boolean' else [])
        have = set((c.get('absent_semantics') or {}).keys())
        miss = [k for k in need if k not in have]
        if miss:
            x.add('R13', cid, f"absent_semantics に {'・'.join(miss)} の意味がない（認可・識別子のクレーム）。無い・null"
                              f"{'・空配列' if c.get('shape') == 'array' else ''}{'・false' if c.get('type') == 'boolean' else ''}"
                              'のときに受け手がどう読むかを書く（スライド 61 の「欠落」）')


def r13_vocabulary(x):
    """roles / groups / entitlements (RFC 9068 §2.2.3.1 and RFC 7643 §4.1.2) and acr carry values from a vocabulary the
    organization owns; the registry writes it down (slide:p05-coarse-fine-layers, slide:p02-auth-strength-session: which
    acr value is which level)."""
    for c in x.claims:
        if c.get('decision') not in ADOPTED:
            continue
        name = c.get('name')
        if name in ROLE_NAMES and c.get('usage') == 'authz':
            x.count('R13')
            if _empty(c.get('value_vocabulary')):
                x.add('R13', c.get('id'), f'{name} の値の語彙（value_vocabulary：values と owner）がない。値の一覧と持ち主を台帳に書く'
                                          '（slide:p05-coarse-fine-layers）')
        if name == 'acr' and c.get('namespace') is None:
            x.count('R13')
            vv = c.get('value_vocabulary') or {}
            levels = vv.get('levels') or {}
            vals = [str(v) for v in vv.get('values') or []]
            if not vals:
                x.add('R13', c.get('id'), 'acr の値の語彙（value_vocabulary.values）がない（slide:p02-auth-strength-session）')
            miss = [v for v in vals if v not in levels]
            if vals and miss:
                x.add('R13', c.get('id'), f"acr の値 {'・'.join(miss)} の水準（value_vocabulary.levels）がない。どの値がどの保証の"
                                          '水準かを台帳で決める（slide:p02-auth-strength-session）')


def r13_signing_key_scope(x):
    """slide:p05-multitenancy: a multitenant design decides whether signing keys are scoped per tenant (a shared issuer
    lets another tenant's token through). Same token kinds and same notion of multitenant as L9."""
    if not _multitenant(x):
        return
    for t in _jwt(x):
        if t.get('kind') not in ('access_token', 'internal_token', 'txn_token'):
            continue
        x.count('R13')
        if _empty(t.get('signing_key_scope')):
            x.add('R13', f"token_type {t['id']}", 'signing_key_scope がない（マルチテナントの設計）。署名鍵をテナントごと・共有・'
                                                  'クライアントごとのどれにするかを書く（slide:p05-multitenancy）')


def r13_header_encoding(x):
    """slide:p06-header-forwarding: an array or object copied into an HTTP header needs an encoding agreed with the
    consumer (JSON then base64url, ...); a plain string needs none."""
    for h in x.hops:
        for fh in h.get('forwarded_headers') or []:
            c = x.cid.get(fh.get('claim'))
            if not c:
                continue
            x.count('R13')
            if (c.get('shape') == 'array' or c.get('type') == 'object') and _empty(fh.get('encoding')):
                x.add('R13', f"hop {h.get('id')}", f"ヘッダー {fh.get('name')} に {c.get('id')}（{c.get('shape')}・{c.get('type')}）を写すが、"
                                                   'encoding（JSON→base64url など）がない。受け手と同じ符号化を書く（slide:p06-header-forwarding）')


def r13_recompute_trigger(x):
    """slide:p06-issuance-hook, slide:p08-refresh-reevaluation: a claim the hook adds, carried in a token that the refresh
    (I02) re-issues, says when its value is recomputed. Whether the IdP's hook really runs on refresh is R3b's (catalogue
    hook_invoked, and hook_checked)."""
    a = coverage._answers(x.answers).get(REFRESH_EVENT) or {}
    if a.get('answer') != '該当':
        return
    refreshed = set(a.get('token_types') or [])
    for c in coverage.custom_claims(x.claims, x.catalog_dir):
        if not refreshed & set(c.get('carried_in') or []):
            continue
        x.count('R13')
        if _empty(c.get('recompute_trigger')):
            x.add('R13', c.get('id'), f"recompute_trigger がない。リフレッシュ（{REFRESH_EVENT}）で出し直す種別に載る独自クレーム。"
                                      '値をいつ計算し直すか（refresh を含むか）を、IdP で確かめてから書く（slide:p08-refresh-reevaluation）')


def r13_ssf_correlation(x):
    """slide:p06-flow-partner-events: revocation received as SSF/CAEP SETs correlates the events of one cause with txn
    (RFC 8417 §2.2: txn, OPTIONAL, correlates related JWTs)."""
    for t in x.adopted_tts():
        for r in t.get('revocation') or []:
            if r.get('method') != 'ssf_caep':
                continue
            x.count('R13')
            if r.get('correlate_by') != 'txn':
                x.add('R13', f"token_type {t['id']}", 'revocation の ssf_caep に correlate_by: txn がない。同じ原因の SET を txn で'
                                                      '相関する（RFC 8417 §2.2、slide:p06-flow-partner-events）')


# ------------------------------------------------------------------ R14: values against a rule of the guide
def r14_near_limit(x):
    """slide:p05-role-explosion: a list whose usual size is near its limit is a sign to aggregate (author-proposal: 80 %
    of max_items, for lists of 10 or more)."""
    for c in x.claims:
        if c.get('decision') not in ADOPTED or c.get('shape') != 'array':
            continue
        mi, ti = c.get('max_items'), c.get('typical_items')
        if not isinstance(mi, int) or mi < NEAR_LIMIT_MIN:
            continue
        x.count('R14')
        if isinstance(ti, int) and ti >= NEAR_LIMIT * mi:
            x.add('R14', c.get('id'), f'typical_items {ti} が max_items {mi} の {int(NEAR_LIMIT * 100)}% 以上。上限に近い一覧は集約'
                                      '（ロールの束ね・問い合わせ）を見直す兆候（slide:p05-role-explosion）')


def r14_email_verified(x):
    """slide:p02-keys-events-identity-assurance: email_verified says the address was verified (OpenID Connect Core 1.0
    §5.1), not that the person was identity-proofed; it is not an identifier or an authorization input."""
    for c in x.claims:
        if c.get('decision') in ADOPTED and c.get('namespace') is None and c.get('name') == 'email_verified':
            x.count('R14')
            if c.get('usage') in AUTHZ_OR_ID:
                x.add('R14', c.get('id'), f"email_verified を usage {c.get('usage')} に使っている。メールアドレスを確かめたことで、"
                                          '本人確認済みの意味ではない（本人確認は verified_claims。slide:p02-keys-events-identity-assurance）')


def r14_registered_name(x):
    """slide:p02-name-categories: an attribute that a registered name expresses uses that name. A namespaced claim with
    the name of an IANA JWT claim says in prior_art_search.nearest that the registered one was considered."""
    for c in x.claims:
        if not _org(c):
            continue
        x.count('R14')
        name = str(c.get('name') or '')
        if name in x.iana:
            near = {str(v) for v in (c.get('prior_art_search') or {}).get('nearest') or []}
            if name not in near:
                x.add('R14', c.get('id'), f'名前空間の下に IANA の登録名と同じ名前 {name} を作っている。登録名で足りないなら、'
                                          f'prior_art_search の nearest に {name} を書き、not_used_because に理由を書く（slide:p02-name-categories）')


def r14_identifier_type(x):
    """slide:p04-design-checklist 「型」: an identifier is a string (a number above 2^53 loses digits in JSON parsers;
    RFC 8259 §6)."""
    for c in x.claims:
        if c.get('decision') in ADOPTED and c.get('usage') == 'identifier':
            x.count('R14')
            if c.get('type') in ('number', 'integer'):
                x.add('R14', c.get('id'), f"識別子のクレームの型が {c.get('type')}。ID は文字列にする（2^53 を超える数は JSON の"
                                          '処理系で桁が落ちる。RFC 8259 §6。スライド 61 の「型」）')


def r14_may_vanish(x):
    """slide:p03-entra-scp-roles-groups: a claim that can disappear at a limit (overflow_strategy 問い合わせに切り替える)
    is never read as "no membership": a consumer does not ignore its absence and says what the absence means."""
    for c in x.claims:
        if c.get('decision') not in ADOPTED or c.get('overflow_strategy') != '問い合わせに切り替える':
            continue
        x.count('R14')
        absent = (c.get('absent_semantics') or {}).get('absent')
        if c.get('on_missing') == '無視' or _empty(absent):
            x.add('R14', c.get('id'), '上限を超えると載らない（overflow_strategy: 問い合わせに切り替える）のに、'
                                      + ('on_missing が無視' if c.get('on_missing') == '無視' else 'absent_semantics.absent がない')
                                      + '。無いことを「所属なし」と読まず、問い合わせる（slide:p03-entra-scp-roles-groups）')


def r14_multi_idp_subject(x):
    """slide:p02-user-identifier: with several IdPs, the key across them is a stable ID of the organization's own
    (a custom claim), not the sub of each IdP."""
    if len([e for e in x.idps if e.get('kind') != coverage.SELF_BUILT]) < 2:
        return
    subs = [c for c in x.claims if c.get('decision') in ADOPTED and c.get('namespace') is None and c.get('name') == 'sub'
            and c.get('usage') == 'identifier' and c.get('consumers')]
    if not subs:
        return
    x.count('R14')
    own = [c for c in x.claims if _org(c) and c.get('usage') == 'identifier'
           and (c.get('identifier_properties') or {}).get('stable') is True]
    if not own:
        x.add('R14', subs[0].get('id'), 'IdP が 2 つ以上あるのに、受け手が sub を識別子に使い、IdP をまたいで変わらない組織の ID'
                                        '（名前空間つき、identifier_properties.stable: true）がない（slide:p02-user-identifier）')


def r14_resource_indicator(x):
    """slide:p06-flow-browser-to-db: an access token is limited to the API with resource (RFC 8707 §2: the AS SHOULD
    audience-restrict to the resources indicated). An access token whose aud lists several resources, issued without
    resource indicators, is the case to fix (L56 says the aud is wide; this says how to narrow it)."""
    req = coverage_profile_values(x, 'request_protection')
    for t in x.adopted_tts():
        if t.get('kind') != 'access_token':
            continue
        x.count('R14')
        if len(t.get('aud') or []) >= 2 and 'resource_indicators' not in req:
            x.add('R14', f"token_type {t['id']}", 'aud が 2 つ以上なのに、issuance_profile.request_protection に resource_indicators が'
                                                  'ない。宛先の API ごとに resource で求め、aud を 1 つにする（RFC 8707 §2）')


def coverage_profile_values(x, field):
    v = (x.profile_doc.get(field) or {}).get('value')
    return set(v) if isinstance(v, list) else ({v} if v else set())


RULES = [r11_unknown_kid, r11_key_rotation, r12_access_token, r12_txn_token, r12_jarm, r12_set_exp,
         r13_checklist, r13_vocabulary, r13_signing_key_scope, r13_header_encoding, r13_recompute_trigger,
         r13_ssf_correlation, r14_near_limit, r14_email_verified, r14_registered_name, r14_identifier_type,
         r14_may_vanish, r14_multi_idp_subject, r14_resource_indicator]


class _Ctx(Ctx):
    def add(self, rule, target, message, severity=None):  # the R11-R14 severities live here, not in semantic.SEV
        self.findings.append(_F(rule, severity or SEV[rule], target, message))


def run(docs, profile, design_dir, root, catalog_dir, today=None, caps_path=None):
    x = _Ctx(docs, profile, design_dir, root, catalog_dir, today, caps_path)
    for r in RULES:
        r(x)
    return x.findings, x.checked
