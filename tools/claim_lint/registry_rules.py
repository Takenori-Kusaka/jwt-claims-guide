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
  R15  who acts for whom (core-3 pass 2): the questions a Txn-Token design answers, act on a delegated exchange
       (hops on_behalf), the depth of the delegation chain, iss and sub together for several issuers
  R16  token types and hops (core-3 pass 2): the reason of a fail-closed JWKS refetch, tctx/rctx, short-lived scoped
       non-human tokens, the internal token, an RT client that handles rotation, authorization_details per audience,
       registered namespaced names, the custom-claim limit of an IdP (idp_limits.yaml)
  R17  claims (core-3 pass 2): one key in cnf, verified_claims, membership not from the mail domain, access-context
       names, owner and source_system, the shape of several values
  R18  who can change the issuance configuration (core pass 3): idp[].config_writers (the IdP's administrative roles and
       the CODEOWNERS path of the configuration) for an IdP that issues custom claims
  R19  a custom claim named like a reserved name of the IdP, with what the IdP does on the collision (core pass 3:
       idp_reserved_collision of templates/catalog/issue_events.yaml; Keycloak 26.8.0 measured)

The rules read declarations only (RULES.md). Each check is one function, so that the rules of the other passes
(semantic.py) stay apart. tools/claim_lint/RULES.md has the evidence and the false positives measured
(research/template-design/core-3-registry.md, research/template-design/core-3-pass2.md).
"""
import os
import re

from . import coverage
from .semantic import ADOPTED, IDP_ISSUED, WARN, INFO, Ctx, _F, _empty, _load, _multitenant, full_names, upstreams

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


# ================================================================== core-3 pass 2 (#3, 2026-12-19): R15-R17
# research/template-design/core-3-pass2.md. All warn. Pilots B and C are frozen records: R15-R17 are in their rules_not_run.
SEV.update({'R15': WARN, 'R16': WARN, 'R17': WARN})
TXN_CONTEXT = ('tctx', 'rctx')  # draft-ietf-oauth-transaction-tokens-11 §9.2: RECOMMENDED
CC_EVENT = 'I05'  # templates/catalog/issue_events.yaml: client credentials (a token of a non-human subject)
CNF_METHODS = ('jwk', 'jwe', 'jku', 'kid', 'jkt', 'x5t#S256')  # RFC 7800 §3.1, RFC 9449 §6.1, RFC 8705 §3.1
# OpenID Connect Core 1.0 §5.1: attributes of a person that identity proofing verifies (OpenID Connect for Identity
# Assurance 1.0 §5.1 carries them in verified_claims)
IDENTITY_ATTRS = ('name', 'given_name', 'family_name', 'middle_name', 'birthdate', 'address', 'gender', 'nationality',
                  'place_of_birth', 'birth_family_name', 'birth_given_name')
# a value taken from the access context (slide:p06-access-context): the moment it was taken must be in the name
ACCESS_CTX = re.compile(r'(^|_)(ip|ipaddr|ip_address|addr|location|geo|country|network|device|device_id)$', re.I)
AUTH_TIME_WORD = re.compile(r'auth|login|signin', re.I)
MAIL_DOMAIN = re.compile(r'メール(アドレス)?の?\s*ドメイン|e-?mail\s*domain|mail\s*domain|ドメイン部', re.I)
# a clause that refuses the domain: the negation follows the domain phrase before the end of its clause (では作らない・からは
# 決めない・を使わず). A negation elsewhere in the sentence (人事のシステムがないため) does not refuse it (review of #121).
NOT_FROM_JA = re.compile(r'(ない|ず)')
NOT_FROM_EN = re.compile(r'\b(not|never)\b', re.I)
CLAUSE_END = re.compile(r'[（）()「」]')
MULTI_NAMES = ('roles', 'groups', 'entitlements', 'amr')  # RFC 9068 §2.2.3.1 / RFC 7643 §4.1.2, OpenID Connect Core 1.0 §2


def _q(x, qid):
    qs = x.answers.get('questions')
    return qs.get(qid) if isinstance(qs, dict) and isinstance(qs.get(qid), dict) else {}


def _carries(x, tid, name):
    return any(c.get('name') == name and not c.get('namespace') for c in x.claims_in(tid))


def _svc_name(name):
    return re.split(r'[（(]', str(name or ''), maxsplit=1)[0].strip().lower()


# ------------------------------------------------------------------ R15: who acts, for whom, and through what
def r15_txn_questions(x):
    """slide:p05-one-request-carries (R1, R7): with Txn-Tokens, the requesting workload (req_wl, draft-ietf-oauth-
    transaction-tokens-11 §9.2) and the direct peer (mTLS) are separate questions. A design that adopts a Txn-Token answers
    q-req-wl and q-peer as needed, and names the channel of q-peer (the peer is not a claim)."""
    if not any(t.get('kind') == 'txn_token' for t in x.adopted_tts()):
        return
    x.count('R15')
    if _q(x, 'q-req-wl').get('needed') is not True:
        x.add('R15', 'q-req-wl', 'Txn-Token を採用しているのに、問い q-req-wl（どのワークロードが Txn-Token を求めたか）を要る'
                                 '（needed: true）にしていない。req_wl で答える（slide:p05-one-request-carries）')
    peer = _q(x, 'q-peer')
    if peer.get('needed') is not True or _empty(peer.get('channel')):
        x.add('R15', 'q-peer', 'Txn-Token を採用しているのに、問い q-peer（直接の通信相手）を要るとし、channel（mTLS の相手の ID など）を'
                               '書いていない。req_wl は今の送り手とは限らない。直接の相手は接続で確かめる（slide:p05-one-request-carries）')


def r15_delegation(x):
    """slide:p02-delegation-client (R5), slide:p05-one-request-carries (R1): an operation that an agent or another service
    performs for the user carries act (RFC 8693 §4.1), not the user's sub alone. A token exchange hop says whether the token
    is for a party acting for the subject (hops on_behalf); the token type it mints then carries act."""
    acting = False
    for h in x.hops:
        t = x.tt.get(h.get('token_type')) or {}
        if h.get('kind') != 'exchange' or t.get('decision') not in ADOPTED or t.get('kind') == 'txn_token':
            continue
        x.count('R15')
        tid, ob = t.get('id'), h.get('on_behalf')
        has_act = _carries(x, tid, 'act')
        acting = acting or has_act or ob is True
        if has_act:
            continue
        if ob is True:
            x.add('R15', f"hop {h.get('id')}", f'on_behalf: true（エージェント・別のサービスが利用者のために動く交換）なのに、{tid} に act の行が無い。'
                                               'sub だけでは本人の操作と区別できない。act で実行者を示す（RFC 8693 §4.1、slide:p02-delegation-client）')
        elif ob is None:
            x.add('R15', f"hop {h.get('id')}", f'交換のホップに on_behalf が無く、{tid} に act も無い。利用者のために別の者が動く交換か'
                                               '（true なら act を載せる）、利用者自身のクライアントの交換か（false）を書く（slide:p02-delegation-client）')
    if acting:
        x.count('R15')
        if _q(x, 'q-actor').get('needed') is not True:
            x.add('R15', 'q-actor', '利用者のために別の者が動く交換（act を載せる種別、または on_behalf: true）があるのに、問い q-actor'
                                    '（誰が代理して実行しているか）を要るとしていない（slide:p05-one-request-carries）')


def r15_delegation_chain(x):
    """slide:p05-confused-deputy (R1): the delegation chain is recorded as nested act (RFC 8693 §4.1: the current actor is
    the outermost act; prior actors are nested). A token type that carries act declares how deep the chain may go
    (max_delegation_depth); one minted by exchanging a token that already carries act keeps the previous actor nested
    (a depth of 2 or more)."""
    for t in x.adopted_tts():
        if not _carries(x, t.get('id'), 'act'):
            continue
        x.count('R15')
        d = t.get('max_delegation_depth')
        if not isinstance(d, int):
            x.add('R15', f"token_type {t['id']}", 'act を載せるのに max_delegation_depth が無い。委任の連鎖を何段まで入れ子の act で'
                                                  '残すかを書く（slide:p05-confused-deputy）')
            continue
        for h in x.hops:
            if h.get('kind') != 'exchange' or h.get('token_type') != t.get('id'):
                continue
            ups = [x.hop.get(u) for u in upstreams(h)]
            if any(u and _carries(x, u.get('token_type'), 'act') for u in ups) and d < 2:
                x.add('R15', f"hop {h.get('id')}", f"act を載せた上流のトークンを交換して {t['id']} を作るのに、max_delegation_depth が {d}。"
                                                   '前の代理者を入れ子の act に残せない（委任の連鎖を記録する。slide:p05-confused-deputy）')


def r15_user_key(x):
    """slide:p10-four-questions (R1): the user is iss and sub together (Entra: tid and oid). Where the subject comes from
    two or more issuers, the design says in questions.q-user.key which claims make the key."""
    for c in x.claims:
        if c.get('decision') not in ADOPTED or c.get('namespace') or c.get('name') != 'sub' or c.get('usage') != 'identifier':
            continue
        iss = {str(t.get('issuer')) for t in x.carried(c) if t.get('issuer')}
        if len(iss) < 2:
            continue
        x.count('R15')
        key = {str(k) for k in _q(x, 'q-user').get('key') or []}
        if not ({'iss', 'tid'} & key and {'sub', 'oid'} & key):
            x.add('R15', 'q-user', f"sub（{c.get('id')}）が {len(iss)} つの発行者のトークンに載るのに、questions の q-user に key（iss と sub の組。"
                                   'Entra は tid と oid）が無い。利用者は発行者と組で照合する（slide:p10-four-questions）')


# ------------------------------------------------------------------ R16: token types and hops
def r16_fetch_failure(x):
    """slide:p01-key-rotation-jwks (R3): when the refetch fails, keep the last keys (Microsoft's algorithm on the slide; an
    IdP outage does not reject every token). A design that rejects instead says why (unknown_kid.on_fetch_failure_reason):
    fail-closed can be a decision, and the four control designs of #12 made it (research/template-design/core-3-pass2.md).
    One finding per design names the rows."""
    rows = []
    for t in _jwt(x):
        uk = t.get('unknown_kid')
        if t.get('kind') in CLIENT_MADE or not isinstance(uk, dict) or uk.get('on_fetch_failure') != 'reject':
            continue
        x.count('R16')
        if _empty(uk.get('on_fetch_failure_reason')):
            rows.append(t['id'])
    if rows:
        x.add('R16', 'unknown_kid', f"{'・'.join(rows)} の unknown_kid.on_fetch_failure が reject なのに on_fetch_failure_reason が無い。ガイドは"
                                    '取り直しに失敗したら最後に取れた鍵で続ける（slide:p01-key-rotation-jwks）。拒否を選ぶ理由を行ごとに書く')


def r16_txn_context(x):
    """slide:p06-transaction-tokens (R4): tctx and rctx are RECOMMENDED (draft-ietf-oauth-transaction-tokens-11 §9.2): a
    Txn-Token declares at least one of them. Requiring them (required_claims) is not reported: the four control designs of
    #12 require tctx from their own TTS (research/template-design/core-3-pass2.md)."""
    for t in _jwt(x):
        if t.get('kind') != 'txn_token':
            continue
        x.count('R16')
        req = set(t.get('required_claims') or [])
        if not any(_carries(x, t['id'], n) or n in req for n in TXN_CONTEXT):
            x.add('R16', f"token_type {t['id']}", 'Txn-Token に tctx も rctx も宣言していない（台帳の行の carried_in）。RECOMMENDED の'
                                                  'クレームを宣言する（draft-ietf-oauth-transaction-tokens-11 §9.2）')


