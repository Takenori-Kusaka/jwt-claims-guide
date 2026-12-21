# 点検の記録：#4 の完了の残り（2026-12-21）

- 作成：2026-12-21。作成とは別の LLM のサブエージェント（Claude、Opus 5.5）が一次資料を開いて引用を返し、作成のセッションが直した。抜き取りのやり直しは、直し方を知らせていない別のサブエージェントが行った。人による点検は未実施（#20）
- 対象：`research/reviews/templates-mvp-2026-11-23.md` の 5. で未反映だった指摘（B の約 20 件、抜き取りの #456・#411、候補の注記の曖昧 5 か所、K2 の管理画面）と、#4 の完了基準の残り（保護の要件表の生成、L21 のシーケンス図）
- 区分は 誤り／過大／不一致／曖昧（`templates/CONTRIBUTING.md` の 2.）
- 範囲外：人の記入時間の測定と README の時間の欄（作成者の判断で #20 に外した）

## 1. 根拠の直し（B・#456・#411）

一次資料（rfc-editor.org の RFC 8725・9068・7515・8693・9396、openid.net の OpenID Connect Core 1.0、ietf.org の draft-ietf-oauth-transaction-tokens-11、NIST IR 8587（2026-09 の最終版）、NIST SP 800-63C-4、NIST SP 800-57pt1r5、CSRB 報告書（2024-03-20）、e-Gov の個人情報の保護に関する法律）を 2026-12-21 に開いて確かめた。

| 対象 | 区分 | 指摘（一次資料で確かめたこと） | 直し方 |
| --- | --- | --- | --- |
| `M_token_validation#validation-order` の 4（iss）、`#issuer` の許可リスト、`M_multitenancy` のテナントごとの発行者 | 一部 | RFC 8725 §3.8 は「鍵がその発行者のものか」で、完全一致は書いていない。完全一致は RFC 9068 §4（MUST exactly match） | RFC 9068 §4 を足し、§3.8 は鍵と発行者の対応に限った |
| `#validation-order` の 8（必須クレーム） | 一部 | 必須の一覧は RFC 9068 §2.2 | §2.2 を足した |
| `#alg` の none | 不一致 | none を名指しするのは RFC 8725 §3.2（none は別の手段で守られるときだけ使う。SHOULD NOT はライブラリが求められずに none を作ることへの要求）と RFC 9068 §4（MUST reject） | §3.1 を §3.2 と RFC 9068 §4 にした |
| `#header-params` の jwk・x5c、`#validation-order` の 3（署名） | 一部 | RFC 8725 §3.10 は jku・x5u（SSRF）と kid の注入だけで、jwk・x5c を扱わない | jwk・x5c は RFC 9068 §4（AS が示す鍵を使う）と OpenID Connect Core 1.0 §3.1.3.7 にした。§3.10 は「jku・x5u」「kid の注入」と添えた |
| `#key-rotation` の周期 | 過大 | SP 800-63C-4 は §3.6.1 で更新の手順を信頼の取り決めで決めるとするだけで、周期は無い | §3.6.1 に絞り、周期の例は CSRB 勧告 6（例：毎月）とした |
| `#key-rotation` の先に公開する時間、`#jwks-cache` の知らない kid | 過大 | OpenID Connect Core 1.0 §10.1.1 は、知らない kid で取り直すことまで。先に公開する時間・取り直しの間隔の下限は無い（スライドでも並びは筆者の推奨、下限は Microsoft の例） | 何を支えるかを括弧で書き、先に公開する時間は筆者の提案（追跡 #4）にした |
| `#jwks-cache` の負のキャッシュ（抜き取りの #456） | 過大 | どの一次資料・スライドにも無い | 筆者の提案（追跡 #4）にした |
| `M_authz_pdp#layers` の粗い層 | 一部 | roles・groups は RFC 9068 §2.2.3.1。§2.2.3 は scope だけ | §2.2.3・§2.2.3.1 にした |
| `00_core#hop-table` の範囲、`M_idp_keycloak#token-exchange-downscope` | 過大 | 「下流は上流を超えない」は RFC 8693 §5・RFC 9396 §9.1 に無い。§5 は scope で絞ることを勧めるだけ、§9.1 は宛先ごとの絞り込み | 規則の出どころをスライドと書き、筆者の提案（追跡 #6）を根拠の行に足した。範囲の行は RFC 9396 §6 に替えた |
| `P1#login-id-token` の認証の強さ | 一部 | acr・auth_time を確かめる手順は OpenID Connect Core 1.0 §3.1.3.7 | §3.1.3.7 を足した |
| `P4#tool-scopes` のワイルドカード | 過大 | IR 8587 にワイルドカードの語は無い | §5.3.1.3（範囲を必要最小に限る）に替え、ワイルドカードの語が無いことを添えた |
| `M_privacy_minimization#audit-log` のトークンの種類 | 一部 | jti は IR 8587 の表 6 に無い。近いのは §5.2.1.1 の 6（トークンの識別子） | 表 6 に無いことを添え、§5.2.1.1 を足した |
| `M_privacy_minimization#audit-log-protection`（抜き取りの #411） | 一部 | 第 23 条は安全管理措置。保存期間は第 22 条の消去の努力義務で、期間の定めは無い。ハッシュは法に無い | 第 22 条を足し、ハッシュは筆者の提案で「法は保存期間もハッシュも定めていない」と書いた |

