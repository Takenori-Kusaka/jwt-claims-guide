# -*- coding: utf-8 -*-
"""claim_lint parts for the last core requirements of #6 (core-6 pass 2, research/template-design/core-6-pass2.md).

The first pass (core-6) left 22 core requirements open because their counterexamples lived in free text only. Here each
gets a structured declaration (an optional column of the registry) and a part of an existing rule that reads it. All parts
are **warn** (a new check starts as warn; RULES.md, the precedent of #73). A part that asks for a new column warns when the
column is missing on the rows it applies to (the precedent of #104 and #118); the wording of every such message says so.

Every finding carries `part` (for example 'L37.absent_effect'). A frozen record (tools/claim_lint/frozen_designs.yaml) may
list a part in `rules_not_run`: core.without_later_rules leaves out the warnings of that part only, not of the whole rule.

  L37.absent_effect   an adopted authz claim that is not rejected when missing has no absent_effect, or grants a default
                      permission set or everything when missing (fail-open)
  L37.db_only         an adopted authz claim is enforced only by the data stores (RLS, masking), by no service
  L9.tenant_filter    a db_connection hop of a multitenant design has no tenant_filter, filters by a request parameter or
                      not at all, connects with a role that bypasses RLS, or takes the tenant from a token the caller does
                      not receive, from a claim that is not the tenant binding, or not from the Txn-Token it receives
  L3.match_key        a lookup key (enforced_at[].key, the data-layer lookup by a display value, added_claims[].from of an
                      identifier or authz claim, tenant_binding.claim) is not a registry row or is a value that can change
  L4.writer_ref       a writer of an organization claim has no writer_ref, or names someone who is not an issuer of the
                      organization (an IdP of catalog_answers.yaml, an exchanger, the destination of an entry hop)
  L43.hop_transport   a hop sends a Txn-Token other than in the Txn-Token header
  L43.embedded        a claim of a Txn-Token holds a whole access token (embedded_token)
  L17.accepts         one validator accepts tokens of different kinds (validates.accepts), or a receiver of two or more
                      kinds does not say what each of its validators accepts
  L8.issuer_down      an adopted internal token or Txn-Token does not say what happens while its issuer is down
                      (on_issuer_unavailable), or its fallback path carries identity in unsigned headers / no token
  L6.trace            a personal or user-related value is copied into the trace context (integrity_until place trace)
  L16.ad_receivers    a hop delivers an authorization_details type to a service that does not read that type, or an
                      authorization_details claim with two or more types does not say who reads each (consumers_by_value)
  L18.by_consumer     (info) per consumer, the deprecated claims it reads, from the consumers that the contract test
                      test:consumer_contract#declared-reads holds to the receiver's real reads
Like every claim_lint rule, they read declarations only: whether a receiver really does what its declaration says is the
runtime question of #8.
"""
import re

from .semantic import (ADOPTED, INFO, MUTABLE_NAMES, WARN, _F, _empty, _minted, _multitenant, _service_name, upstreams)

USER_DATA = ('個人情報', '要配慮個人情報', '個人関連情報', '仮名加工情報')
FAIL_OPEN = {'grants_default': '既定の権限を与える', 'grants_all': '絞り込みをせずすべてを許す'}
NEW_COLUMN = '（core-6 の 2 回目で足した任意の列。書けばこの指摘は消える）'


def _svc(text):
    return _service_name(text).lower()


def _known_services(x):
    names = set()
    for c in x.claims:
        names |= {_svc(s) for s in c.get('consumers') or []}
        names |= {_svc(e.get('service')) for e in c.get('enforced_at') or [] if isinstance(e, dict)}
    for h in x.hops:
        names |= {_svc(h.get('from')), _svc(h.get('to'))}
    return {n for n in names if n and '://' not in n}


def _receiver(x, to, known):
    """The service name of a hop's destination when it can be decided: the name itself, or the first label of the host of
    a URL (https://refund-tool.example/mcp -> refund-tool) when that is a service named elsewhere in the design."""
    n = _svc(to)
    if n in known:
        return n
    m = re.match(r'https?://([^/.:]+)', str(to or '').strip(), re.I)
    if m and m.group(1).lower() in known:
        return m.group(1).lower()
    return None