def r16_non_human(x):
    """slide:p05-system-privileges (R6): NIST IR 8587 §5.3.1.6 — workload identities MUST use tightly scoped, short-lived
    tokens. A token type issued with client credentials (I05) lives no longer than the users' access tokens of the design,
    and every hop that carries it names its scope."""
    a = coverage._answers(x.answers).get(CC_EVENT) or {}
    if a.get('answer') != '該当':
        return
    cc = set(a.get('token_types') or [])
    user = [t.get('max_lifetime') for t in x.adopted_tts() if t.get('kind') == 'access_token' and t.get('id') not in cc
            and isinstance(t.get('max_lifetime'), int)]
    for t in x.adopted_tts():
        if t.get('id') not in cc:
            continue
        x.count('R16')
        tid = f"token_type {t['id']}"
        ml = t.get('max_lifetime')
        if user and isinstance(ml, int) and ml > max(user):
            x.add('R16', tid, f'client credentials（{CC_EVENT}）で出す種別の max_lifetime {ml} 秒が、利用者の AT の最長 {max(user)} 秒より長い。'
                              '非人間の ID には短命のトークンを使う（NIST IR 8587 §5.3.1.6）')
        bare = [h.get('id') for h in x.hops if h.get('token_type') == t.get('id') and _empty(h.get('scope'))]
        if bare:
            x.add('R16', tid, f"client credentials（{CC_EVENT}）で出す種別を運ぶホップ {'・'.join(bare)} に scope が無い。狭いスコープを"
                              'ホップごとに書く（NIST IR 8587 §5.3.1.6）')


