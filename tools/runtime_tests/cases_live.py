# -*- coding: utf-8 -*-
"""Live cases: real Keycloak 26.8.0 tokens and a real Postgres 16, checked by the same reference receivers.

Run locally (not in CI): `python tools/runtime_tests/run.py --env live` (needs WSL Ubuntu-24.04 with Docker, or Docker
Desktop with JCG_DOCKER set to the docker executable; see templates/runtime/README.md). The containers run under the compose project jcg-issue8-runtime and are removed at the end.
Raw tokens are never written to the log; decoded claims of test users are.
"""
import json
import time

import psycopg
import requests

import contract
import db
import narrowing
import scenario_b as B
from golden import A_ISS, NS, Keys, changed, mint_sts, mint_txn, task_payload, txn_payload
from harness import case
from jose import b64e, decode_unverified, encode
from kc import KC, Env
from scenario_a import DESIGN, Bff, PgStore, SaasApi, load_design
from validator import Reject

DESIGN_ISS = {'t1': 'https://idp.example.com/realms/t1', 't2': 'https://idp.example.com/realms/t2'}
SHORT = {'lifetime': 20, 'skew': 2}    # 300 s and 30 s scaled by 1/15 (lifetime_revocation.md)


class LiveCtx:
    def __init__(self):
        self.env = Env()
        self.keys = Keys()   # test keys made in memory, for the variants re-signed from real tokens (never written)
        self.boot_s = self.env.up()
        self.issuer_map = {d: f'{KC}/realms/{t}' for t, d in DESIGN_ISS.items()}
        self.jwks = {f'{KC}/realms/{t}': self.env.jwks(t) for t in DESIGN_ISS}
        self.sub = {u: self.env.user_id(r, u) for r, u in (('t1', 'alice'), ('t1', 'carol'), ('t2', 'bob'))}
        self.pg_pw = db.setup(self.env, self.sub['alice'], self.sub['carol'], self.sub['bob'])
        self.pool = db.connect(self.env, 'app_rls', self.pg_pw['app_rls'])   # one pooled connection reused by every request

    def api(self, store=None, overrides=None):
        return SaasApi(self.jwks, store=store, issuer_map=self.issuer_map, overrides=overrides)

    def pg_api(self, overrides=None):
        return self.api(PgStore(self.pool), overrides)

    def at(self, realm, client, user, scope='openid'):
        return self.env.token(realm, client, user, scope)

    def close(self):
        try:
            self.pool.close()
        except Exception:  # noqa: BLE001 - the containers are removed anyway
            pass
        return self.env.down()


def new_ctx():
    return LiveCtx()


def claims_of(tok):
    return decode_unverified(tok)[1]


# ================================================================ scenario A with real Keycloak tokens
@case('golden_tokens#scenario-a-at', env='live', expected='Keycloak 26.8 がレルム t1 で発行した AT を参照の saas-api が受理する', title='実物の見本（シナリオ A）')
def live_golden(ctx, r):
    t = ctx.at('t1', 'saas-web', 'alice')
    api = ctx.pg_api()
    rows = r.accept('alice（t1）の AT で /t1 を一覧（Postgres の RLS つき）', lambda: api.list_invoices(t['access_token'], 't1', time.time()))
    r.add('t1 の行だけ', 'tenant_id がすべて t1', [x['tenant_id'] for x in rows or []], bool(rows) and all(x['tenant_id'] == 't1' for x in rows))
    h, c = decode_unverified(t['access_token'])
    r.add('ヘッダー', 'RS256・at+jwt', {k: h.get(k) for k in ('alg', 'typ')}, h.get('alg') == 'RS256' and h.get('typ') == 'at+jwt')
    r.add('ペイロードのクレーム名（記録）', '台帳の AT の行', sorted(c), True)


@case('negative_tests#typ-wrong', env='live', expected='Keycloak の ID トークンを API に送ると typ-mismatch', title='実物の ID トークン')
def live_idt(ctx, r):
    t = ctx.at('t1', 'saas-web', 'alice')
    h, _ = decode_unverified(t['id_token'])
    r.reject(f'ID トークン（ヘッダーの typ={h.get("typ")!r}）を /t1 に送る', lambda: ctx.api().list_invoices(t['id_token'], 't1', time.time()), 'typ-mismatch')


@case('negative_tests#tenant-mismatch', env='live', expected='実物のトークンで、別テナント・他テナントを名乗るマッパー・配列のテナントを拒否', title='実物のテナントの食い違い')
def live_tenant(ctx, r):
    api, now = ctx.api(), time.time()
    bob = ctx.at('t2', 'saas-web', 'bob')['access_token']
    r.reject('bob（t2）の AT で /t1', lambda: api.list_invoices(bob, 't1', now, {'X-Tenant': 't1'}), 'tenant-path-mismatch')
    rogue = ctx.at('t2', 'rogue-web', 'bob')['access_token']
    r.add('t2 のマッパーが出した tenant_id（記録）', 't1', claims_of(rogue)['https://claims.example.com/'].get('tenant_id'), True)
    r.reject('t2 の管理者のマッパーで tenant_id=t1 にした AT で /t1（ケーススタディ A8）', lambda: api.list_invoices(rogue, 't1', now), 'tenant-iss-mismatch')
    multi = ctx.at('t1', 'saas-multi', 'alice')['access_token']
    r.reject('tenant_id が配列の AT（ケーススタディ A12）', lambda: api.list_invoices(multi, 't1', now), 'claim-type')
    r.accept('bob の AT で /t2（正規）', lambda: api.list_invoices(bob, 't2', now))


