# core の未着手の最後の 3 件（core-pass3。#3・#6・#16・#22）

2026-12-21。`templates/trace/requirements.yaml` で tier core のまま未着手だった 3 件を作りました。

**これは LLM（Claude Opus 5.5）による判断と測定で、人の点検ではありません（#20）。** 誤検知の分類（正しい指摘か、誤検知か、新しい列が無いだけか）も LLM が決めました。「実装済み」は、成果物があり、その中から要件を `req:` で指していることを `trace_check.py` で確かめた、という意味です。成果物が要件の文を完全に保証するという意味ではありません。限界は各要件の note に書きました。

作成者の決定（2026-12-19）に従いました：core の要件はすべて作る。新しい検査は warn で入れる。凍結した記録（固定した sha256 と `rules_as_recorded`）は変えず、`rules_not_run` に足すだけにする。新しい配列には `maxItems` を付ける。

## 1. 結果

| 要件 | 担当 | 判断 | 何をしたか |
| --- | --- | --- | --- |
| p11-ownership.R3（発行の設定を変えられるのは発行者の運用者だけ） | #3 | 実装済み | `idp[].config_writers`（任意の列）と R18（warn）。台帳の README の 13.4 |
| p02-check-before-creating.R6（IdP の予約名と、衝突したときの挙動を確かめる） | #6 | 実装済み | カタログの `idp_reserved_collision`（Keycloak は PR #122 の実測から名前ごと、ほかは文書か unknown）と R19（warn） |
| p04-design-checklist.R13（1 つでも答えられない項目があれば載せない） | #16 | 実装済み | R3・R6 が実装済みになったので、R1 の行と台帳の README の 5. に印と対応を書いた（規則は変えていない） |

core の件数は、未着手 3・実装済み 485 から、未着手 0・実装済み 488 になりました（`python tools/trace_check.py --tier core --require-done` が通る）。

## 2. 要件ごとの判断

### p11-ownership.R3（R18）

core-3 の 2 回目（`core-3-pass2.md` の 4.2）は「発行の設定を変えられる者は IdP の管理の権限と CODEOWNERS で決まり、設計書に表れない」として未着手に残しました。`authoritative_writer.configurable_by` を使う案は、値の書き手と設定の権限を区別できず、対照の設計で誤検知になったので捨てています。

#104・#118・#121 の先例（任意の列を足し、当てはまるところで warn の規則が求める）に従い、設計書の `idp` の要素に `config_writers` を足しました。

| キー | 中身 |
| --- | --- |
| `roles` | マッパー・フック・クレームの設定を変えられる IdP の管理のロールかチーム（配列、`maxItems` 20） |
| `codeowners_path` | 設定をコードで置くパス（CODEOWNERS のパターン） |
| `codeowners` | そのパスの持ち主（任意。配列、`maxItems` 20） |
| `note` | 受け手のチームが変更を求めるときの流れ（任意） |

R18 は、独自クレーム（R3b と同じ数え方。`coverage.custom_claims`）をその IdP の種別に載せる要素だけを見ます。そして次を出します。

- `config_writers` が無い
- `roles` か `codeowners_path` が空
- `roles` に誰でも（`*`・all・everyone・anyone・any・全員・誰でも）がある

誰でもかどうかは値の全体で比べ、文は読みません。そのため、否定の言い回し（「全員ではなく」）や語の一部（`all-idp-admins`）では出ません（試験 `test_r18_reads_the_whole_value_not_the_text`）。製品の IdP と組織の発行者（`kind: self_built`）の両方を見ます。

計画の項目は `[registry:claims#authoritative_writer, deferred:codeowners]` から `[lint:R18, registry:README#config-writers]` に替えました。`authoritative_writer` は値の書き手で、印を置く場所ではありません。`deferred:codeowners`（台帳から CODEOWNERS を作る）は #7 の後回しのまま残っています。

限界：書いたロールが本当に発行者の運用者のものかは見ません。CODEOWNERS のファイルと IdP の権限の割り当てが書いたとおりかも見ません。

### p02-check-before-creating.R6（カタログの `idp_reserved_collision` と R19）