def r16_internal_token(x):
    """slide:p06-edge-exchange (R2): the internal token made at the edge carries a normalized subject ID and an internal
    aud; the authentication level is carried inward by at least one internal token when the design uses acr (a receiver
    that does not read it does not get it: slide:p06-narrow-downstream)."""
    ints = [t for t in x.adopted_tts() if t.get('kind') == 'internal_token']
    for t in ints:
        x.count('R16')
        rows = x.claims_in(t['id'])
        names = {c.get('name') for c in rows if not c.get('namespace')} | set(t.get('required_claims') or [])
        miss = []
        if 'sub' not in names and not any(c.get('usage') == 'identifier' for c in rows):
            miss.append('正規化した主体 ID（sub か識別子の行）')
        if _empty(t.get('aud')):
            miss.append('内部の aud')
        if miss:
            x.add('R16', f"token_type {t['id']}", f"内部トークンに {'・'.join(miss)} が無い。入口で外の形式を終わらせ、内部の形に"
                                                  '必要なものを入れる（slide:p06-edge-exchange）')
    uses_acr = any(c.get('name') == 'acr' and not c.get('namespace') for c in x.adopted_claims())
    if ints and uses_acr:
        x.count('R16')
        if not any(_carries(x, t['id'], 'acr') or 'acr' in (t.get('required_claims') or []) for t in ints):
            x.add('R16', f"token_type {ints[0]['id']}", f"acr を使う設計なのに、内部トークン（{'・'.join(t['id'] for t in ints)}）のどれも acr を"
                                                        '運ばない。認証の強さを内部の形で渡す（slide:p06-edge-exchange）')