@case('negative_tests#missing-required-claim', env='live', expected='軽量アクセストークン（名前空間が落ちる）を missing-claim で拒否', title='実物の軽量アクセストークン')
def live_light(ctx, r):
    t = ctx.at('t1', 'saas-light', 'alice')['access_token']
    r.add('軽量アクセストークンのクレーム名（記録）', '名前空間・aud・sub が無い', sorted(claims_of(t)), 'https://claims.example.com/' not in claims_of(t))
    r.reject('軽量アクセストークンで /t2、X-Tenant: t2（ケーススタディ A11）', lambda: ctx.api().list_invoices(t, 't2', time.time(), {'X-Tenant': 't2'}),
             ('missing-claim', 'aud-mismatch'))


@case('negative_tests#untrusted-key', env='live', expected='レルム t1 の署名鍵は t2 の JWKS に無い（テナント単位の鍵）', title='実物の鍵の分離')
def live_keys(ctx, r):
    k1 = {k['kid'] for k in ctx.env.jwks('t1')['keys']}
    k2 = {k['kid'] for k in ctx.env.jwks('t2')['keys']}
    kid = decode_unverified(ctx.at('t1', 'saas-web', 'alice')['access_token'])[0]['kid']
    r.add('t1 の AT の kid', 't1 の JWKS にあり、t2 の JWKS に無い', {'in_t1': kid in k1, 'in_t2': kid in k2}, kid in k1 and kid not in k2)
    r.add('t1 と t2 の JWKS の共通の kid', '0 件', sorted(k1 & k2), not (k1 & k2))


@case('negative_tests#bola-other-owner', env='live', lint=['L3'], expected='Postgres で持ち主（owner_sub = sub）を照合し、同じテナントの他人の請求書は not-found', title='実物の BOLA')
def live_bola(ctx, r):
    api, now = ctx.pg_api(), time.time()
    t = ctx.at('t1', 'saas-web', 'alice')['access_token']
    r.accept('alice が自分の請求書 2', lambda: api.get_invoice(t, 't1', 2, now))
    r.reject('alice が carol の請求書 3（同じ t1）', lambda: api.get_invoice(t, 't1', 3, now), 'not-found')
    r.reject('alice が t2 の請求書 1', lambda: api.get_invoice(t, 't1', 1, now), 'not-found')


@case('consumer_contract#issued-claims-present', env='live', expected='実物の AT に、台帳で AT に載ると宣言した採用の独自クレームが全部ある', title='実物の黙った欠落')
def live_present(ctx, r):
    _, claims = load_design(DESIGN)
    c = claims_of(ctx.at('t1', 'saas-web', 'alice')['access_token'])
    m = contract.issued_claims_missing(c, list(claims.values()), 'AT')
    r.add('saas-web の AT', '欠落 0', m, not m)
    c = claims_of(ctx.at('t1', 'saas-light', 'alice')['access_token'])
    m = contract.issued_claims_missing(c, list(claims.values()), 'AT')
    r.add('saas-light（軽量アクセストークン）の AT', '欠落を検出', m, bool(m))


@case('consumer_contract#type-shape-match', env='live', lint=['L61'], expected='実物の AT が issuer 適合のスキーマに合う', title='実物の型と形')
def live_shape(ctx, r):
    import os
    c = claims_of(ctx.at('t1', 'saas-web', 'alice')['access_token'])
    c['iss'] = DESIGN_ISS['t1']  # the schema does not pin iss; kept for the record
    e = contract.schema_errors(c, os.path.join(DESIGN, 'schemas', 'AT.issuer.schema.json'))
    r.add('saas-web の AT と AT.issuer.schema.json', 'スキーマの誤り 0', e, not e)


# ================================================================ exchange (corp realm, the casestudy measurement)
AUD_SCOPES = {'aud-orders': 'orders', 'aud-invoices': 'invoices', 'aud-mcp': 'mcp-tools'}
DELAY = 3
KC_HOP = {'aud_replacement': True, 'aud': ['invoices']}   # mcp-tools exchanges for invoices only (the hop of the measurement)


@case('negative_tests#exchange-narrowing', env='live', expected='Keycloak 26.8 の交換で、元のトークンに無い orders 宛てが出ることを再現し、検査が指摘する。invoices だけへの交換は aud・scope・独自クレームの指摘 0、exp の延長は指摘する',
      title='交換で絞られているか（Keycloak 26.8）')
