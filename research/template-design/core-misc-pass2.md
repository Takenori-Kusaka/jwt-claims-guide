# core の未着手の残り 10 件（2 回目。#2・#4・#5・#16・#17・#18）

2026-12-19。`research/template-design/core-misc.md` と `research/template-design/core-3-registry.md` で未着手に残した、tier core の 10 件をもう一度決めました。

**これは LLM（Claude Opus 5.5）による判断と測定で、人の点検ではありません（#20）。** 「実装済み」は、成果物があり、その中から要件を `req:` で指していることを `trace_check.py` で確かめた、という意味です。成果物が要件の文を完全に保証するという意味ではありません。限界は各要件の note に書きました。

作成者の決定（2026-12-19）に従いました。

- core の要件はすべて作る
- 実物の環境が要るように見えたものは、リポジトリに記録した実測でオフラインの試験にできるかを確かめる
- SQL Server をオフラインで忠実に試せないなら、そう書く
- フックの失敗時の挙動は、各社の一次資料を探し直して URL を記録する
- L55（エージェント）は、#104・#118 の先例どおり、構造の列を足して warn で入れることを検討する
- p10-guidance-standards.R2 は、前に出た誤検知の無い規則を設計する
- 新しい検査は warn で入れる。凍結した記録は変えない

## 1. 結果

| 要件 | 担当 | 判断 | 何をしたか |
| --- | --- | --- | --- |
| p12-antipatterns-2.R7 | #5 | 実装済み | ホップの任意の列 `caller_kind` と L55（warn） |
| p05-three-principals.R1 | #4 | 実装済み | `pairwise.subject_kinds.<種類>.represented_by` と R6b（warn）。計画の項目を `catalog:subject_state_matrix` から `lint:R6b` に替えた |
| p12-review-viewpoints.R19 | #4 | 実装済み | 観点書の検証・認可の段の表に `pa-16`・`pa-11` |
| p10-guidance-standards.R2 | #18 | 実装済み | L14 の版の部分（warn）。確認日は datatracker の一覧が持つ |
| p03-cognito-pre-token-hook.R2 | #17 | 実装済み | `idp.trigger_event_version` と R3b の Cognito の部分（warn） |
| p06-issuance-hook.R2 | #2 | 実装済み | カタログの `hook_on_failure`（`catalog_check` が必須にする） |
| p03-custom-claim-injection.R2 | #4 | 実装済み（26.8.0 で実測。2026-12-21） | M_idp_keycloak の 11. に失敗・予約名・ほかの IdP の表。記録したトークンでのオフラインの試験 |
| p04-case-and-characters.R4 | #4 | 実装済み（26.8.0 で実測。2026-12-21） | M_idp_keycloak の 11. に属性名の大小。記録したトークンでのオフラインの試験 |
| p04-design-checklist.R13 | #16 | 未着手 | 「名前」（R3）と「形」（R6、L36 が無い）が #3 の担当で残る |
| p07-trust-boundary.R3 | #4 → #21 | 後回し（作成者の判断、2026-12-21） | SQL Server の環境が要る。tier を full にした |

core の件数は、未着手 57・実装済み 432 から、未着手 49・実装済み 440 になりました（この PR の分。main の #121 と合わせた後、p07-trust-boundary.R3 を後回しにして、core は 488 件、未着手 24・実装済み 464）。

## 2. 要件ごとの判断

### p12-antipatterns-2.R7（L55）

core-misc では「ホップの呼び出し元がエージェントかを表す列が無い」ので作りませんでした。#104・#118 の先例（任意の列を足し、規則を warn で入れる）に従い、ホップに `caller_kind`（user・workload・agent・system）を足しました。L55 は、`caller_kind: agent` のホップが提示する種別に、名前空間の無い `act` の採用の行が無ければ出します（RFC 8693 §4.1：act は委任の主体）。記入例 B の H14（エージェントの実行基盤からツールサーバー、AGENT_AT）に `caller_kind: agent` を書きました。AGENT_AT は C-act を運ぶので指摘 0 です。

限界：`caller_kind` を書いたホップだけを見ます（`from` の名前は読まない）。act の中身（本当にエージェントの ID か）は見ません。

### p05-three-principals.R1（R6b）