def r16_rt_rotation(x):
    """slide:p08-rotation (R8): FAPI 2.0 Security Profile §5.3.3.1 — the client shall support refresh tokens and their
    rotation. An RT without rotation says that the client handles a rotated RT anyway (rt_rotation.client_handles_rotation)."""
    for t in x.adopted_tts():
        rr = t.get('rt_rotation')
        if not isinstance(rr, dict) or rr.get('rotation') is not False:
            continue
        x.count('R16')
        if rr.get('client_handles_rotation') is not True:
            x.add('R16', f"token_type {t['id']}", 'RT をローテーションしない（rt_rotation.rotation: false）が、client_handles_rotation: true が無い。'
                                                  'クライアントは新しい RT が返っても置き換えられるように作る（FAPI 2.0 §5.3.3.1、slide:p08-rotation）')


def _receiver_match(r, to):
    r, to = str(r).strip().lower(), str(to or '').lower()
    return bool(r) and (r == _svc_name(to) or r in to)


def r16_authorization_details(x):
    """slide:p05-coarse-fine-layers (R2), slide:p10-four-questions (R3), slide:p10-human-approval-evidence (R2): RFC 9396
    §9.1 — the AS is RECOMMENDED to add the authorization details filtered to the specific audience. The vocabulary of
    authorization_details says which receivers use each type (value_vocabulary.used_by); a hop carries only the types its
    receiver uses."""
    rows = [c for c in x.adopted_claims() if c.get('name') == 'authorization_details' and not c.get('namespace')]
    hops = [h for h in x.hops if h.get('authorization_details')]
    if not hops:
        return
    used = {}
    for c in rows:
        used.update({str(k): v for k, v in ((c.get('value_vocabulary') or {}).get('used_by') or {}).items()})
    x.count('R16')
    if not used:
        x.add('R16', (rows[0].get('id') if rows else 'authorization_details'),
              'ホップが authorization_details を運ぶのに、value_vocabulary.used_by（type ごとに読む受け手）が無い。宛先ごとに絞るために'
              '書く（RFC 9396 §9.1）')
        return
    for h in hops:
        x.count('R16')
        extra = [a for a in h['authorization_details'] if not any(_receiver_match(r, h.get('to')) for r in used.get(str(a)) or [])]
        if extra:
            x.add('R16', f"hop {h.get('id')}", f"受け手 {h.get('to')} が読まない authorization_details の type {'・'.join(extra)} を運ぶ"
                                               '（value_vocabulary.used_by）。宛先ごとに絞って入れる（RFC 9396 §9.1）')