def live_exchange(ctx, r):
    sub = ctx.env.token('corp', 'portal', 'carol', 'openid aud-mcp')['access_token']
    sc = claims_of(sub)
    time.sleep(DELAY)  # the tool exchanges a few seconds after the user's token was issued, as in a real call chain
    keep = ('aud', 'scope', 'exp', 'iat', 'azp', 'act', 'https://claims.example.com/')
    r.add('元のトークン（subject_token）', '記録', {k: sc.get(k) for k in keep}, True)
    probes = {'narrow_to_invoices': dict(audience='invoices', scope='aud-invoices'), 'audience_not_in_scope': dict(audience='invoices'),
              'audience_not_configured': dict(audience='orders-admin'), 'scope_not_granted': dict(scope='aud-orders'), 'no_audience_no_scope': {}}
    out = {}
    for name, kw in probes.items():
        st, j = ctx.env.exchange('corp', 'mcp-tools', sub, **kw)
        dc = claims_of(j['access_token']) if st == 200 else {}
        out[name] = (st, dc, j.get('error_description') if st != 200 else None)
        f = narrowing.check(sc, dc, KC_HOP, audience_scopes=AUD_SCOPES) if st == 200 else []
        r.add(f'交換 {name}（{kw}）', '記録', {'status': st, 'aud': dc.get('aud'), 'scope': dc.get('scope'), 'has_act': 'act' in dc,
                                              'exp_minus_subject_exp': (dc['exp'] - sc['exp']) if dc else None, 'error': out[name][2], 'findings': f}, True)
    st, dc, _ = out['scope_not_granted']
    f = narrowing.check(sc, dc, KC_HOP, audience_scopes=AUD_SCOPES)
    r.add('ケーススタディと同じ条件（scope=aud-orders）で orders 宛てが出る', 'aud に orders を含む（再現）', dc.get('aud'), 'orders' in (dc.get('aud') or []))
    r.add('その交換を検査が「上流を超えた」と指摘する', '指摘あり', f, any('orders' in x for x in f))
    st, dc, _ = out['narrow_to_invoices']
    f = [x for x in narrowing.check(sc, dc, KC_HOP, audience_scopes=AUD_SCOPES) if not x.startswith('exp')]
    r.add('invoices だけへの交換（aud・scope・独自クレーム）', '指摘 0', f, not f)
    fe = [x for x in narrowing.check(sc, dc, KC_HOP, audience_scopes=AUD_SCOPES) if x.startswith('exp')]
    r.add(f'invoices だけへの交換の exp（元のトークンの {DELAY} 秒後に交換）', '寿命の延長を指摘する（交換の時刻から 300 秒の新しい exp）',
          {'exp_minus_subject_exp': dc['exp'] - sc['exp'], 'findings': fe}, bool(fe) and dc['exp'] - sc['exp'] >= DELAY - 1)
    r.add('元のトークンに act が無く、交換の結果にも act が無い（標準の交換 V2 の既定）', 'act なし', 'act' in dc, 'act' not in dc)


@case('negative_tests#disabled-subject-exchange', env='live', expected='無効にした利用者のトークンを交換しても新しいトークンが出ない', title='無効にした利用者の交換')
def live_disabled_exchange(ctx, r):
    sub = ctx.env.token('corp', 'portal', 'dave', 'openid aud-mcp')['access_token']
    st, _ = ctx.env.exchange('corp', 'mcp-tools', sub, audience='invoices', scope='aud-invoices')
    r.add('無効にする前の交換', '200', st, st == 200)
    ctx.env.set_user('corp', 'dave', enabled=False)
    try:
        st, j = ctx.env.exchange('corp', 'mcp-tools', sub, audience='invoices', scope='aud-invoices')
        r.add('dave を無効にした後、同じ subject_token で交換', '400 番台（トークンが出ない）', {'status': st, 'error': j.get('error'), 'description': j.get('error_description')},
              400 <= st < 500 and 'access_token' not in j)
    finally:
        ctx.env.set_user('corp', 'dave', enabled=True)


# ================================================================ attacks derived from real Keycloak tokens (#8 GAPS (1))
# Each case starts from a token Keycloak 26.8.0 issued in this run and changes ONE thing:
#  - unsigned variants (alg=none) keep the real header members and the real payload bytes and go to the receiver that
#    trusts the realm's real JWKS;
#  - re-signed variants take the real payload, set iss to the design's issuer (https://idp.example.com/realms/t1, which
#    contains `example`) and are signed with a test key made in memory (golden.Keys, kid t1-rs256), and go to a receiver
#    that trusts only that test key (and the same Postgres): the unchanged re-signed token is accepted, so a rejection can
#    only come from the one change (golden_tokens.md 1.);
#  - the time checks use the real token unchanged and move the receiver's clock (`now`), except the lifetime case,
#    where the realm's own setting is changed.
# Scenario B: Keycloak issues neither Txn-Tokens nor act (standard token exchange V2, observed below); the TXN and
# TASK_AT are minted by the reference TTS / STS from the subject of a real corp token, signed with test keys
# (tts-es256, sts-es256) under https://tts.corp.example.com / https://sts.corp.example.com.
def _test_api(ctx):
    return SaasApi(ctx.keys.jwks_a(), store=PgStore(ctx.pool))


def _resign(ctx, token, change=None):
    h, p = decode_unverified(token)
    p = dict(p, iss=A_ISS['t1'])
    if change:
        p = change(p)
    return encode({'alg': 'RS256', 'typ': h.get('typ'), 'kid': ctx.keys.t1.kid}, p, key=ctx.keys.t1)


def _unsigned(token, header):
    _, payload_seg, _ = token.split('.')
    return b64e(json.dumps(header, separators=(',', ':')).encode()) + '.' + payload_seg + '.'