## 2. 候補の注記（模範の理由の点検の曖昧 5 か所）

#13 の規約として、`templates/CONTRIBUTING.md` の 1.「書き方の決まり」に「候補の注記に採否の言葉だけを書かない」を足し、`tools/template_check.py` の T7 で、出どころの無い「（避ける）」「（使わない）」「（推奨）」を error にした。指摘の 5 か所のほか、同じ形の 8 か所も直した（計 13 か所）。

| 対象 | 区分 | 指摘 | 直し方 |
| --- | --- | --- | --- |
| `P5#txn-token` の書き手・アクセス元・運び方、`P4#agent-identity` のなりすまし、`M_token_validation#issuer` の許可リスト（指摘の 5 か所） | 曖昧 | 「（避ける）」「（使わない）」がテンプレートの採否に読める | 出どころを書いた：slide:p04-single-issuer、slide:p06-access-context、draft-ietf-oauth-transaction-tokens-11 §12 の MUST NOT（Authorization ヘッダー）、slide:p10-agent-identity（RFC 8693 §1.1 は区別の定義だけ）、RFC 9068 §4 の MUST |
| 同じ形の 8 か所（P4 の共有・申告どおりの宛先・エージェントの申告、P5 の直接の通信相手、M_token_validation の鍵の集合の共有・DB の既定・鍵のファイル・漏えい時） | 曖昧 | 同上 | slide（p10-agent-identity・p10-human-approval-evidence・p06-validation-split・p00-incident-signature-valid・p07-db-token-auth）、CSRB 勧告 6、NIST SP 800-57pt1r5 §5.5・§5.5.2・§9.5.4、筆者の提案（追跡 #4。パイロット #9 の O8）を書いた |

## 3. 保護の要件表の生成

`claim_lint render` に節 `protection-table` を足した（`tools/claim_lint/RENDER.md` の 1.）。`00_core.md` の 10. と記入例 A・B の design.md に区間を置き、`render --write` で生成した（A 20 行・うち流出防止も要る 3、B 38 行・うち 5）。CI の `render --check`（`.github/workflows/claims.yml`）は区間のすべてを比べるので、ほかの生成の表と同じく食い違いを見つける。テストは `tools/tests/test_claim_lint_render.py` の 2 件。

## 4. L21 のシーケンス図

`L21.sequence`（warn。新しい部分なので warn から。`tools/claim_lint/pass2.py`）：design.md の `sequenceDiagram` の矢印の `【<ID>】` が目録に無い、または却下の種別。00_core.md の 7. の例の【目録の ID】は数えない。

| 設計書 | 図の【】 | 指摘 | 誤検知 |
| --- | --- | --- | --- |
| 記入例 A（Lite） | 0 | 0 | 0 |
| 記入例 B | 23 | 0 | 0 |
| パイロット B | 14 | 0 | 0 |
| パイロット C（Lite。例の矢印の 2 か所だけ） | 0（2 か所は数えない） | 0 | 0 |
| 較正の 8 つ（seeded-a・b・c・d、control-a・b・c・d） | 244 | 0 | 0 |

最初の版は例の【目録の ID】を数えてパイロット C に 2 件の warn を出したので、数えないようにした（Lite は Full だけの図を書かない）。凍結の記録（パイロット B・C）と較正の結果は変わらない。記入例 B の変種 sender-none（3.3）は図を書き換えないので、目録で却下した【DPOP】の 2 か所に warn が出る（別のセッションの点検で分かり、比較の表を生成し直した。`issue4-gaps-2026-12-21.md`）。テストは `tools/tests/test_claim_lint_core6_pass2.py` の 5 件（目録に無い ID・却下の ID は指摘する）。

## 5. K2（Keycloak の管理画面での新規作成）