def mutable_why(c):
    """Why a registry row's value can change or point to another subject (the criteria of L3), or [] when it does not."""
    ip = c.get('identifier_properties') or {}
    why = []
    if c.get('name') in MUTABLE_NAMES:
        why.append(f"{c.get('name')} は利用者・管理者が変えられる名前")
    if ip.get('stable') is False:
        why.append('identifier_properties.stable が false')
    if ip.get('reassignable') is True:
        why.append('identifier_properties.reassignable が true')
    if ip.get('id_scheme') in ('email', 'phone', 'username'):
        why.append(f"id_scheme が {ip['id_scheme']}")
    if any(str(d).startswith('user.contact') for d in c.get('data_category') or []):
        why.append('data_category が連絡先（user.contact）')
    return why


def _org_claim(x, c):
    """A claim the organization defines: under its namespace, or a name that is neither registered nor the IdP's own."""
    if c.get('namespace'):
        return True
    return not c.get('registered_ref') and not c.get('idp_defined') and c.get('name') not in x.s.iana


def _issuer_names(x):
    names = {_svc(e.get('name')) for e in x.idps}
    names |= {_svc(h.get('exchanger')) for h in x.hops if _minted(h)}
    names |= {_svc(h.get('to')) for h in x.hops if h.get('kind') == 'entry'}
    return {n for n in names if n}


# ------------------------------------------------------------------ L37: what a missing authz claim allows
def rule_l37_absent_effect(x):
    for c in x.adopted():
        if c.get('usage') != 'authz' or c.get('on_missing') == '拒否' or c.get('restrictive') is True:
            continue  # rejected when missing (or a restrictive claim: L60 asks 拒否)
        x.count('L37.absent_effect')
        ae = c.get('absent_effect')
        if ae is None:
            x.add('L37', 'L37.absent_effect', c.get('id'),
                  f"認可のクレームが無いときに拒否しない（on_missing: {c.get('on_missing')}）のに、無いときに何を許すか（absent_effect）がない。"
                  'grants_nothing（このクレームの分は何も許さない）・grants_default・grants_all のどれかを書く' + NEW_COLUMN)
        elif ae in FAIL_OPEN:
            x.add('L37', 'L37.absent_effect', c.get('id'),
                  f"認可のクレームが無いときに{FAIL_OPEN[ae]}（absent_effect: {ae}）。フックの失敗や発行の誤りで欠けると権限が広がる（fail-open）。"
                  '無ければ拒否するか、このクレームの分は何も許さない（grants_nothing）', WARN)


def rule_l37_db_only(x):
    dbs = x.s.db_services()
    if not dbs:
        return
    for c in x.adopted():
        ea = [e for e in c.get('enforced_at') or [] if isinstance(e, dict)]
        if c.get('usage') != 'authz' or not ea:
            continue
        x.count('L37.db_only')
        if all(_svc(e.get('service')) in dbs for e in ea):
            x.add('L37', 'L37.db_only', c.get('id'),
                  f"認可のクレームを照合するのが、データの置き場所（{'・'.join(sorted({str(e.get('service')) for e in ea}))}）だけ。"
                  'DDM・RLS だけに頼らず、受け手のサービスでも照合し、欠けたら拒否する（enforced_at にサービスを書く）')


# ------------------------------------------------------------------ L9: the tenant that filters the rows
def _received(x, service):
    """Adopted token types delivered to a service by some hop."""
    out = []
    for g in x.hops:
        t = x.tt.get(g.get('token_type'))
        if t and t.get('decision') in ADOPTED and _svc(g.get('to')) == service and t['id'] not in out:
            out.append(t['id'])
    return out


