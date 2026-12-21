# Keycloak 26.8.0 の観測（2026-12-21、#8・#19）

#8 の live の実行（`run-live-2026-12-21.md`）と、#19 のシナリオ B のトークンの発行（`tools/tests/fixtures/claim_lint/keycloak/measure_scenario_b.py`）で観測したことを、条件とあわせて記録します。2026-11-23 の観測（`keycloak-observations-2026-11-23.md`）の続きです。

- 環境：`quay.io/keycloak/keycloak:26.8.0`（image id sha256:27b3230fbabb8c9ff3c66c864cf09dcd8a41aca82e5100679d109ef0eeb05741）、Docker Desktop（29.6.2）。#8 の live は `start-dev --features=token-exchange-standard:v2`、compose のプロジェクト `jcg-issue8-runtime`（ポート 38080・35432、postgres:16-alpine）で、レルムは `tools/runtime_tests/kc.py` が実行のたびに作る。#19 は使い捨てのコンテナ `jcg19-kc`（`start-dev`、ポート 28080）
- 後始末：どちらもコンテナと volume を消した（live は `docker compose down -v`、#19 は `docker rm -f jcg19-kc`）。実行の後に `docker ps -a` で、どちらのコンテナも残っていないことを確かめた
- 作成：2026-12-21、LLM（Claude、Opus 5.5）。人による点検は未実施

## 1. 交換の結果に act は出ない（#8 の nested-act）

| 条件 | 観測 | 出どころ |
| --- | --- | --- |
| レルム corp、portal で carol の AT（scope `openid aud-mcp`）を取り、mcp-tools が audience invoices・scope aud-invoices で交換 | 200。aud は invoices、act は無い | `run-live-2026-12-21.md` の `test:negative_tests#nested-act` |
| 同じ交換に actor_token（mcp-tools の client_credentials の AT）と actor_token_type を付ける | 200。act は無い（actor_token は結果に表れない） | 同上 |

読み方：Keycloak 26.8.0 の標準の交換（V2）からは、入れ子どころか act そのものが出ません。そのため #8 の nested-act の live は、実物の交換の結果の sub・jti から参照の STS が TASK_AT を作り（試験用の鍵 `sts-es256`、iss `https://sts.corp.example.com`）、入れ子の act を変えた変種を参照の invoices に送りました。Txn-Token（req-wl-changed・tctx-mismatch）も Keycloak は出さないので、同じように参照の TTS が作っています。

## 2. レルムの寿命を延ばすと、AT の exp − iat がそのまま延びる（#8 の expired、ケーススタディ A14）

| 条件 | 観測 |
| --- | --- |
| レルム t1 の Access Token Lifespan 300 秒（記入例 A の値） | exp − iat = 300 |
| 同じレルムの Access Token Lifespan を 400 秒にしてから発行（テナントの管理者が寿命を延ばした形。直後に 300 秒に戻した） | exp − iat = 400。参照の saas-api は台帳の max_lifetime 300 を超えるので `lifetime-too-long` で拒否 |

## 3. シナリオ B のレルム corp の KC_AT（#19）

記入例 B のとおりに作ったレルム（`scenario-b-corp.import.json`）で、erin を認可コード＋PKCE（S256）でログインさせて発行しました。

| 観測 | 値 | 台帳との関係 |
| --- | --- | --- |
| KC_AT の jti | `onrtac:` と UUID（43 バイト）。リフレッシュの AT は `onrtrt:` と UUID | 台帳 B の C-jti の上限 36 バイトを超え、発行側の Schema で落ちた。上限を 43 バイトに直した（シナリオ A の C-jti と同じ値） |
| acr | レルムの ACR to LoA の対応（`acr.loa.map` に pwd=1・mfa=2）を置くと `pwd` | C-acr の語彙（pwd・mfa）に合う。対応を置かなければ Keycloak は `1` を出す（Keycloak の既定。今回は試していない） |
| scope | `openid` と、操作ごとのクライアントスコープ 5 つ（orders.read・ledger.read・ledger.post・docs.read・payslip.read） | C-scope の語彙の中。basic・acr のスコープは scope の値に出ない |
| aud | orders・docs・ledger・payroll（Audience マッパー 4 つ。順は Keycloak の出した順） | KC_AT の aud と同じ 4 つ |
| 名前空間 | tenant_id corp・user_id（利用者の ID）・roles（editor・staff）・department finance・employee_id `00012345`（文字列）・idp keycloak・v `1` | KC_AT の required_claims の 7 つがすべてある |
| Full Scope Allowed をオンにし、既定のスコープ profile・email・roles を足した（わざと汚した例） | realm_access・resource_access・preferred_username・given_name・family_name・name・email・email_verified が増え、aud に account、roles に default-roles-corp・offline_access・uma_authorization が入る | 発行側の Schema（additionalProperties false）で、これらがすべて誤りになる |
| ID トークン | typ（ペイロード、値 ID）・jti・at_hash が載り、aud は文字列 `portal` | 台帳 B は IDT に jti・at_hash・typ を載せると宣言しておらず、C-aud は配列なので、発行側の Schema で落ちる。CI では検証していない（`tools/claim_lint/RENDER.md` の 6.） |

テスト環境の外れ（トークンの中身は変えない）：クライアント認証は private_key_jwt でなく client-secret、認可要求は PAR で送っていない。