@case('negative_tests#alg-none', env='live', expected='実物の AT のヘッダーを alg=none（大小の変種・alg の欠落）にし、署名を外したものを alg-not-allowed で拒否',
      title='alg=none（実物の AT から）')
def live_alg_none(ctx, r):
    api, now = ctx.pg_api(), time.time()
    tok = ctx.at('t1', 'saas-web', 'alice')['access_token']
    h, _ = decode_unverified(tok)
    r.accept('元の AT（Keycloak の署名、RS256）', lambda: api.list_invoices(tok, 't1', now))
    for alg in ('none', 'None', 'NONE'):
        t = _unsigned(tok, dict(h, alg=alg))
        r.reject(f'alg={alg}、署名なし（ペイロードは Keycloak が出したバイト列のまま、kid も実物）', lambda t=t: api.list_invoices(t, 't1', now), 'alg-not-allowed')
    hh = {k: v for k, v in h.items() if k != 'alg'}
    _, p_seg, sig = tok.split('.')
    t = b64e(json.dumps(hh, separators=(',', ':')).encode()) + '.' + p_seg + '.' + sig
    r.reject('alg を消した（署名は Keycloak のまま）', lambda: api.list_invoices(t, 't1', now), 'alg-not-allowed')
    t = encode(dict(h, alg='none', kid=ctx.keys.t1.kid), dict(decode_unverified(tok)[1], iss=A_ISS['t1']))
    r.reject('iss を台帳の発行者（example）にし、alg=none で試験用の鍵の受け手に送る', lambda: _test_api(ctx).list_invoices(t, 't1', now), 'alg-not-allowed')


@case('negative_tests#aud-wrong', env='live', expected='Keycloak が別の API（report-api）宛てに出した AT と、実物の AT の aud だけを変えて試験用の鍵で署名し直したものを aud-mismatch で拒否',
      title='aud の誤り（実物の AT から）')
def live_aud(ctx, r):
    api, now = ctx.pg_api(), time.time()
    other = ctx.at('t1', 'report-web', 'alice')['access_token']
    r.add('report-web の AT の aud（記録）', 'report-api', claims_of(other).get('aud'), claims_of(other).get('aud') == 'report-api')
    r.reject('同じレルム t1 で Keycloak が report-api 宛てに出した AT（署名は正しい）を saas-api に送る', lambda: api.list_invoices(other, 't1', now), 'aud-mismatch')
    tok = ctx.at('t1', 'saas-web', 'alice')['access_token']
    test_api = _test_api(ctx)
    good = _resign(ctx, tok)
    r.add('署名し直した AT の iss', 'example を含む', claims_of(good)['iss'], 'example' in claims_of(good)['iss'])
    r.accept('実物の AT を試験用の鍵で署名し直しただけ（aud は saas-api のまま）', lambda: test_api.list_invoices(good, 't1', now))
    for aud in ('saas-web', 'account', ['other-api'], ['saas-web', 'account'], 'SAAS-API', 'saas-api-admin'):
        t = _resign(ctx, tok, lambda p, aud=aud: dict(p, aud=aud))
        r.reject(f'aud={aud!r} だけを変えた', lambda t=t: test_api.list_invoices(t, 't1', now), 'aud-mismatch')
    t = _resign(ctx, tok, lambda p: dict(p, aud=['saas-api', 'account']))
    r.accept('aud=["saas-api","account"]（配列に saas-api を含む。正規）', lambda: test_api.list_invoices(t, 't1', now))


@case('negative_tests#expired', env='live', expected='実物の AT を exp＋ずれ 30 秒を過ぎた時刻に expired で拒否（境界までは受理）。レルムの寿命を 400 秒にした AT を lifetime-too-long で拒否',
      title='期限切れ（実物の AT）')
def live_expired(ctx, r):
    api = ctx.pg_api()
    tok = ctx.at('t1', 'saas-web', 'alice')['access_token']
    c = claims_of(tok)
    r.add('実物の AT の exp − iat（記録）', '300 秒', c['exp'] - c['iat'], c['exp'] - c['iat'] == 300)
    r.accept('受け手の時計を exp＋30 秒に進める（受け入れの上限の境界）', lambda: api.list_invoices(tok, 't1', c['exp'] + 30))
    r.reject('受け手の時計を exp＋31 秒に進める', lambda: api.list_invoices(tok, 't1', c['exp'] + 31), 'expired')
    old = ctx.env.set_realm('t1', accessTokenLifespan=400)
    try:
        long = ctx.at('t1', 'saas-web', 'alice')['access_token']
    finally:
        ctx.env.set_realm('t1', accessTokenLifespan=old['accessTokenLifespan'])
    lc = claims_of(long)
    r.add('レルム t1 の Access Token Lifespan を 400 秒にした後の AT の exp − iat（ケーススタディ A14）', '400 秒', lc['exp'] - lc['iat'], lc['exp'] - lc['iat'] == 400)
    r.reject('その AT を発行の直後に使う（台帳の寿命の上限は 300 秒）', lambda: api.list_invoices(long, 't1', lc['iat'] + 1), 'lifetime-too-long')
    t = _resign(ctx, tok, lambda p: dict(p, exp=str(p['exp'])))
    r.reject('実物の AT の exp だけを文字列にし、試験用の鍵で署名し直した', lambda: _test_api(ctx).list_invoices(t, 't1', c['iat'] + 1), 'claim-type')