def rule_l9_tenant_filter(x):
    if not _multitenant(x.s):
        return
    for h in x.hops:
        if h.get('kind') != 'db_connection':
            continue
        x.count('L9.tenant_filter')
        hid = f"hop {h.get('id')}"
        tf = h.get('tenant_filter')
        if not isinstance(tf, dict):
            x.add('L9', 'L9.tenant_filter', hid, 'マルチテナントの設計の DB 接続に、行をテナントで絞る値の出どころ（tenant_filter）がない。'
                                                  'source（token_claim・request_parameter・none）と bypass_rls を書く' + NEW_COLUMN)
            continue
        src = tf.get('source')
        if src != 'token_claim':
            x.add('L9', 'L9.tenant_filter', hid, f"行をテナントで絞る値が、検証したトークンのクレームでない（source: {src}）。"
                                                  '要求の値で絞ると、値を変えれば他のテナントの行に届く。トークンのテナントと保存データのテナントを照合する')
        if tf.get('bypass_rls') is True:
            x.add('L9', 'L9.tenant_filter', hid, 'DB の接続の役割が行レベルセキュリティをすり抜ける（bypass_rls: true）。'
                                                  'BYPASSRLS の役割は RLS の方針をすべて通り抜ける（PostgreSQL 19 の §5.10）。アプリの接続は RLS の対象の役割にする')
        if src != 'token_claim':
            continue
        cl, tid = tf.get('claim'), tf.get('token_type')
        if not cl or not tid:
            x.add('L9', 'L9.tenant_filter', hid, 'source: token_claim なのに、claim（台帳の行）か token_type（検証したトークン）がない')
            continue
        row, t = x.cid.get(cl), x.tt.get(tid)
        if row is None or t is None or tid not in (row.get('carried_in') or []):
            x.add('L9', 'L9.tenant_filter', hid, f"tenant_filter の {cl} が、{tid} に載る台帳の行でない（carried_in を見る）")
            continue
        frm = _svc(h.get('from'))
        got = _received(x, frm)
        if tid not in got:
            x.add('L9', 'L9.tenant_filter', hid, f"tenant_filter の {tid} を、接続するサービス {frm} が受け取るホップがない（受け取るのは "
                                                  f"{'・'.join(got) or 'なし'}）")
        tb = t.get('tenant_binding') or {}
        if tb.get('claim') and tb['claim'] != cl:
            x.add('L9', 'L9.tenant_filter', hid, f"tenant_filter の {cl} が、{tid} のテナントの束縛（tenant_binding.claim: {tb['claim']}）と違う。"
                                                  '束縛したクレームで絞る')
        txn = [g for g in got if (x.tt.get(g) or {}).get('kind') == 'txn_token']
        if txn and t.get('kind') != 'txn_token':
            x.add('L9', 'L9.tenant_filter', hid, f"{frm} は Txn-Token（{'・'.join(txn)}）を受け取るのに、行を {tid} の値で絞る。"
                                                  '行の絞り込みには Txn-Token の文脈（tctx）のテナントを使う（slide:p06-flow-browser-to-db）')


# ------------------------------------------------------------------ L3: lookup keys are immutable IDs
def rule_l3_match_key(x):
    for c in x.adopted():
        for e in c.get('enforced_at') or []:
            if not isinstance(e, dict):
                continue
            k = e.get('key')
            if k:
                x.count('L3.match_key')
                row = x.cid.get(k)
                if row is None:
                    x.add('L3', 'L3.match_key', c.get('id'), f"{e.get('service')} が引くキー {k}（enforced_at の key）が台帳に無い。"
                                                             '照合のキーは、識別子の性質（identifier_properties）を決めた台帳の行にする')
                    continue
                why = mutable_why(row)
                if why:
                    x.add('L3', 'L3.match_key', c.get('id'), f"{e.get('service')} が引くキー {k} が変わりうる値（{'、'.join(why)}）。"
                                                             '改名や再利用で別の主体を指す。認可の条件は変わらない ID で書く')
            elif 'data_layer' in (e.get('against') or []) and c.get('usage') not in ('identifier', 'authz'):
                x.count('L3.match_key')
                why = mutable_why(c)
                if why:  # L3 already reports the identifier and authz rows
                    x.add('L3', 'L3.match_key', c.get('id'), f"{e.get('service')} が保存データを、変わりうる値（{'、'.join(why)}）で引く"
                                                             f"（usage {c.get('usage')}）。照合には変わらない ID を使う")
    for h in x.hops:
        for a in h.get('added_claims') or []:
            row = x.cid.get(a.get('claim'))
            if a.get('source') != 'upstream_claims' or not row or row.get('usage') not in ('identifier', 'authz'):
                continue
            for f in a.get('from') or []:
                x.count('L3.match_key')
                src = x.cid.get(f)
                why = mutable_why(src) if src else []
                if why:
                    x.add('L3', 'L3.match_key', f"hop {h.get('id')}", f"{row.get('id')}（usage {row.get('usage')}）を、変わりうる値 {f}（{'、'.join(why)}）"
                                                                       'から導く（例：テナントをメールのドメインで決める）。変わらない ID（tid・org_id など）から導く')
    for t in x.adopted_tts():
        cl = (t.get('tenant_binding') or {}).get('claim')
        if not cl or cl not in x.cid:
            continue
        x.count('L3.match_key')
        why = mutable_why(x.cid[cl])
        if why:
            x.add('L3', 'L3.match_key', f"token_type {t['id']}", f"テナントの束縛のクレーム {cl} が変わりうる値（{'、'.join(why)}）。"
                                                                 '入口で iss とテナントの対応を、変わらない ID で確かめる')