core-6 の 2 回目は「衝突したときの挙動が一次資料に無い」として未着手に残しました。その後、PR #122 で Keycloak 26.8.0 を実測し、記録を `tools/tests/fixtures/claim_lint/keycloak/mapper-*.json` に残しています。この記録から、カタログ（`templates/catalog/issue_events.yaml`）に `idp_reserved_collision` を足しました。形は `hook_on_failure` に合わせています（IdP ごとに result・note・出どころを持ち、確かめていなければ unknown）。

| IdP | result | 中身 | 出どころ |
| --- | --- | --- | --- |
| Keycloak 26.8.0 | by_name | sub・azp・aud は上書き、jti・typ・exp・iss・scope は無視（警告のログだけ）。下の階層（iss.sub）も無視（すべて basis: measured）。acr・auth_time は上書き、iat・nonce・session_state は無視（basis: source） | 実測の記録（2026-12-21）、`OIDCAttributeMapperHelper`（タグ 26.8.0） |
| Auth0 | ignored（basis: documented） | 「トランザクションは失敗しないが、その独自クレームはトークンに足されない」 | Auth0 Docs「Create Custom Claims」冒頭の段落（最初の見出し General restrictions の前。2026-12-19 に確認、2026-12-21 のレビューで節の位置を直した） |
| Cognito | unknown | 変えられないクレームの一覧はあるが、変えようとしたときの挙動は確かめていない | Cognito Developer Guide「Pre token generation Lambda trigger」 |
| Okta | unknown | 予約のクレームの一覧だけで、挙動は書いていない | Okta Developer「OpenID Connect & OAuth 2.0 API overview」 |
| Entra | unknown | restricted claim set は変えられない、とあるだけ | Microsoft Learn「Claims customization reference」 |

**指示との違い（作成者に確かめてほしい点）：** 指示は Auth0 を、測っていない IdP（unknown）に数えていました。しかし Auth0 には、衝突したときの挙動を書いた一次資料の文があります（`tools/claim_lint/idp_reserved.yaml` の L34 の一覧と同じページ、2026-12-19 に確認）。そこで「推測で書かない」の趣旨に沿って、`basis: documented` で ignored にしました。実測はしていません。unknown に戻すなら、この 1 つの値と試験の 1 行を変えるだけで済みます（R19 は Auth0 を見ないので、指摘は変わりません）。

`catalog_check.py` の COLUMNS は、5 つの IdP のそれぞれについて次を確かめます。
- result と note がある
- unknown でなければ出どころ（Keycloak・Auth0 などの製品は確認日も）がある
- unknown に names・basis を書いていない（推測を書かせない）
- by_name の各名前の result と basis が決まった値

R19（warn）は、カタログが名前ごとの挙動を持つ IdP（今は Keycloak だけ）について、設計が足すクレームの名前を比べます。除くのは L34 と同じく、`idp_defined`・`registered_ref`・既定どおりの行です。名前空間を付けた名前の全体か、点で区切った名前の先頭か、`path` の先頭が予約名なら、挙動と出どころを添えて出します。

Auth0・Cognito は L34 が一覧と比べるので、R19 は重ねて出しません。Okta・Entra は挙動が unknown なので比べません。

オフラインの試験（`test_catalogue_keycloak_matches_the_recorded_tokens`）は、カタログが measured とした名前を、記録したトークンと突き合わせます。上書きの名前はマッパーの値になっており、無視の名前は Keycloak の値のままでサーバーのログに出ていることを確かめます。CI で Keycloak は起動しません。

計画の項目の `template:modules/M_idp_keycloak#immutable-claims`（5. 外せないクレーム）は、衝突の行がある `#limits`（11.）に替えました。L2・L34 の行と、カタログの `_trace` にも印を置きました。

限界：
- Okta・Entra の予約名は比べません。一覧は文書にありますが、挙動が unknown で、L34 の一覧にも入れていません。L34 に入れると、L34 の既存の結果が変わります
- Keycloak の 5 つの名前（acr・auth_time・iat・nonce・session_state）は、ソースを読んだだけです
- 版が変われば挙動は変わりえます

### p04-design-checklist.R13（R1 の門）

core-misc-pass2 は、13 項目のうち「名前」（R3）と「形」（R6）が #3 の担当で未着手なので、R13 を未着手に残しました。R3（L34）と R6（R17）は core-3 の 2 回目で実装済みになっています。