def _corp_subject(ctx):
    """A real Keycloak token of the corp realm (portal, carol) and its decoded claims: the subject the TTS / STS start from."""
    tok = ctx.env.token('corp', 'portal', 'carol', 'openid aud-mcp')['access_token']
    return tok, claims_of(tok)


def _txn_from(c, now):
    p = txn_payload(now=int(now))
    p.update(sub=c['sub'], txn='txn-' + c['jti'].rsplit(':', 1)[-1][:8])
    return p


@case('negative_tests#nested-act', env='live', expected='Keycloak 26.8 の交換は act を出さない（記録）。実物の交換の結果から作った TASK_AT で、入れ子の act に特権の主体を入れても権限は増えず、入れ子の act があること自体では拒否しない',
      lint=['L12'], title='入れ子の act（実物の交換から）')
def live_nested_act(ctx, r):
    sub_tok, _ = _corp_subject(ctx)
    st, j = ctx.env.exchange('corp', 'mcp-tools', sub_tok, audience='invoices', scope='aud-invoices')
    xc = claims_of(j['access_token']) if st == 200 else {}
    r.add('mcp-tools が invoices 宛てに交換（標準の交換 V2）', '200、act なし（記録）', {'status': st, 'aud': xc.get('aud'), 'has_act': 'act' in xc}, st == 200 and 'act' not in xc)
    svc = requests.post(f'{KC}/realms/corp/protocol/openid-connect/token', data={
        'grant_type': 'client_credentials', 'client_id': 'mcp-tools', 'client_secret': ctx.env.secret['mcp-tools']}, timeout=10).json()['access_token']
    resp = requests.post(f'{KC}/realms/corp/protocol/openid-connect/token', data={
        'grant_type': 'urn:ietf:params:oauth:grant-type:token-exchange', 'client_id': 'mcp-tools', 'client_secret': ctx.env.secret['mcp-tools'],
        'subject_token': sub_tok, 'subject_token_type': 'urn:ietf:params:oauth:token-type:access_token',
        'actor_token': svc, 'actor_token_type': 'urn:ietf:params:oauth:token-type:access_token', 'audience': 'invoices',
        'scope': 'aud-invoices'}, timeout=10)
    body = resp.json()
    obs = {'status': resp.status_code, 'error': body.get('error'), 'description': body.get('error_description'),
           'has_act': 'act' in claims_of(body['access_token']) if 'access_token' in body else None}
    r.add('actor_token（mcp-tools のサービスアカウントの AT）を付けた交換（記録）', '記録（act が出るか）', obs, True)
    now = time.time()
    base = dict(task_payload(now=int(now)), sub=xc['sub'], jti=xc['jti'])
    base[NS] = dict(base[NS], user_id=xc['sub'])
    inv = B.Invoices(ctx.keys.jwks_b(), approvals={'appr-1': 'active'})
    inv.owners = {'inv-1': xc['sub']}
    body = {'invoice': 'inv-1', 'amount': 120000, 'creditor': 'JP00-1234-5678'}
    r.add('STS が作った TASK_AT の iss・sub', 'iss に example、sub は Keycloak の carol', {'iss': base['iss'], 'sub_from_keycloak': base['sub'] == xc['sub']},
          'example' in base['iss'] and base['sub'] == xc['sub'])
    r.accept('正規の連鎖（invoice-mcp ← agent:expense）', lambda: inv.pay(mint_sts(ctx.keys, base), body, B.D.mcp, now))
    adm = changed(changed(base, ['act', 'act', 'sub'], 'admin-console'), ['scope'], 'invoices.pay invoices.refund')
    r.reject('入れ子の act.act.sub を admin-console にし、scope に invoices.refund を足して返金', lambda: inv.refund(mint_sts(ctx.keys, adm), body, B.D.mcp, now), 'actor-not-allowed')
    out = r.accept('同じトークンで支払い（入れ子の act は判断に使わないので、拒否もしない）', lambda: inv.pay(mint_sts(ctx.keys, adm), body, B.D.mcp, now))
    r.add('その支払いの今の代理者', '最も外側の act.sub（invoice-mcp）', (out or {}).get('actor'), (out or {}).get('actor') == B.D.mcp)
    p = changed(base, ['act'], {'sub': 'admin-console', 'act': {'sub': 'invoice-mcp', 'act': {'sub': 'agent:expense'}}})
    r.reject('最も外側を admin-console にし、invoice-mcp を内側に入れた', lambda: inv.pay(mint_sts(ctx.keys, p), body, B.D.mcp, now), 'actor-mismatch')
    p = changed(base, ['act', 'act', 'act'], {'sub': 'x', 'act': {'sub': 'y'}})
    r.reject('委任の連鎖の深さ 4（max_delegation_depth 3）', lambda: inv.pay(mint_sts(ctx.keys, p), body, B.D.mcp, now), 'delegation-too-deep')