# ------------------------------------------------------------------ L4: only the organization's issuers write claims
def rule_l4_writer_ref(x):
    issuers = _issuer_names(x)
    for c in x.adopted():
        if not _org_claim(x, c) or not x.s.carried(c):
            continue
        writers = x.s.writers(c)
        if not writers:
            continue
        x.count('L4.writer_ref')
        missing = [str(w.get('writer')) for w in writers if _empty(w.get('writer_ref'))]
        if missing:
            x.add('L4', 'L4.writer_ref', c.get('id'), f"組織のクレームの書き手（{'・'.join(missing)}）に、どの発行者のものか（writer_ref）がない。"
                                                      'catalog_answers の idp の名前、交換・作り直しの exchanger、入口のホップの行き先のどれかを書く' + NEW_COLUMN)
        bad = sorted({str(w.get('writer_ref')) for w in writers if not _empty(w.get('writer_ref')) and _svc(w.get('writer_ref')) not in issuers})
        if bad:
            x.add('L4', 'L4.writer_ref', c.get('id'), f"組織のクレームを、組織の発行者でない {'・'.join(bad)} が書く（writer_ref）。"
                                                      'クレームを書くのは組織の発行者（IdP とそのフック、入口のトークン交換）に限る。サービスはクレームを足さない'
                                                      f"（発行者：{'・'.join(sorted(issuers)) or 'なし'}）")


# ------------------------------------------------------------------ L43: the Txn-Token on each hop
def rule_l43_hop_transport(x):
    for h in x.hops:
        t = x.tt.get(h.get('token_type'))
        if not t or t.get('kind') != 'txn_token' or not h.get('transport'):
            continue
        x.count('L43.hop_transport')
        if h['transport'] != 'txn_token_header':
            x.add('L43', 'L43.hop_transport', f"hop {h.get('id')}", f"Txn-Token（{t['id']}）をこのホップでは {h['transport']} で送る。"
                                                                     'Authorization ヘッダーは使わず（MUST NOT）、Txn-Token ヘッダーで送る'
                                                                     '（draft-ietf-oauth-transaction-tokens-11 §12・§12.1）')


def rule_l43_embedded(x):
    for c in x.adopted():
        et = c.get('embedded_token')
        if not et:
            continue
        txn = [t for t in x.s.carried(c) if t.get('kind') == 'txn_token']
        if not txn:
            continue
        x.count('L43.embedded')
        inner = x.tt.get(et)
        if inner is None:
            x.add('L43', 'L43.embedded', c.get('id'), f"embedded_token の {et} が目録に無い")
        elif inner.get('kind') == 'access_token':
            x.add('L43', 'L43.embedded', c.get('id'), f"Txn-Token（{'・'.join(t['id'] for t in txn)}）に、アクセストークン {et} をそのまま入れる。"
                                                      'Txn-Token は外部の入口に示された AT を含めない（MUST NOT。draft-ietf-oauth-transaction-tokens-11 §13.4）')


# ------------------------------------------------------------------ L17: one validator, one kind of token
CHECKED_KINDS = ('access_token', 'internal_token', 'txn_token', 'id_token', 'introspection_response_jwt', 'jwt',
                 'logout_token', 'security_event_token', 'id_jag')