def r16_registered_names(x):
    """slide:p11-reserved-names (R3): a name under the organization's namespace is assigned by registering it. A namespaced
    name in required_claims is a registry row."""
    nss = {str(c.get('namespace')) for c in x.claims if c.get('namespace')}
    if not nss:
        return
    known = set()
    for c in x.claims:
        known |= {str(n) for n in full_names(c)}
    for t in x.adopted_tts():
        for n in t.get('required_claims') or []:
            n = str(n)
            if not any(n.startswith(ns.rstrip('/').rstrip('.')) for ns in nss):
                continue
            x.count('R16')
            if n not in known:
                x.add('R16', f"token_type {t['id']}", f'required_claims の {n} が台帳に無い（名前空間の下の名前は台帳への登録で割り当てる。'
                                                      'slide:p11-reserved-names）')


def r16_idp_limits(x):
    """slide:p03-custom-claim-injection (R3): the limit an IdP puts on the claims it adds (tools/claim_lint/idp_limits.yaml,
    read in the IdP's documentation) is part of the size budget: the custom claims carried in the token types of that IdP
    (key and max_bytes, max_items for an array) stay within it."""
    limits = _load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'idp_limits.yaml')).get('idps') or {}
    customs = coverage.custom_claims(x.claims, x.catalog_dir)
    for ent in x.idps:
        lim = (limits.get(ent['name']) or {}).get('custom_claims_bytes')
        if ent.get('kind') == coverage.SELF_BUILT or not isinstance(lim, dict):
            continue
        tts = [t.get('id') for t in x.adopted_tts() if t.get('id') in (ent['token_types'] or set())] \
            if ent['token_types'] is not None else [t.get('id') for t in x.adopted_tts() if t.get('kind') in IDP_ISSUED]
        for tid in tts:
            rows = [c for c in customs if tid in (c.get('carried_in') or [])]
            if not rows:
                continue
            x.count('R16')
            total, unknown = 0, []
            for c in rows:
                mb = c.get('max_bytes')
                if not isinstance(mb, int):
                    unknown.append(c.get('id'))
                    continue
                n = c.get('max_items') if c.get('shape') == 'array' and isinstance(c.get('max_items'), int) else 1
                total += len(str(c.get('namespace') or '') + str(c.get('name') or '')) + mb * n
            if total > lim['value']:
                x.add('R16', f"token_type {tid}", f"IdP {ent['name']} が足す独自クレームの合計（名前と max_bytes から {total} バイト）が、"
                                                  f"その IdP の上限 {lim['value']} バイトを超える（{lim.get('source', {}).get('url', '')}）。"
                                                  '載せるか問い合わせるかを見直す（slide:p03-custom-claim-injection）')


# ------------------------------------------------------------------ R17: claims
def r17_cnf(x):
    """slide:p02-keys-events-identity-assurance (R6): RFC 7800 §3.1 — the cnf value MUST represent only a single
    proof-of-possession key. A token type carries at most one confirmation method under cnf, and cnf is not an array."""
    per = {}
    for c in x.adopted_claims():
        p = [str(v) for v in c.get('path') or []]
        top = c.get('name') == 'cnf' and not c.get('namespace')
        under = len(p) >= 2 and p[0] == 'cnf' and p[-1] in CNF_METHODS
        if top:
            x.count('R17')
            if c.get('shape') == 'array':
                x.add('R17', c.get('id'), 'cnf が配列。cnf は 1 つの鍵だけを表す（RFC 7800 §3.1）')
        if under:
            for tid in c.get('carried_in') or []:
                per.setdefault(tid, []).append(c)
    for tid, rows in per.items():
        x.count('R17')
        if len({str((c.get('path') or [])[-1]) for c in rows}) >= 2:
            x.add('R17', f"token_type {tid}", f"cnf に確認の方法が 2 つ以上ある（{'・'.join(c.get('id') for c in rows)}）。cnf は 1 つの鍵だけを"
                                              '表す（RFC 7800 §3.1）。別の鍵が要るなら別のクレーム名にする')