@case('negative_tests#req-wl-changed', env='live', expected='実物の corp の利用者から TTS が作った Txn-Token の req_wl だけを変えたものを拒否（署名そのままの改ざんは bad-signature、TTS が別の要求者で発行したものは req-wl-not-allowed）',
      title='req_wl だけを変えた（実物の利用者から）')
def live_req_wl(ctx, r):
    _, c = _corp_subject(ctx)
    now = time.time()
    p = _txn_from(c, now)
    led = B.Ledger(ctx.keys.jwks_b())
    led.record_start(p)
    good = mint_txn(ctx.keys, p)
    r.add('TXN の sub・iss', 'sub は Keycloak の carol、iss に example', {'sub_from_keycloak': p['sub'] == c['sub'], 'iss': p['iss']},
          p['sub'] == c['sub'] and 'example' in p['iss'])
    r.accept('正規の TXN を ledger に', lambda: led.accept({'Txn-Token': good}, {'operation': 'ledger.read'}, B.D.ledger_peer, now))
    h, _, s = good.split('.')
    tampered = h + '.' + b64e(json.dumps(changed(p, ['req_wl'], 'spiffe://corp.example.com/orders'), separators=(',', ':')).encode()) + '.' + s
    r.reject('req_wl だけを書き換えた（署名はそのまま）', lambda: led.accept({'Txn-Token': tampered}, {'operation': 'ledger.read'}, B.D.ledger_peer, now), 'bad-signature')
    q = changed(p, ['req_wl'], 'spiffe://corp.example.com/orders')
    r.reject('TTS が req_wl=orders で発行した', lambda: led.accept({'Txn-Token': mint_txn(ctx.keys, q)}, {'operation': 'ledger.read'}, B.D.ledger_peer, now), 'req-wl-not-allowed')
    orders = B.Orders(ctx.keys.jwks_b())
    r.accept('orders（H9）：正規の TXN', lambda: orders.accept({'Txn-Token': good}, orders.peer, now))
    r.reject('orders（H9）：req_wl だけを書き換えた', lambda: orders.accept({'Txn-Token': tampered}, orders.peer, now), 'bad-signature')


@case('negative_tests#tctx-mismatch', env='live', expected='実物の corp の利用者から TTS が作った Txn-Token で、本文の操作が tctx と食い違う要求を拒否', lint=['L11'],
      title='本文と tctx の食い違い（実物の利用者から）')
def live_tctx(ctx, r):
    _, c = _corp_subject(ctx)
    now = time.time()
    p = _txn_from(c, now)
    led = B.Ledger(ctx.keys.jwks_b())
    led.record_start(p)
    t = mint_txn(ctx.keys, p)
    r.accept('本文の operation=ledger.read、tctx も ledger.read（正規）', lambda: led.accept({'Txn-Token': t}, {'operation': 'ledger.read'}, B.D.ledger_peer, now))
    r.reject('本文の operation=ledger.post、tctx は ledger.read', lambda: led.accept({'Txn-Token': t}, {'operation': 'ledger.post'}, B.D.ledger_peer, now), 'tctx-body-mismatch')
    q = dict(p, tctx={'operation': 'ledger.post'})
    led.record_start(q)
    r.reject('tctx.operation=ledger.post（scope は ledger.read）', lambda: led.accept({'Txn-Token': mint_txn(ctx.keys, q)}, {'operation': 'ledger.post'}, B.D.ledger_peer, now), 'tctx-scope-mismatch')
    q = dict(p, tctx={'operation': 'ledger.read', 'amount': 1})
    led.record_start(q)
    r.reject('tctx に語彙に無い項目（amount）', lambda: led.accept({'Txn-Token': mint_txn(ctx.keys, q)}, {'operation': 'ledger.read'}, B.D.ledger_peer, now), 'tctx-shape')


# ================================================================ lifetime and revocation (shortened lifetime, lifetime_revocation.md)
def _short_api(ctx):
    return ctx.pg_api(overrides={'max_lifetime': SHORT['lifetime'], 'max_clock_skew': SHORT['skew']})


def _drive(ctx, api, bff, tenant, t_revoke, until, on_tick=None, step=1.0):
    """Call the API through the BFF every `step` seconds until `until` (monotonic deadline); return the event list."""
    events = []
    while time.time() < until:
        now = time.time()
        try:
            rows = bff.call(api, tenant, now, issued_at=bff.issued or now)
            events.append((round(now - t_revoke, 2), 'ok', len(rows)))
            if on_tick:
                on_tick(now, events)
        except Reject as e:
            events.append((round(now - t_revoke, 2), e.code, e.detail[:80]))
            if e.code == 'bff-session-ended':
                break
        time.sleep(step)
    return events


@case('negative_tests#revoked-token-rejected', env='live', expected='IdP 側でセッションを消した・利用者を無効にした後、BFF の次のリフレッシュが失敗して BFF のセッションが終わる（縮めた上限 22 秒以内）。盗まれた AT も exp＋ずれの後は拒否',
      title='IdP 側の失効と BFF のセッション')