def rule_l17_accepts(x):
    issuers = _issuer_names(x)
    kinds = {}
    for g in x.hops:
        t = x.tt.get(g.get('token_type'))
        if t and t.get('decision') in ADOPTED and t.get('kind') in CHECKED_KINDS:
            kinds.setdefault(_svc(g.get('to')), set()).add(t.get('kind'))
    for h in x.hops:
        t = x.tt.get(h.get('token_type'))
        if not t or t.get('decision') not in ADOPTED:
            continue
        hid = f"hop {h.get('id')}"
        acc = (h.get('validates') or {}).get('accepts')
        to = _svc(h.get('to'))
        if acc:
            x.count('L17.accepts')
            unknown = [a for a in acc if a not in x.tt]
            if unknown:
                x.add('L17', 'L17.accepts', hid, f"validates.accepts の {'・'.join(unknown)} が目録に無い")
            if t['id'] not in acc:
                x.add('L17', 'L17.accepts', hid, f"validates.accepts に、このホップで運ぶ {t['id']} が無い")
            ks = sorted({x.tt[a].get('kind') for a in acc if a in x.tt})
            if len(ks) > 1:
                x.add('L17', 'L17.accepts', hid, f"{h.get('to')} の検証の部品が、種類の違うトークン（{'・'.join(ks)}：{'・'.join(acc)}）を同じ所で受ける。"
                                                  '種類ごとに検証の規則を分け、typ で区別する。署名つきのイントロスペクション応答・Txn-Token を AT として受けない'
                                                  '（RFC 9068 §4、RFC 9701 §5、draft-ietf-oauth-transaction-tokens-11 §13.13）')
        elif len(kinds.get(to, ())) > 1 and to not in issuers and t.get('kind') in CHECKED_KINDS:
            x.count('L17.accepts')
            x.add('L17', 'L17.accepts', hid, f"{h.get('to')} は種類の違うトークン（{'・'.join(sorted(kinds[to]))}）を受けるのに、このホップの検証の部品が"
                                              '何を受けるか（validates.accepts）がない' + NEW_COLUMN)


# ------------------------------------------------------------------ L8: the path while the organization's issuer is down
ISSUED_INSIDE = ('internal_token', 'txn_token')


def rule_l8_issuer_down(x):
    for t in x.adopted_tts():
        if t.get('kind') not in ISSUED_INSIDE:
            continue
        x.count('L8.issuer_down')
        tid = f"token_type {t['id']}"
        o = t.get('on_issuer_unavailable')
        if not isinstance(o, dict):
            x.add('L8', 'L8.issuer_down', tid, f"{t['id']} の発行者（入口の STS・TTS）が止まったときの経路（on_issuer_unavailable）がない。"
                                                'reject（要求を拒否）か、fallback と縮退の経路のホップ（fallback_hops）を書く' + NEW_COLUMN)
            continue
        if o.get('action') != 'fallback':
            continue
        hops = o.get('fallback_hops') or []
        if not hops:
            x.add('L8', 'L8.issuer_down', tid, 'on_issuer_unavailable が fallback なのに、縮退の経路のホップ（fallback_hops）がない')
        for hid in hops:
            h = x.hop.get(hid)
            if h is None:
                x.add('L8', 'L8.issuer_down', tid, f"fallback_hops の {hid} が hops.yaml に無い")
                continue
            if h.get('kind') in ('db_connection', 'broker_connection'):
                continue
            ht = x.tt.get(h.get('token_type'))
            if ht is None or ht.get('decision') not in ADOPTED:
                ids = [fh.get('claim') for fh in h.get('forwarded_headers') or []
                       if (x.cid.get(fh.get('claim')) or {}).get('usage') in ('identifier', 'authz')]
                what = f"利用者・テナントの値（{'・'.join(ids)}）をヘッダーだけで運ぶ" if ids else 'トークンを運ばない'
                x.add('L8', 'L8.issuer_down', f"hop {hid}", f"{t['id']} の発行者が止まったときの縮退の経路が、{what}。署名の保護の無い値で認可しない。"
                                                           '発行者が止まったら拒否する（失敗時に閉じる）')


# ------------------------------------------------------------------ L6: no personal data in the trace context
def rule_l6_trace(x):
    for c in x.adopted():
        places = [i for i in c.get('integrity_until') or [] if isinstance(i, dict) and i.get('place') == 'trace']
        if not places:
            continue
        x.count('L6.trace')
        user = c.get('pii_category') in USER_DATA or any(str(d).startswith('user.') for d in c.get('data_category') or [])
        if user:
            x.add('L6', 'L6.trace', c.get('id'), f"利用者に関わる値（pii_category {c.get('pii_category')}、data_category "
                                                 f"{'・'.join(str(d) for d in c.get('data_category') or []) or 'なし'}）をトレースの文脈（{places[0].get('target')}）に写す。"
                                                 'tracestate に個人を識別できる情報を入れない（W3C Trace Context §6.2、MUST NOT）。txn などの相関の ID だけを写す')