def r17_verified_claims(x):
    """slide:p02-keys-events-identity-assurance (R4): OpenID Connect for Identity Assurance 1.0 §5.1 — verified claims go in
    the verified_claims container so that an RP does not process unverified claims as verified. A claim whose value was
    identity-proofed (identity_verified: true) sits under verified_claims; a person's attribute (OpenID Connect Core 1.0
    §5.1) used for authorization or as an identifier says whether it was."""
    for c in x.adopted_claims():
        p = [str(v) for v in c.get('path') or []]
        inside = 'verified_claims' in p
        if c.get('identity_verified') is True:
            x.count('R17')
            if not inside:
                x.add('R17', c.get('id'), f"本人確認で確かめた値（identity_verified: true）の {c.get('name')} を、verified_claims の外に置いている。"
                                          '確認済みの属性は verified_claims で運び、未確認の同じ名前と区別させる（OpenID Connect for Identity '
                                          'Assurance 1.0 §5.1）')
        elif (c.get('name') in IDENTITY_ATTRS and not c.get('namespace') and not inside
              and c.get('usage') in AUTHZ_OR_ID):
            x.count('R17')
            if c.get('identity_verified') is None:
                x.add('R17', c.get('id'), f"人の属性 {c.get('name')} を usage {c.get('usage')} に使うのに、identity_verified（本人確認で確かめた"
                                          '値か）が無い。確かめた値なら verified_claims で運ぶ（slide:p02-keys-events-identity-assurance）')


def r17_affiliation_source(x):
    """slide:p03-keycloak-aud-lightweight (R3): organization membership comes from an authoritative source, not from the
    domain of the e-mail address. Reads verification_method and source_system of claims used for authorization or as
    identifiers: a sentence that derives the value from the mail domain, without a word that refuses it."""
    for c in x.adopted_claims():
        if c.get('usage') not in AUTHZ_OR_ID:
            continue
        texts = [str(c.get(k) or '') for k in ('verification_method', 'source_system')]
        if not any(texts):
            continue
        x.count('R17')
        for s in [s for t in texts for s in re.split(r'[。\n]', t)]:
            m = MAIL_DOMAIN.search(s)
            if m and not NOT_FROM_EN.search(s) and not NOT_FROM_JA.search(CLAUSE_END.split(s[m.end():], maxsplit=1)[0]):
                x.add('R17', c.get('id'), f'値をメールアドレスのドメインから付けている：「{s.strip()[:60]}」。所属は確かな情報源（人事・契約の'
                                          'システム）から付ける（slide:p03-keycloak-aud-lightweight）')
                break


def r17_access_context(x):
    """slide:p06-access-context (R2): a value of the access context (IP, network, device, location) in a token is the value
    at authentication: its name says so (auth_ip, not ip) and not_meaning says what it does not mean. A name an IdP
    product defines (Entra's ipaddr) cannot be renamed: it still says what it does not mean."""
    for c in x.adopted_claims():
        n = str(c.get('name') or '')
        if not ACCESS_CTX.search(n):
            continue
        x.count('R17')
        miss = []
        if not c.get('idp_defined') and not AUTH_TIME_WORD.search(n):
            miss.append('名前に認証時の値と分かる語（auth_ip など）')
        if _empty(c.get('not_meaning')):
            miss.append('not_meaning（今どこから来たかではない）')
        if miss:
            x.add('R17', c.get('id'), f"アクセス元の値 {n} に {'・'.join(miss)} が無い。トークンの値は認証した時点のもの（slide:p06-access-context）")


def r17_owner_source(x):
    """slide:p11-ownership (R2): the owner of a claim is the department of its authoritative source (SP 800-162 §3.2.2.6 on
    the slide). The organization's claims name both (owner, source_system)."""
    for c in x.claims:
        if not _org(c):
            continue
        x.count('R17')
        miss = [k for k in ('owner', 'source_system') if _empty(c.get(k))]
        if miss:
            x.add('R17', c.get('id'), f"組織の名前空間のクレームに {'・'.join(miss)} が無い。意味・値・鮮度に責任を持つ、権威ある情報源の部門を"
                                      '書く（slide:p11-ownership）')


