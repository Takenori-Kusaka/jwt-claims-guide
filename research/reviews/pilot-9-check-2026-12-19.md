# 点検の記録：パイロット（#9）の事実の点検と正誤のファイルを、マージの前に確かめる（PR #112）

- 点検：作成とも、事実の点検（`pilot-9-2026-12-19.md`）とも別の LLM のセッション（Claude）が点検した（2026-12-19）。一次資料を開き直し、抜き取りで確かめた
- 人による点検は未実施（#20）。作成者が 1 日以上空けた見直しも未実施
- 区分は 誤り／過大／不一致／曖昧（`templates/CONTRIBUTING.md` の 2.）

## 点検した件数

| 対象 | 件数 |
| --- | --- |
| 正誤の 誤り・過大（E6・E4）を一次資料で開き直す | 2/2 が正誤のとおり（E6：AWS「Scopes, M2M, and resource servers」の「Resource binding」 https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-define-resource-servers.html#cognito-user-pools-resource-binding 。RFC 8707、利用者のフローだけ、M2M は不可、`aud` に入る。E4：Microsoft Learn https://learn.microsoft.com/en-us/entra/identity-platform/access-token-claims-reference の「shouldn't take a dependency on a claim being present」と `sub` の行、Okta Help https://help.okta.com/oie/en-us/Content/Topics/Security/api-config-claims.htm の「You can edit the mapping」） |
| ほかの正誤を開き直す（E1・E5・E7） | 3/3 が正誤のとおり（E1：RFC 9700 §4.14.2 https://www.rfc-editor.org/rfc/rfc9700#section-4.14.2 。E5：main（b18afa4）で B は info 17、C lite は info 10。E7：https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations に「Access Token Privilege Restriction」がある） |
| 正誤の「一致したもの」を開き直す | 3/3 一致（RFC 8693 §4.1 https://www.rfc-editor.org/rfc/rfc8693#section-4.1 、Cognito「Understanding the access token」の `aud` https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-access-token.html 、Entra のグループの上限 JWT 200・SAML 150（上の Microsoft Learn）） |
| 正誤が引く凍結した記録の文言（E6〜E8） | 3/3 が記録にある（B の `token_types.yaml` 44 行、C の `token_types.yaml` 170 行、B の `claims.yaml` 375 行） |
| 凍結した記録が変わっていないか | PR の差分は 3 ファイルで、凍結した記録を含まない。`frozen_designs.yaml` の sha256 は 7/7 一致（CRLF を LF に読む） |
| #9 の完了基準の証拠（`close-9.md` の下書き） | 8/8 が実在（ファイル、コミット 155b218・9dc714c・8f421f8、CI の段の名前 2 つと run 50437163022、#9 のコメント 7161927625、#58・#61・#63・#64 が閉じている、4 件の `review_check.py --report` が OK） |
| 指摘の件数の内訳（誤り 1・過大 1・不一致 2・曖昧 4） | 正誤の E1〜E8 と一致 |

Okta の宛先（E2）と Okta のグループの上限（E3）は、開き直していない。

## 指摘と反映

| 対象 | 区分 | 指摘 | 直し方 |
| --- | --- | --- | --- |
| `close-9.md` の下書きの完了の定義 | 不一致 | 「事実の点検は未マージ」と書いてある（マージの後は事実でなくなる） | #9 に投稿するときに、マージのコミットへのリンクに置き換える |

反映しなかった指摘は無い。

## 残ること

- E2・E3 の Okta の値は、この点検では開き直していない
- E6 の Entra の側（v2.0 で RFC 8707 の `resource` を使えるか）は、どちらの点検でも確かめていない

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による整理で、人による検証ではありません