def live_revoked(ctx, r):
    old = ctx.env.set_realm('t1', accessTokenLifespan=SHORT['lifetime'])
    bound = SHORT['lifetime'] + SHORT['skew']
    try:
        for how in ('admin_logout', 'user_disabled'):
            api = _short_api(ctx)
            tr = ctx.at('t1', 'saas-web', 'alice')
            t_issue = time.time()
            bff = Bff(tr, lambda rt: ctx.env.refresh('t1', 'saas-web', rt), SHORT['lifetime'])
            bff.issued = t_issue
            time.sleep(3)
            if how == 'admin_logout':
                ctx.env.admin('POST', f"t1/users/{ctx.sub['alice']}/logout")
            else:
                ctx.env.set_user('t1', 'alice', enabled=False)
            t_rev = time.time()
            stolen = tr['access_token']
            t_use = time.time()   # right after the revocation, before the AT's exp (issued 3 s earlier, lifetime 20 s)
            r.accept(f'{how}：取り消しの直後（発行から {t_use - t_issue:.1f} 秒）に、盗まれた AT（BFF の外の写し）を使う＝exp_only の残り',
                     lambda: api.list_invoices(stolen, 't1', t_use))
            ev = _drive(ctx, api, bff, 't1', t_rev, t_rev + bound + 10)
            end = next((e[0] for e in ev if e[1] == 'bff-session-ended'), None)
            r.add(f'{how}：取り消しから BFF のセッションが終わるまで', f'{bound} 秒以内', {'seconds': end, 'events': ev[-4:]}, end is not None and end <= bound)
            wait = t_issue + bound + 1 - time.time()
            if wait > 0:
                time.sleep(wait)
            r.reject(f'{how}：盗まれた AT を発行から {bound + 1} 秒後に使う', lambda: api.list_invoices(stolen, 't1', time.time()), 'expired')
            if how == 'user_disabled':
                ctx.env.set_user('t1', 'alice', enabled=True)
    finally:
        ctx.env.set_realm('t1', accessTokenLifespan=old['accessTokenLifespan'])
        ctx.env.set_user('t1', 'alice', enabled=True)


@case('negative_tests#revocation-latency', env='live', expected='ロールの剥奪は縮めた上限（22 秒）以内に新しい AT に反映。テナントの停止は次の要求で拒否（0 秒、AT の exp を待たない）',
      title='剥奪から拒否までの時間（Keycloak・Postgres）')
def live_latency(ctx, r):
    old = ctx.env.set_realm('t1', accessTokenLifespan=SHORT['lifetime'])
    bound = SHORT['lifetime'] + SHORT['skew']
    try:
        api = _short_api(ctx)
        tr = ctx.at('t1', 'saas-web', 'alice')
        bff = Bff(tr, lambda rt: ctx.env.refresh('t1', 'saas-web', rt), SHORT['lifetime'])
        bff.issued = time.time()
        time.sleep(2)
        ctx.env.realm_role('t1', 'alice', 'approver', add=False)
        t_rev = time.time()
        seen = {}

        def tick(now, events):
            ctx_ = api.authorize(bff.at, 't1', now)
            if 'approver' not in ctx_['roles'] and 'gone' not in seen:
                seen['gone'] = round(now - t_rev, 2)
        _drive(ctx, api, bff, 't1', t_rev, t_rev + bound + 8, on_tick=tick)
        r.add('approver を外してから、API が見るロールから approver が消えるまで', f'{bound} 秒以内（本番の値では 330 秒）', seen.get('gone'),
              seen.get('gone') is not None and seen['gone'] <= bound)
        ctx.env.realm_role('t1', 'alice', 'approver', add=True)
        t = ctx.at('t1', 'saas-web', 'alice')['access_token']
        r.accept('停止の前の要求', lambda: api.list_invoices(t, 't1', time.time()))
        db.set_tenant_status(ctx.env, 't1', 'suspended')
        t0 = time.time()
        r.reject('tenants.status を suspended にした直後の要求（同じ AT）', lambda: api.list_invoices(t, 't1', time.time()), 'tenant-suspended')
        r.add('停止から拒否までの時間', '次の要求（AT の exp を待たない）', f'{(time.time() - t0) * 1000:.1f} ms', True)
    finally:
        db.set_tenant_status(ctx.env, 't1', 'active')
        ctx.env.set_realm('t1', accessTokenLifespan=old['accessTokenLifespan'])
        try:
            ctx.env.realm_role('t1', 'alice', 'approver', add=True)
        except Exception:  # noqa: BLE001 - already granted
            pass


@case('negative_tests#rt-reuse', env='live', expected='ローテーション後の古い RT は拒否される。系列の新しい RT が失効するか（再利用の検知）を記録する', title='RT の再提示')
def live_rt_reuse(ctx, r):
    tr = ctx.at('t1', 'saas-web', 'alice')
    rt1 = tr['refresh_token']
    rt2 = ctx.env.refresh('t1', 'saas-web', rt1)['refresh_token']
    try:
        ctx.env.refresh('t1', 'saas-web', rt1)
        obs = 'accepted'
    except RuntimeError as e:
        obs = str(e)
    r.add('使い終えた RT1 を再提示', '拒否（invalid_grant）', obs, obs != 'accepted')
    try:
        ctx.env.refresh('t1', 'saas-web', rt2)
        fam = 'RT2 は有効なまま（系列は失効しない）'
    except RuntimeError as e:
        fam = f'RT2 も失効（{e}）'
    r.add('再提示の後の、系列の新しい RT2', 'RT2 も失効する（p08-rotation.R3）', fam, fam.startswith('RT2 も失効'))
    r.note('シナリオ A の token_types.yaml の RT の reuse_detection（yes。2026-12-19 に unverified から直した）は、この観測（Keycloak 26.8.0、refreshTokenMaxReuse 0）を根拠にする')


