# パイロット（#9）の正誤と補足

> **LLM による点検。人による検証ではない。** 人による点検は未実施（#20）。

- 対象：[`pilot.md`](pilot.md) と、パイロットの記録（`research/pilot/`）
- 日付：2026-12-19（#9 を閉じる前の事実の点検）
- 点検の記録：[`research/reviews/pilot-9-2026-12-19.md`](../reviews/pilot-9-2026-12-19.md)
- このファイルを別に置く理由：`research/pilot/scenario-b`・`scenario-c` は凍結した記録です（`tools/claim_lint/frozen_designs.yaml`）。4 回のレビューの記録も、`research/pilot/commitments.txt` の sha256 と結ばれています。どちらも直しません。`pilot.md` の本文も、書いた時点の記録として残し、正誤と補足をここに集めます

## 1. pilot.md の正誤

| # | 場所 | 区分 | 書いてあること | 正しくは | 出典（一次資料） |
| --- | --- | --- | --- | --- | --- |
| E1 | 1. の B の 4（F06・R2-22 の要約） | 曖昧 | 「公開クライアント向けの節（RFC 9700 §4.14.2）」 | §4.14.2 は公開クライアントだけの節ではありません。RT を出すかのリスク評価（MUST）と、scope・リソースサーバーへの束縛（MUST）は全クライアントに掛かります。**公開クライアントに限られるのは、送信者制約かローテーションで再送を検知する MUST だけです**。機密クライアントについては「RFC 6749 が、発行先のクライアントしか RT を使えないことを既に求めている」と書いています。指摘の中身（機密の BFF のローテーションの根拠にならない）は変わりません | RFC 9700 §4.14.2「Recommendations」 https://www.rfc-editor.org/rfc/rfc9700#section-4.14.2 |
| E2 | 5. の B-1 のメモ | 曖昧（未確認と書いた点が確かめられた） | 「Okta もカスタム認可サーバーを分ければ宛先を分けられるはずだが、Okta の側は未確認（点検者の記憶による）」 | **確かめた**：カスタム認可サーバーは作るときに Audience を設定します。1 つのサーバーに複数の Audience を持たせることもでき、`resource` パラメータで求める宛先を指定できます。つまり、サーバーを分けなくても宛先を分けられます。B-1 の「scope が唯一の手段ではない」という読みは強まります | Okta Developer「Create an authorization server」 https://developer.okta.com/docs/guides/customize-authz-server/main/ （「Create an authorization server」の節） |
| E3 | 3. の L69 の行、1. の R2-only の R2-13 | 曖昧（未確認と書いた値の補足） | 「Okta の groups の上限が未確認」（R2-13 の要約） | **補足**：Okta のグループの関数は、返す数の上限を 1〜100 の式で指定します。認可コード（PKCE を含む）のフローに限り、返す数の上限を任意の値にできると書かれています。Entra の 200 は JWT の値です（SAML は 150）。L69 の行の「200（Entra のグループの上限に合わせた）」は、Entra の JWT については正しい値です | Okta Developer「Customize tokens returned from Okta with a dynamic allowlist」 https://developer.okta.com/docs/guides/customize-tokens-dynamic/main/ ／ Microsoft Learn「Access token claims reference」の「Groups overage claim」 https://learn.microsoft.com/en-us/entra/identity-platform/access-token-claims-reference |
| E4 | 3. の「lint だけ」の表の L11 の行 | 過大 | 「Okta・Entra の AT の `sub` を……IdP が既定で出し、外せない」 | 「既定で出す」は一次資料と合います（Entra は `sub` を AT のクレームとして載せ、値は不変・アプリごとの仮名と書く。Okta はカスタム認可サーバーに既定の subject のクレームを用意する）。**「外せない」は一次資料に書かれていません。** Okta は既定の subject のクレームの対応付けを変えられると書いています。Entra は「クレームがあることに依存しない」と書いています。「欠陥ではない」という結論は、「外せない」ではなく「入口だけが読み、内部トークンには写さない」ことに拠ります | Microsoft Learn「Access token claims reference」（`sub` の行） https://learn.microsoft.com/en-us/entra/identity-platform/access-token-claims-reference ／ Okta Help「Create API access claims」 https://help.okta.com/oie/en-us/Content/Topics/Security/api-config-claims.htm |
| E5 | 0. の検査の表の claim_lint の行 | 不一致（時点の差） | B は info 16、C（`--profile lite`）は info 9 | 2026-12-19 の main（b18afa4）では B は info 17、C は info 10 です。増えた 1 件は、#63 で足した凍結の記録の info（FROZEN）です。error と warn の数（B は 0・2、C は 0・3、C の Full の profile は error 53）は変わりません | `python tools/claim_lint research/pilot/scenario-b`、`… scenario-c --profile lite` の出力（2026-12-19） |

## 2. 凍結した記録の正誤（直さない）