Keycloak 26.8.0（`quay.io/keycloak/keycloak@sha256:27b3230fbabb8c9ff3c66c864cf09dcd8a41aca82e5100679d109ef0eeb05741`、start-dev）を使い捨てのコンテナで起動した。管理画面の Create client のウィザードを、Client ID だけを入れて保存し、送られた本文を記録した。

- 本文の `attributes` に `standard.token.exchange.enabled: false` がある。ソースはタグ 26.8.0 の `js/apps/admin-ui/src/clients/add/CapabilityConfig.tsx`（`defaultValue={false}`）
- 作られたクライアントの属性は `"false"`。Client authentication を ON にした機密クライアントも同じ
- 同じ本文を管理 API で送り直して作ったクライアント（Direct Access Grants だけ ON に変えた。交換の主体のトークンを得るため）からの標準のトークン交換は、400 `invalid_request` で拒否された。属性を `"true"` にした対照は 200

記録は `tools/tests/fixtures/claim_lint/keycloak/admin-console-client.defaults.json`。コンテナは測定の後に消した。カタログの I06、`modules/M_idp_keycloak.md`、`research/template-design/unverified.md` の V31、`templates-mvp-facts.md` の K2 を直した。

## 6. 根拠の中身の抜き取りのやり直し（10%）

- 母数：根拠の要素 510（B の直しの後で、下の一部 4 件を直す前の時点。4 件を直した今の木では 513 で、選んだ番号は今の木の要素とずれる。数え方は `templates-mvp-facts.md` の 3. と同じ。`template_check.py` の `template_files()` の順に、各項目の `根拠：` の行を `split_evidence()` で分け、0 から番号を振る）
- 選び方：`sorted(random.Random(20261221).sample(range(510), 51))`
- 選んだ番号：9, 24, 27, 34, 36, 37, 54, 67, 75, 76, 90, 95, 99, 111, 116, 119, 120, 135, 140, 200, 208, 220, 222, 228, 257, 260, 261, 267, 268, 270, 287, 294, 297, 315, 320, 329, 336, 341, 342, 347, 349, 355, 383, 394, 417, 433, 455, 479, 482, 490, 501
- 点検者：直し方を知らせていない別のサブエージェント。スライド（`deck/*.js`）とリポジトリのファイルは全件読んだ。外部の仕様は RFC 9068・RFC 7515・Txn-Token の草案 -11・ASVS 5.0.0・Keycloak の文書を開いた。RFC 7519・RFC 8725・RFC 9470・OpenID Connect Core・Form Post の 5 件は開かずに判断した（記録の上で区別した）

**結果：支える 44、一部 4、支えない 0、未確認 3**（ケーススタディ 2 件は別リポジトリ、書籍 1 件は手元に無い）。前回（2026-11-23）は 支える 23・一部 23・支えない 1。

| # | 区分 | 中身 | 直し方 |
| --- | --- | --- | --- |
| 9 | 一部 | `README#profile-combination`：パイロットの 6.・7. は迷った記録で、記入欄を付録 D にまとめる決定は支えない | 「迷った記録」と添え、筆者の提案（追跡 #61）を足した |
| 257 | 一部 | `P4#delegation-depth` の「強制する場所＝両方」はスライドに無い | 筆者の提案（追跡 #100）にした |
| 260 | 一部 | `P4#audit-correlation`：草案 §9.2 は txn の定義。記録と監査は §13.2 | §9.2・§13.2 にした |
| 479 | 一部 | `M_token_validation#header-params`：RFC 7515 §6 は jwk・x5c を鍵の指定の手段として挙げ、信じないとは言わない | §6 を外し、OpenID Connect Core 1.0 §3.1.3.7 を足した |

点検者の注記（抜き取りの数に入れない）：#111 のスライド p11-change-procedure は最後の状態を `removed`、テンプレートと台帳は `sunset` と書く（#10 のスライドの直しに回す）。#341 の Keycloak の文書は 26.8.3 の版を読んだ（テンプレートは 26.8.2 を指す）。

## 7. 反映しなかった指摘

| 指摘 | 理由 |
| --- | --- |
| p11-change-procedure の `removed` と `sunset` | スライドの語の不一致で、#10 で扱う |
| 対応表の「問いで満たす＝実装済み」の読み方、R8・L43 の印（2026-11-23 の 5.） | この PR の範囲（#4 の完了の残り）の外。理由は 2026-11-23 の記録のまま |

反映しない理由は、この記録を作ったセッションの判断で、別の点検ではまだ確かめていない。