# ================================================================ Postgres: context per transaction, RLS bypass actors
@case('negative_tests#pool-context-leak', env='live', lint=['L9'], expected='文脈はトランザクションごとに set_config(…, true) で設定し、コミットで消える。SET LOCAL はパラメータにできない。文脈なしは 0 行。セッション単位の設定は漏れる（検出できる）',
      title='接続プールの文脈の残り（A12・A13）')
def live_pool(ctx, r):
    with db.connect(ctx.env, 'app_rls', ctx.pg_pw['app_rls']) as c:
        try:
            with c.transaction():
                c.execute('SET LOCAL app.tenant = %s', ('t1',))
            obs = 'accepted'
        except psycopg.Error as e:
            obs = f'{type(e).__name__}: {str(e).splitlines()[0]}'
        r.add('A12：SET LOCAL app.tenant = $1（パラメータ）', 'Postgres がエラーを返す', obs, obs != 'accepted')
        with c.transaction():
            c.execute("SELECT set_config('app.tenant', %s, true)", ('t2',))
            n = c.execute('SELECT count(*) FROM invoices').fetchone()[0]
        r.add("set_config('app.tenant', $1, true) で t2 を設定", 't2 の 1 行だけ見える', n, n == 1)
        with c.transaction():
            cur = c.execute("SELECT current_setting('app.tenant', true)").fetchone()[0]
            rows = c.execute('SELECT id, tenant_id FROM invoices').fetchall()   # the "forgot the tenant condition" query of casestudy A7
        r.add('A7・A13：次のトランザクション（同じ接続）で文脈を設定し忘れ、条件も書き忘れた集計', '文脈は空、0 行', {'app.tenant': cur, 'rows': rows}, not rows)
        with c.transaction():
            c.execute("SELECT set_config('app.tenant', %s, true)", ('',))
            n = c.execute('SELECT count(*) FROM invoices').fetchone()[0]
        r.add('A13：文脈が空文字', '0 行', n, n == 0)
        c.execute("SELECT set_config('app.tenant', %s, false)", ('t2',))   # the mistake: session-level context
        c.commit()
        with c.transaction():
            rows = c.execute('SELECT id, tenant_id FROM invoices').fetchall()
        r.add('誤り：セッション単位（第 3 引数 false）で t2 を設定した接続を、次の t1 の要求が使う', '漏れを検出（t2 の行が見える）', rows, any(x[1] == 't2' for x in rows))
    api = ctx.pg_api()
    now = time.time()
    api.list_invoices(ctx.at('t2', 'saas-web', 'bob')['access_token'], 't2', now)
    rows = api.list_invoices(ctx.at('t1', 'saas-web', 'alice')['access_token'], 't1', now)
    r.add('参照の saas-api：同じプールの接続で bob（t2）の後に alice（t1）', 't1 の行だけ', [x['tenant_id'] for x in rows], rows and all(x['tenant_id'] == 't1' for x in rows))
    r.note('PgBouncer の transaction pooling は試していない（接続は psycopg の 1 本を使い回した）')


@case('negative_tests#db-context-override', env='live', lint=['L9'], expected='アプリのロールで RLS をすり抜ける主体（SET ROLE で移れるロールを含む）が 0 件。弱い設定では各項目を検出する。SET ROLE で所有者になれない', title='DB の文脈の上書き・すり抜け（A04）')
def live_override(ctx, r):
    with db.connect(ctx.env, 'app_rls', ctx.pg_pw['app_rls'], autocommit=True) as c:
        hits = db.bypass_actors(c, 'app')
        r.add('A04：設計どおりの app スキーマ（app_rls で照会）', 'すべての項目で 0 件', hits, not any(hits.values()))
        for stmt in ('SET ROLE migrator', 'SET ROLE owner', 'SET SESSION AUTHORIZATION owner'):
            try:
                c.execute(stmt)
                obs = 'accepted'
            except psycopg.Error as e:
                obs = f'{type(e).__name__}: {str(e).splitlines()[0]}'
            r.add(f'{stmt}（所有者・superuser になって RLS を外す）', '権限エラー', obs, obs != 'accepted')
        c.execute("SELECT set_config('app.tenant', 't1', false)")
        leak = c.execute('SELECT count(*) FROM broken.all_invoices').fetchone()[0]
        n = c.execute('SELECT broken.count_all()').fetchone()[0]
        r.add('弱い設定：app_rls が security_invoker の無いビューと SECURITY DEFINER の関数を通して数える（文脈は t1）', 't2 の行まで見える（すり抜けの実例）',
              {'view_rows': leak, 'definer_count': n}, leak == 2 and n == 2)
    with db.connect(ctx.env, 'app_bypass', ctx.pg_pw['app_bypass'], autocommit=True) as c:
        hits = db.bypass_actors(c, 'broken')
        r.add('A04：弱い設定の broken スキーマ（BYPASSRLS のアプリのロールで照会）', '6 項目すべてで検出', hits, all(hits.values()))