R1 は、答えの列の多く（`usage`・`volatility`・`on_missing`・`max_bytes`・`authoritative_writer` など）を、トークンに載せる行（`採用`・`既定どおり`）だけに error で求めます。そのため、答えが揃わない行は載せる行にできず、`status: proposed` のまま（載せないと決めたら `却下`）になります。答えは台帳の列に残り、受け手は `consumers` に登録します。観点書の `dc-gate`（もとから R13 の印がある）が、1 つでも No・空欄のクレームが載っていないかを問います。

この対応を、台帳の README の 5.（`registry:README#slide-61-map`）と、`RULES.md` の R1 の行に書いて、印を置きました。規則のコードは変えていません。試験は、載せる行で答えを欠くと R1 の error になり、同じ行を却下にすると R1 が出ないことを確かめます。

限界：一部の項目（既存・ツール・書き手・比較・欠落の一部、名前、形）は warn の規則（R13・L34・R17）が見ます。そのため、答えが欠けても載せる行のまま通ります（error にするかは次のメジャー）。答えの中身が正しいかは観点書で見ます。

## 3. 誤検知の測定

対象は 12 件の設計書です。記入例 A・B、パイロット B・C（凍結の記録。凍結を外した写しでも測った）、較正の seeded A〜D と対照 A〜D を測りました。main（09a32ad）とこのブランチで `claim_lint --format json` を流して比べました（較正の設計は `calibration_check.materialize` で写した）。**main とブランチの違いは R18 の指摘だけ**でした（ほかの規則の指摘は 12 件とも同じ）。

| 検査 | 機会 | 指摘（どこで） | 誤検知 | 採否 |
| --- | --- | --- | --- | --- |
| R18 | 15（記入例 A・B 各 1、パイロット B 1、較正 12（seeded・対照の A・C は 1、B・D は 2）。パイロット C は独自クレームを載せる IdP の種別が無く 0） | 記入例は列を書く前に各 1、書いた後に 0。較正 12（列が新しいだけ）。凍結を外したパイロット B 1（列が新しいだけ） | 0 | 採用（warn）。#118 の R13・core-misc-pass2 の R6b と同じく「新」として `LINT_LATER` に記録 |
| R19 | 16（記入例 A 4・B 9、パイロット B 3。較正は Keycloak の設計が無く 0） | 0 | 0 | 採用（warn）。反例は試験で確かめた |
| catalog_check の idp_reserved_collision | — | 0（カタログは OK） | — | 採用（error。カタログの形の検査） |

- パイロット B・C：R18・R19 を `frozen_designs.yaml` の `rules_not_run` に足しました。どちらも `catalog_answers.yaml`（sha256 で固定済み）と `claims.yaml`（両方の記録で固定済み）を読みます。固定した sha256 と `rules_as_recorded` は変えていません。`render --check` は OK です
- 較正の記録：`tools/calibration_check.py` の `CORE_PASS3`（`LINT_LATER` に 1 件ずつ）と、design.md の `RENDER_DRIFT` の sha256 を 8 つ更新しました。凍結した設計書と答えのファイルは変えていません
- 記入例：A・B に `config_writers` を書きました。新しい指摘は 0 件です

## 4. 確かめたこと

- `build_claims_viewer`（作り直した）と `--check`：OK
- `trace_check`（全体・`--tier core --require-done`・`--tier full`）：OK
- `template_check`・`review_check`・`calibration_check check`・`catalog_check`・`review_triage --check`・`check_slide_refs templates`：OK
- 記入例 A・B とパイロット B・C の `render --check`：OK
- pytest はファイルごとに時間の上限をつけて流しました。ブラウザの試験は流していません（CI で確かめる）
- 新しい試験：`tools/tests/test_core_pass3.py`（35 件）

## 5. 残したこと

- R18・R19 を error に上げるかは、次のメジャー版で、機会が増えてから測り直して決める（R19 は指摘 0、R18 は較正では列が新しいだけ）
- Okta・Entra・Cognito の衝突時の挙動の実測（#21 の実行環境）。測れたら `idp_reserved_collision` を by_name にすれば R19 が読む
- Keycloak の 5 つの名前（acr・auth_time・iat・nonce・session_state）の実測
- 台帳から CODEOWNERS を作ること（`deferred:codeowners`、#7）

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による判断と測定で、人による検証ではありません（#20）