凍結した設計書と、sha256 で結ばれたレビューの記録の中の誤りです。記録は直さず、ここに書きます。

| # | 場所 | 区分 | 書いてあること | 正しくは | 出典（一次資料） |
| --- | --- | --- | --- | --- | --- |
| E6 | `research/pilot/scenario-b/token_types.yaml` の `issuance_profile.request_protection.rationale` | 誤り | 「resource indicators も Entra・Cognito で使えない」 | **Cognito は使えます。** Cognito は resource binding（RFC 8707 の resource indicators）に対応し、managed login の認可コード・implicit の要求に `resource` を付けると、AT の `aud` にその値が入ります（利用者のフローだけ。M2M の client credentials では使えない）。Entra の側（v2.0 は宛先を scope で決める）は、この点検では確かめていません。書き手は要求の概要の「Cognito（模擬）……アクセストークンに `aud` が無い」に従っていて、模擬の IdP の前提としては一貫しています | AWS「Amazon Cognito Developer Guide」の「Scopes, M2M, and resource servers」の「Resource binding」 https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-define-resource-servers.html#cognito-user-pools-resource-binding ／ 同「Understanding the access token」の `aud` https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-access-token.html |
| E7 | `research/pilot/scenario-c/token_types.yaml` の `TOOL_AT` の `refs` | 不一致 | ID は「MCP Authorization Security Considerations（2026-07-28）『Access Token Privilege Restriction』」、URL は `…/2026-07-28/basic/security_best_practices` | URL は「Security Best Practices」の手引き（`/docs/2026-07-28/tutorials/security/security_best_practices`）へ転送されます。ID の節は `…/2026-07-28/basic/authorization/security-considerations` にあります。節の中身（自分宛てでないトークンを受けない、受け取ったトークンを上流へ渡さない）は、行の理由を支えます | MCP Authorization Security Considerations「Access Token Privilege Restriction」 https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations |
| E8 | `research/pilot/scenario-b/claims.yaml` の `C-azp` の `refs` | 曖昧 | `guide-slide` の `p02-registered-claims` を、Keycloak の AT の `azp` の照合の根拠に引く | このスライドは RFC 7519 の 7 つの登録クレームと RFC 9068 の必須クレームの話で、`azp` に触れません。`azp` の定義は、同じ行の OpenID Connect Core 1.0 §2（ID トークンの `azp`）が支えます。AT の `azp` は Keycloak の挙動で、行の根拠には出ていません | OpenID Connect Core 1.0 §2「ID Token」 https://openid.net/specs/openid-connect-core-1_0.html#IDToken |

## 3. 確かめて一致したもの

pilot.md とレビューの要約が、一次資料と合っていたものです。

| 場所 | 中身 | 出典 |
| --- | --- | --- |
| 1. の C の R1 だけ（F19） | RFC 8693 §4.1：受け手はトップレベルのクレームと今の行為者だけで判断し、入れ子の `act` は情報にとどめ、アクセス制御の判断に使わない | https://www.rfc-editor.org/rfc/rfc8693#section-4.1 |
| 5. の B-1 | Cognito の AT の `aud` は、resource binding を求めたときだけ入る。ページ名は「Understanding the access token」 | https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-access-token.html |
| 5. の B-1 | ケーススタディ `cs/scen_b.py` の `ext_audience` は、Keycloak だけがサービスごとの値で、ほかの IdP はサービスによらず同じ値 | `Takenori-Kusaka/jwt-claims-casestudy@080b8da` の `cs/scen_b.py` 65〜66 行 |
| 5. の B-1 | ケーススタディは B の scope・scp を「不採用・不要」とし、「クライアントごとに許した操作の範囲は区別できない」と書く | 同 `catalog/decisions/part*.json`（CLM-0299・CLM-0300・CLM-0304〜0308） |
| 5. のまとめ | ケーススタディの `acr`・`auth_time`・DPoP の行は「未検証（ケーススタディの実験で直接扱っていない）」 | 同（CLM-0206・0209・0212〜0214・0219・0228・0229、C の DPoP の行） |
| 3. の L69 | Entra のグループの超過の上限は JWT で 200 | Microsoft Learn「Access token claims reference」の「Groups overage claim」 |

## 4. 対象外の件数

完了の定義（#13）は、対象外の件数と割合を成果物の冒頭に載せることを求めます。凍結した設計書の冒頭には書けないので、`pilot.md` の冒頭とここに書きます。

| 設計書 | カタログへの回答 | 発行の契機の一覧 |
| --- | --- | --- |
| シナリオ B | 対象外 39 件／全 62 件（63%） | 一覧なし |
| シナリオ C | 対象外 43 件／全 62 件（69%） | 対象外 2 件／全 8 件（25%） |

84 件すべてに、起きない前提（`assumption`）と崩れる条件（`breaks_when`）があります（機械で数えた）。

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による整理で、人による検証ではありません