計画の項目の `catalog:subject_state_matrix` は利用者の状態の行列で、ワークロード・システムを扱いません（trace-4 の指摘）。行列の形（9 状態 × 7 層、`catalog_check` が確かめる）は #2 のものなので変えず、計画の項目を `lint:R6b` に替えました。R6 はすでに主体の種類ごとに「該当」「対象外」を答えさせています。R6b は、「該当」と答えた種類に、トークンでの表し方（`represented_by`：台帳の行の ID）を求めます。書いた ID が採用の行に無いときも出します。記入例 A（利用者：C-sub・C-user-id）と B（利用者：C-sub・C-user-id、ワークロード：C-client-id・C-act・C-req-wl）に書きました。

限界：書いた行で受け手が主体を区別できるか（sub の名前空間の重なり、RFC 9700 §4.15.1）は見ません。それは後回しの p05-three-principals.R2（L39）です。

### p12-review-viewpoints.R19

観点書の 6 つの段の表のうち、検証と認可の表に 25 問の問いがありませんでした。検証の「共通の検証部品を使うか」に `pa-16`（問 16）、認可の「書き手で値を区別」に `pa-11`（問 11）を足しました。core-misc は「較正の教材に当たる」として変えませんでしたが、較正の set 2 は `released`（#88 の後、教材の固定を外した）で、set 1 は観点書を固定していません。`calibration_check.py check` は OK のままです。

### p10-guidance-standards.R2（L14 の版の部分）

core-misc では、草案に依存する行に確認日（`verified_on`）を求める部分が、正しい設計（記入例 B の C-txn・C-req-wl・C-tctx・TXN、対照 B・D）で出たので捨てました。今回は、**確認日を行に求めず、ツールの一覧に持たせました**。

- `tools/claim_lint/draft_claims.yaml` に `latest`（草案ごとの最新の版・公開日・状態・URL）と `latest_checked_on`（確かめた日）を足した。2026-12-19 に IETF datatracker の API で確かめた：draft-ietf-oauth-transaction-tokens は -11（2026-08-21、WG Consensus: Waiting for Write-Up）、draft-ietf-oauth-identity-assertion-authz-grant は -06（2026-10-31）、draft-ietf-oauth-status-list は -22（2026-12-15）
- L14（warn）は、IETF の草案に依存する行・種別について、(1) 版付きの草案の名前（draft-…-NN）が `spec_version` にも `refs` にも無い、(2) 書いた版が一覧の最新の版より古い（草案の状態が変わったので見直す）、を出す

正しい設計は最新の版（-11）を書いているので出ません。草案が進めば、一覧を更新した時点で古い版を書いた行がすべて出ます。

限界：一覧に無い草案は比べません。一覧の更新は人が datatracker を見て行います（期限の検査は足していない。足すと、日付が過ぎたときに較正の記録の件数が変わるため）。製品の preview の機能は版を見ません。

### p03-cognito-pre-token-hook.R2（R3b の Cognito の部分）

一次資料：Amazon Cognito Developer Guide「Pre token generation Lambda trigger」（https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-lambda-pre-token-generation.html、2026-12-19 に確認）。トリガーの一覧の `TokenGeneration_ClientCredentials` の行に「Your user pool only sends this event when your event version is V3_0」、Customizing the access token の節に「For machine-to-machine (M2M) authorization ... Amazon Cognito only invokes the pre token generation trigger when your user pool is configured for a version three (V3_0) event」とある。

Cognito はカタログの IdP でないので、設計書は R3 で `idp.trigger_list` にトリガーの一覧を書きます。そこに `idp.trigger_event_version`（V1_0・V2_0・V3_0）を足しました。R3b は、`TokenGeneration_ClientCredentials` を「該当」のイベントに当て、そのイベントのトークンが独自クレームを運ぶのに、版が V3_0 でない（書いていない）と warn にします。

限界：12 の設計書に、Cognito で M2M のトークンを出す設計がありません（機会 0）。試験の反例と、複数の IdP の試験素材（`pilot-b-migrated`）を写して確かめただけです。`GetClientToken` など、`trigger_list` に書かない経路は見ません。

### p06-issuance-hook.R2（カタログの `hook_on_failure`）