def r17_shape(x):
    """slide:p04-design-checklist (R6) 「形」: several values are a JSON array, not one concatenated string. A space-
    delimited string is scope only (RFC 8693 §4.2, RFC 9068 §2.2.3); a list claim (roles, groups, entitlements, amr) is not a
    single string. A name an IdP product defines (Entra's scp) is the product's."""
    for c in x.adopted_claims():
        if c.get('idp_defined'):
            continue
        n = c.get('name')
        if c.get('shape') == 'space_delimited' and n != 'scope':
            x.count('R17')
            x.add('R17', c.get('id'), f'{n} を空白区切りの 1 つの文字列にしている。空白区切りは scope だけ。複数の値は JSON の配列にする'
                                      '（スライド 61 の「形」）')
        elif n in MULTI_NAMES:
            x.count('R17')
            if c.get('shape') == 'single' and c.get('type') == 'string':
                x.add('R17', c.get('id'), f'{n} を 1 つの文字列（shape single）にしている。複数の値は連結せず JSON の配列にする（スライド 61 の「形」）')


# ================================================================== core pass 3 (#3, #6, 2026-12-21): R18-R19
# research/template-design/core-pass3.md. Both warn. Pilots B and C are frozen records: R18-R19 are in their rules_not_run.
SEV.update({'R18': WARN, 'R19': WARN})
# a role that is everyone, not a set of operators (compared whole, after strip and lower: no free text is parsed)
EVERYONE = ('*', 'all', 'everyone', 'anyone', 'any', '全員', '誰でも')
COLLISION_WORD = {'overwritten': 'マッパー・フックの値でトークンの値が上書きされる（受け手が読む意味が変わる）',
                  'ignored': 'フックの値が捨てられ、IdP の値のまま（独自クレームは黙って出ない）'}
BASIS_WORD = {'measured': '実測', 'documented': '文書', 'source': 'ソースの読み'}


def _custom_tts(x, ent, customs):
    """The adopted token types of the IdP entry that carry one of the custom claims (the claims its hook or mapper adds)."""
    if ent['token_types'] is not None:
        tts = [t.get('id') for t in x.adopted_tts() if t.get('id') in ent['token_types']]
    else:
        tts = [t.get('id') for t in x.adopted_tts() if t.get('kind') in IDP_ISSUED]
    return [tid for tid in tts if any(tid in (c.get('carried_in') or []) for c in customs)]


# ------------------------------------------------------------------ R18: who can change the issuance configuration
def r18_config_writers(x):
    """slide:p11-ownership (R3): only the issuer's operators change the issuance configuration (the mappers, hooks and
    claim settings that decide what the tokens carry). Who can change it is decided by the IdP's administrative roles and by
    the CODEOWNERS of the repository that keeps the configuration as code, not by the registry rows: an IdP entry whose
    tokens carry custom claims names them in idp[].config_writers (roles and codeowners_path). A role that is everyone
    ('*', all, 全員) is reported. Whether the roles really belong to the issuer's operators, and whether the CODEOWNERS file
    says what the design says, are not checked (the review and the repository's own settings)."""
    customs = coverage.custom_claims(x.claims, x.catalog_dir)
    for ent in x.idps:
        tts = _custom_tts(x, ent, customs)
        if not tts:
            continue  # no custom claim issued by this IdP: no claim configuration of the design to own
        x.count('R18')
        cw = ent['block'].get('config_writers') if isinstance(ent.get('block'), dict) else None
        target = ent['target']
        if not isinstance(cw, dict):
            x.add('R18', target, f"IdP {ent['name']} が独自クレームを載せる（{'・'.join(tts)}）のに、発行の設定（マッパー・フック・クレームの設定）を"
                                 '変えられる者（config_writers：IdP の管理のロール roles と、設定のコードの CODEOWNERS のパス codeowners_path）が無い。'
                                 '変えられるのを発行者の運用者だけにする（slide:p11-ownership）')
            continue
        roles = [str(r).strip() for r in cw.get('roles') or [] if str(r).strip()]
        miss = (['roles'] if not roles else []) + (['codeowners_path'] if _empty(cw.get('codeowners_path')) else [])
        if miss:
            x.add('R18', target, f"IdP {ent['name']} の config_writers に {'・'.join(miss)} が無い。発行の設定を変えられる IdP の管理のロールと、"
                                 '設定のコードの CODEOWNERS のパスを書く（slide:p11-ownership）')
        wide = [r for r in roles if r.lower() in EVERYONE]
        if wide:
            x.add('R18', target, f"IdP {ent['name']} の config_writers.roles に {'・'.join(wide)} がある。発行の設定を誰でも変えられる。"
                                 '発行者の運用者のロールに絞る（slide:p11-ownership）')