# ------------------------------------------------------------------ L16: authorization_details narrowed to each receiver
def rule_l16_ad_receivers(x):
    known = _known_services(x)
    for c in x.adopted():
        if c.get('name') != 'authorization_details' or c.get('namespace'):
            continue
        vv = c.get('value_vocabulary') or {}
        values = list(vv.get('values') or [])
        cbv = vv.get('consumers_by_value')
        if len(values) > 1:
            x.count('L16.ad_receivers')
            if not cbv:
                x.add('L16', 'L16.ad_receivers', c.get('id'), f"authorization_details の type が {len(values)} つあるのに、type ごとに読む受け手"
                                                              '（value_vocabulary.consumers_by_value）がない。受け手ごとに絞れているかを比べられない' + NEW_COLUMN)
                continue
        if isinstance(cbv, dict):
            readers = {k: {_svc(s) for s in v or []} for k, v in cbv.items()}
        elif len(values) <= 1:
            readers = {v: {_svc(s) for s in c.get('consumers') or []} for v in values}
        else:
            continue
        for h in x.hops:
            if h.get('token_type') not in (c.get('carried_in') or []) or not h.get('authorization_details'):
                continue
            later = [g for g in x.hops if h.get('id') in upstreams(g)]
            if any(_minted(g) for g in later):
                continue  # the subject token of an exchange: the issuer reads it and narrows (as the L16 per-receiver part)
            to = _receiver(x, h.get('to'), known)
            for v in h['authorization_details']:
                x.count('L16.ad_receivers')
                if v not in readers:
                    x.add('L16', 'L16.ad_receivers', f"hop {h.get('id')}", f"ホップが運ぶ authorization_details の type {v} が、{c.get('id')} の語彙"
                                                                           '（value_vocabulary）に無い')
                    continue
                if to is None:
                    continue  # the destination is not a service named elsewhere (a URL of another name): not decided
                if to not in readers[v]:
                    x.add('L16', 'L16.ad_receivers', f"hop {h.get('id')}", f"authorization_details の type {v} を、その type を読まない {to} に届ける"
                                                                           f"（読むのは {'・'.join(sorted(readers[v])) or 'なし'}）。JWT の AT の authorization_details は"
                                                                           '宛先向けに絞る（RFC 9396 §9.1）')


# ------------------------------------------------------------------ L18: the deprecated claims each consumer reads
def rule_l18_by_consumer(x):
    by = {}
    for c in x.claims:
        if c.get('status') not in ('deprecated', 'sunset'):
            continue
        for s in c.get('consumers') or []:
            by.setdefault(str(s), []).append(c.get('id'))
    for s, ids in sorted(by.items()):
        x.count('L18.by_consumer')
        x.add('L18', 'L18.by_consumer', f"consumer {s}", f"受け手 {s} が読む廃止予定・廃止のクレーム {len(ids)} 件：{'・'.join(ids)}。"
                                                         '数は台帳の consumers から数える。consumers が受け手の実際の読み方と合うことは'
                                                         '契約テスト（test:consumer_contract#declared-reads）が確かめる', INFO)


RULES = [rule_l37_absent_effect, rule_l37_db_only, rule_l9_tenant_filter, rule_l3_match_key, rule_l4_writer_ref,
         rule_l43_hop_transport, rule_l43_embedded, rule_l17_accepts, rule_l8_issuer_down, rule_l6_trace,
         rule_l16_ad_receivers, rule_l18_by_consumer]


class _X:
    def __init__(self, sem):
        self.s = sem
        self.claims, self.tts, self.tt, self.hops, self.hop = sem.claims, sem.tts, sem.tt, sem.hops, sem.hop
        self.cid, self.answers, self.idps = sem.cid, sem.answers, sem.idps
        self.findings, self.checked = [], {}

    def adopted(self):
        return [c for c in self.claims if c.get('decision') in ADOPTED]

    def adopted_tts(self):
        return [t for t in self.tts if t.get('decision') in ADOPTED]

    def add(self, rule, part, target, message, severity=WARN):
        f = _F(rule, severity, target, message)
        f['part'] = part
        self.findings.append(f)

    def count(self, part):
        self.checked[part] = self.checked.get(part, 0) + 1


def run(docs, profile, design_dir, root, catalog_dir, today=None):
    from .semantic import Ctx
    x = _X(Ctx(docs, profile, design_dir, root, catalog_dir, today))
    for r in RULES:
        r(x)
    return x.findings, x.checked