一次資料を探し直しました（2026-12-19。別の LLM のセッションが探し、URL と文を返した）。

| IdP | 失敗・打ち切りのときの発行 | 出どころ |
| --- | --- | --- |
| Keycloak（プロトコルマッパー） | 文書に記述なし。26.8.0 のソースの `TokenManager` はマッパーを順に当て、例外を捕まえない（実測していない） | https://github.com/keycloak/keycloak/blob/26.8.0/services/src/main/java/org/keycloak/protocol/oidc/TokenManager.java |
| Auth0（Actions） | 「Each execution of a trigger must complete in 20 seconds or less or the processing will end in an error」。ログイン・発行がどうなるかは書いていない。意図して止めるなら `api.access.deny` でログイン・交換が拒否される | https://auth0.com/docs/customize/actions/limitations、https://auth0.com/docs/customize/actions/action-coding-guidelines、post-login・credentials-exchange の API Object |
| Amazon Cognito（Lambda） | 「returns an error, the authentication event doesn't succeed」。5 秒、再試行しうる | https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-working-with-lambda-triggers.html |
| Okta（token inline hook） | 打ち切り・失敗では「The Okta process flow continues with the original token returned」（クレームの無いトークン）。エラーのオブジェクトを返したときだけトークンが出ない。3 秒、再試行しない | https://developer.okta.com/docs/concepts/inline-hooks/、Okta API「Create a token inline hook」 |
| Microsoft Entra ID（カスタム クレーム プロバイダー） | 「A token isn't minted」。2 秒、再試行の後も応答が無ければ認証が失敗する | https://learn.microsoft.com/en-us/entra/identity-platform/custom-extension-troubleshoot |

カタログの IdP（Keycloak・Auth0）について、フックが呼ばれる発行（`hook_invoked` が yes・conditional の 21 の欄）に `hook_on_failure`（result：fails／issued_without_claims／unknown、note、出どころ）を足し、`catalog_check` の COLUMNS が必須にしました。どちらも一次資料に書かれていないので unknown です。カタログの外の 3 社は、M_idp_keycloak の 11. の表に書きました。

R3b の失敗の部分は**作りませんでした**。最初の版（失敗の挙動が unknown・issued_without_claims の IdP で、認可・識別子に使う独自クレームの `on_missing` が拒否でなければ warn）は、正しい設計で 4 件出ました：記入例 A の C-roles（既定値＝ロールなし）、対照 B の C-entra・C-org-roles（既定値）、パイロット B の C-auth0-roles（無視＝ロールなし）。どれも欠けたら最小の権限にする、意図した設計です。「`on_missing` が無い」だけを見る版は、R1 が `on_missing` を必須にしているので何も足しません。欠けたときの扱いは、R1（`on_missing`）と R13（`absent_semantics`）が設計書に求めています。

### p03-custom-claim-injection.R2・p04-case-and-characters.R4（M_idp_keycloak の 11.）

最初の版（2026-12-19）では、記録済みの実測（ケーススタディの `results/measurements.json`（jwt-claims-casestudy@080b8da の keycloak・change の節）、`research/runtime/run-live-2026-11-23.json`）にマッパーの失敗・予約名の Token Claim Name・属性名の大小の観測が無く、Docker も動かなかったので、Keycloak 26.8.0 のタグのソースを読んで書きました。

- `OIDCAttributeMapperHelper`（https://github.com/keycloak/keycloak/blob/26.8.0/services/src/main/java/org/keycloak/protocol/oidc/mappers/OIDCAttributeMapperHelper.java）：Token Claim Name が `sub`・`azp`・`acr`・`auth_time`・`aud` なら、マッパーの値でトークンの値を上書きする。`jti`・`typ`・`iat`・`exp`・`iss`・`scope`・`nonce`・`session_state` なら「Claim '%s' is non-modifiable in IDToken. Ignoring the assignment」とログに出して何もしない。上書き・無視の名前に下の階層を付けた名前も無視する。値が null ならマッパーは何も書かない
- JPA の `UserAdapter.getAttributeStream`（https://github.com/keycloak/keycloak/blob/26.8.0/model/jpa/src/main/java/org/keycloak/models/jpa/UserAdapter.java）：属性を `Objects.equals(attribute.getName(), name)` で引く（大小を区別する完全一致）
- `TokenManager`：マッパーを当てる処理に例外の扱いが無い