# ------------------------------------------------------------------ R19: a custom claim named like a reserved name of the IdP
def _collision_names(catalog_dir):
    """idp_reserved_collision of templates/catalog/issue_events.yaml: {IdP: (names, nested)} for the IdPs whose behaviour is
    written per name (by_name). The other IdPs are left to L34 (a list read in a primary source) or are unknown."""
    sec = (_load(os.path.join(catalog_dir, 'issue_events.yaml')) or {}).get('idp_reserved_collision') or {}
    out = {}
    for name, b in sec.items():
        if isinstance(b, dict) and b.get('result') == 'by_name' and isinstance(b.get('names'), dict):
            out[name] = (b['names'], b.get('nested'), b.get('version'))
    return out


def r19_reserved_collision(x):
    """slide:p02-check-before-creating (R6): check the IdP's reserved names and what it does on a collision. For an IdP
    whose behaviour the catalogue records per name (Keycloak 26.8.0: sub, azp, aud are overwritten by the mapper's value;
    jti, typ, exp, iss, scope are ignored with a warning in the log; measured on 2026-12-21), a claim the design adds (not
    the IdP's own claim, not a registered name used as registered) whose name, or the first part of its dotted name or
    path, is one of them is reported with that behaviour. Auth0 and Cognito are compared by L34 (their lists); Okta and Entra
    are unknown in the catalogue and are not compared."""
    table = _collision_names(x.catalog_dir)
    for ent in x.idps:
        if ent.get('kind') == coverage.SELF_BUILT or ent['name'] not in table:
            continue
        names, nested, version = table[ent['name']]
        scope = ent['token_types']
        for c in x.adopted_claims():
            if scope is not None and not scope & set(c.get('carried_in') or []):
                continue
            if c.get('idp_defined') or c.get('registered_ref') or c.get('decision') == '既定どおり':
                continue  # the IdP's own claim or a registered name used as registered: not a name the design made up
            x.count('R19')
            ns, n = c.get('namespace'), str(c.get('name') or '')
            full = (str(ns) + n) if ns else n
            path = [str(p) for p in c.get('path') or []]
            hit, how = None, None
            if full in names:
                hit, how = full, names[full]
            elif isinstance(nested, dict):
                head = full.split('.', 1)[0] if '.' in full else (path[0] if len(path) > 1 else None)
                if head in names:
                    hit, how = full, nested
            if hit:
                x.add('R19', c.get('id'), f"クレーム {hit} は IdP {ent['name']}（{version}）の予約名と衝突する：{COLLISION_WORD[how['result']]}"
                                          f"（{BASIS_WORD.get(how.get('basis'), '')}。templates/catalog/issue_events.yaml の idp_reserved_collision）。"
                                          '誤りにはならないので気づけない。組織の名前空間の名前にする（slide:p02-check-before-creating）')


RULES = [r11_unknown_kid, r11_key_rotation, r12_access_token, r12_txn_token, r12_jarm, r12_set_exp,
         r13_checklist, r13_vocabulary, r13_signing_key_scope, r13_header_encoding, r13_recompute_trigger,
         r13_ssf_correlation, r14_near_limit, r14_email_verified, r14_registered_name, r14_identifier_type,
         r14_may_vanish, r14_multi_idp_subject, r14_resource_indicator,
         r15_txn_questions, r15_delegation, r15_delegation_chain, r15_user_key,
         r16_fetch_failure, r16_txn_context, r16_non_human, r16_internal_token, r16_rt_rotation, r16_authorization_details,
         r16_registered_names, r16_idp_limits,
         r17_cnf, r17_verified_claims, r17_affiliation_source, r17_access_context, r17_owner_source, r17_shape,
         r18_config_writers, r19_reserved_collision]


class _Ctx(Ctx):
    def add(self, rule, target, message, severity=None):  # the R11-R14 severities live here, not in semantic.SEV
        self.findings.append(_F(rule, severity or SEV[rule], target, message))


def run(docs, profile, design_dir, root, catalog_dir, today=None, caps_path=None):
    x = _Ctx(docs, profile, design_dir, root, catalog_dir, today, caps_path)
    for r in RULES:
        r(x)
    return x.findings, x.checked