**作成者の判断（2026-12-21）：実測してから実装済みにする。** 使い捨ての Keycloak 26.8.0（`quay.io/keycloak/keycloak:26.8.0`、image id sha256:27b3230fbabb8c9ff3c66c864cf09dcd8a41aca82e5100679d109ef0eeb05741、`start-dev`、Docker Desktop、ポート 28080）で発行し、`tools/tests/fixtures/claim_lint/keycloak/` に既存の記録（`scenario-a-t1.at.json` など）と同じ形（デコードしたヘッダーとペイロードだけ。コンパクトのトークンと署名は残さない。署名の鍵はコンテナとともに消した）で保存しました。作り方は `measure_mappers.py`、例外を出すマッパーのソースは `throwing-mapper/`（`ThrowingMapper.java`・`build.sh`。26.8.0 のイメージの jar に対して eclipse-temurin:21-jdk でコンパイルした）です。コンテナは測定の後に削除しました。

| 確かめたこと | 条件 | 観測 | 記録 |
| --- | --- | --- | --- |
| 予約名（上書き） | Hardcoded claim のマッパーで Token Claim Name に `sub`・`azp`・`aud` | AT・ID トークンとも `sub`・`azp` がマッパーの値。ID トークンの `aud` はクライアントの ID がマッパーの値に置き換わった。AT の `aud` はマッパーの値に、後で動く audience のマッパーの `account` が足された | `mapper-reserved.at.json`・`mapper-reserved.idt.json` |
| 予約名（無視） | 同じく `jti`・`typ`・`exp`・`iss`・`scope`、と `iss.sub` | 5 つは「Claim '…' is non-modifiable in IDToken. Ignoring the assignment」の警告だけで、トークンは Keycloak の値のまま。`iss.sub` はトークンに出ない。要求は成功（200） | 同上、`mapper-probe.json` の `server_log` |
| 属性名の大小 | 利用者の属性 `tenantId`（User Profile で定義）。User Attribute のマッパーで `tenantId`・`tenantid`・`TENANTID` を引く | `tenantId` のクレームだけが出た。ほかの 2 つはクレームが無いまま、誤りにならずに出た | `mapper-case.at.json` |
| マッパーの失敗 | `setClaim` で例外を出す SPI のマッパーだけを付けたクライアント | トークンの要求は 500（`unknown_error`）。トークンは出ない。ログは `Uncaught server error: java.lang.IllegalStateException` | `mapper-probe.json` の `throwing_mapper` |

この結果で、M_idp_keycloak の 11. の 3 行の区分を「実測（26.8.0）」にし、カタログの Keycloak の `hook_on_failure` を unknown から fails にしました（出どころに実測の記録を足した）。試験（`tools/tests/test_core_misc_pass2.py`）は、記録したトークンと `mapper-probe.json` を読むオフラインの試験（3 件）と、文書の行です。CI で Keycloak は起動しません。

限界：`acr`・`auth_time`・`iat`・`nonce`・`session_state` の名前のマッパーは実測していません（ソースの読みだけ）。ユーザーのキャッシュ（`UserCacheSession`）を通らない経路と、データベースの照合順序に左右される検索は確かめていません。版が変われば挙動は変わりうるので、モジュールは自組織の環境で確かめるよう書いています。

### p04-design-checklist.R13（未着手）

13 項目のうち「名前」（p04-design-checklist.R3。L34 はあるが要件は #3 の担当で未着手）と「形」（p04-design-checklist.R6。L36 が無い）が残っていて、「1 つでも答えられない項目があれば載せない」を規則で言い切れません。どちらも #3 の担当で、この作業の範囲の外です。R3・R6 が実装済みになれば、`lint:R1` と `registry:README#slide-61-map` に印を置いて実装済みにできます。

### p07-trust-boundary.R3（後回し）

SQL Server の `SESSION_CONTEXT` を `@read_only = 1` で設定し、述語で接続主体も確かめることは、SQL Server のエンジンでしか確かめられません。**オフラインで忠実に試す方法はありません**：Postgres の試験（`db-context-override`）は別のエンジンで、SQL の構文の検査では「読み取り専用の値を上書きしようとすると失敗する」ことを再現できません。要るものは、SQL Server（`mcr.microsoft.com/mssql/server`、メモリ 2 GB 以上）を `tools/runtime_tests/compose.yaml` に足した live の試験です。CI で動かすかは作成者が決めます。

**作成者の判断（2026-12-21）：後回し（#21）。理由は「SQL Server の環境が要る」。** trace-5 の 5 件（`deferred:live-environments`）と同じに直しました：`owner_issue` を #21、`status: 後回し`、`tier: full`（`tier_changes` に core → full を記録）、計画の項目の先頭に `deferred:live-environments`（題に SQL Server を足した）、元の項目は着手するときの行き先として残し、`note` に理由・#21 へのリンク・要るものを書きました。

## 3. 誤検知の測定

対象は 12 件の設計書：記入例 A・B、パイロット B・C（凍結の記録）、較正の seeded A〜D と対照 A〜D。main（b176cc6）とこのブランチで `claim_lint --format json` を流して比べました（較正の設計は `calibration_check.materialize` で写した）。

| 検査 | 機会 | 指摘（どこで） | 誤検知 | 採否 |
| --- | --- | --- | --- | --- |
| L55 | 1（記入例 B の H14） | 0 | 0 | 採用（warn） |
| R6b | 27（凍結のパイロットを除く。記入例 3、較正 24） | 24（較正の 8 件に 3 件ずつ。列が新しいだけ） | 0 | 採用（warn）。#118 の R13 と同じく「新」として `LINT_LATER` に記録 |
| L14 の版の部分 | 75（記入例 B 11、seeded-b・対照 B 15 ずつ、seeded-d・対照 D 17 ずつ） | 0 | 0 | 採用（warn） |
| R3b の Cognito の部分 | 0 | 0 | —（測れない） | 採用（warn。反例と通る例の試験だけ） |
| （捨てた）R3b の失敗の部分：拒否を求める | 記入例 A 3・B 7・パイロット B 1・seeded-b・対照 B 2 ずつ | 4 件が正しい設計（上の 2.） | 4 | 捨てた |
| （作らなかった）R3b の失敗の部分：`on_missing` が無い | — | — | — | R1 と同じなので作らなかった |

- **パイロット B・C**：R6b を `frozen_designs.yaml` の `rules_not_run` に足しました（R6b は `catalog_answers.yaml` と `claims.yaml` を読み、どちらも sha256 で固定済み）。新しい指摘は無く、`render --check` も OK です
- **較正の記録**：`tools/calibration_check.py` の `LINT_LATER` に R6b を 1 件ずつ足し、`design.md` の sha256 が変わったので `RENDER_DRIFT` を更新しました（PR #96・#115・#119 の書き方）。凍結した設計書と答えのファイルは変えていません
- **記入例**：A・B に `represented_by`、B の H14 に `caller_kind: agent` を書きました。どちらも新しい指摘 0。B のレビューの記録の古い行は 15 のまま（H14 には確認の印が無い）

## 4. 確かめたこと

- `python tools/calibration_check.py check`：OK
- `python tools/trace_check.py`・`--tier core`：OK（core 未着手 49・実装済み 440）
- `catalog_check`・`template_check`・`review_check`・`review_triage --check`・`check_slide_refs templates`・`build_claims_viewer --check`：OK
- 記入例 A・B とパイロット B・C の `render --check`：OK。記入例 B の `review_record check` と `report --check`：OK
- pytest はファイルごとに、時間の上限つきで流しました。ブラウザの試験は、メモリが足りないので流していません（CI で確かめる）
- 新しい試験：`tools/tests/test_core_misc_pass2.py`（28 件。Keycloak の記録を読む 3 件は 2026-12-21 に足した）

## 5. 残したこと

- 新しい検査を error に上げるかは、次のメジャー版で、機会が増えてから測り直して決める（R3b の Cognito の部分は機会 0、L55 は 1）
- Keycloak の `acr`・`auth_time`・`iat`・`nonce`・`session_state` の名前のマッパーの実測
- SQL Server の live の試験（#21 に後回し）
- p04-design-checklist.R13 は #3 の R3・R6 の後

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による判断と測定で、人による検証ではありません（#20）
