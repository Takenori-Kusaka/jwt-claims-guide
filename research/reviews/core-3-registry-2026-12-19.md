# 点検の記録：台帳 v1 の値の規則 R11〜R14 と、core の 28 件の実装済み（#3・#2・#16・#17、PR #118）

- 点検：作成とは別の LLM のセッション（Claude）が点検した（2026-12-19）。反例は一時ディレクトリの写しに入れ、リポジトリには下の「直し方」だけを入れた
- 人による点検は未実施（#20）。作成者が 1 日以上空けた見直しも未実施
- 区分は 誤り／過大／不一致／曖昧（`templates/CONTRIBUTING.md` の 2.）

## 点検した件数

| 対象 | 件数 |
| --- | --- |
| 凍結した記録（`research/pilot/scenario-b`・`scenario-c`）のファイルの変更 | 0 件（PR は `frozen_designs.yaml` だけを変えた）。パイロット B の `claims.yaml` の sha256（CRLF を LF に読む）は固定の値 `3f8331…7027` と一致 |
| 凍結した記録と記入例の `render --check` | 4/4 OK（パイロット B・C、記入例 A・B） |
| 一次資料の文（下の表） | 7/7 資料で一致（OpenID Connect Core §10.1.1 の「知らない kid で取り直す」は規範語の無い説明文） |
| 28 件の要件の文・スライドの本文と、規則のコード・試験 | 28/28 で、確かめるものがある（規則 26、行列の節から指す実行テスト 1、E-fapi-no-rotation.2 と L62 1） |
| 規則ごとの反例と通る例（`tools/tests/test_registry_rules.py`） | 27/27 通過。L62 の E-fapi-no-rotation.2 は試験に無く、写しで確かめた（client_type: fapi で sender_constraint が none なら warn、dpop・mtls なら出ない） |
| 誤検知の測り直し（main と PR の差、8 設計） | 増えたのは較正の対照 4 つの R13（13・11・7・3 件）と記入例 B の R12 EXT_AT 2 件（理由つき）だけ。パイロット B・C と記入例 A は指摘の数が同じ（B の FROZEN の info の文だけが変わり、生成した節には入らない） |
| `calibration_check.py check` | OK。LINT_LATER の追加は R13 72 件＋R11 1 件（seeded-d の仕込んだ誤り）で、#104 の R4 と同じ扱い |
| 観点書の振り分け（`review_triage_audit.py`） | 42/42 問で、引いた規則が指摘を出す（dc-02・dc-04・dc-08 は C-tenant-id の列を消す変異で R13 +1） |
| 既存の試験の期待値の変更（4 ファイル） | 4/4 が、R11〜R14 の追加と dc-02・04・08 の移動から計算どおり |

一次資料（2026-12-19 に読んだ）：

| 資料 | URL | 確かめた節 |
| --- | --- | --- |
| RFC 9068 | https://www.rfc-editor.org/rfc/rfc9068.html | §2.1（typ に media type を入れる MUST、値は at+jwt が SHOULD）、§2.2（iss・exp・aud・sub・client_id・iat・jti が REQUIRED）、§4（at+jwt か application/at+jwt 以外を拒否） |
| Transaction Tokens（草案 -11、2026-07-30。最新版） | https://datatracker.ietf.org/doc/html/draft-ietf-oauth-transaction-tokens-11 | §9.1（typ txntoken+jwt が MUST）、§9.2（iat・aud・exp・txn・sub・scope・req_wl が REQUIRED、tctx・rctx が RECOMMENDED、iss が OPTIONAL） |
| JARM（Final） | https://openid.net/specs/oauth-v2-jarm.html | §2.1（iss・aud・exp を always contains、寿命 10 分以内が RECOMMENDED） |
| RFC 8417 | https://www.rfc-editor.org/rfc/rfc8417.html | §2.2（exp は NOT RECOMMENDED、txn は OPTIONAL で関連する JWT の相関） |
| FAPI 2.0 Security Profile（Final） | https://openid.net/specs/fapi-security-profile-2_0-final.html | §5.3.2.1 の 4.（送信者制約つきの AT だけを出す）・9.（RT のローテーションは例外的な事情のほか使わない）・Note 1 |
| RFC 8707 | https://www.rfc-editor.org/rfc/rfc8707.html | §2（AS は示された resource に AT の宛先を限る SHOULD） |
| OpenID Connect Core 1.0 | https://openid.net/specs/openid-connect-core-1_0.html | §10.1.1（unfamiliar な kid で jwks_uri を取り直す説明、外した鍵を一定期間残す SHOULD）、§5.1（email_verified） |

ブラウザのテストは、メモリの制約でこの点検では流していない（CI の結果を見る）。

## 指摘と反映

| 対象 | 区分 | 指摘 | 直し方 |
| --- | --- | --- | --- |
| `templates/CHANGELOG.md`、`core-3-registry.md` の 6. | 誤り | 「パイロット B・C の `rules_not_run` に R11〜R14 を足した」。足したのは B だけで、C は R11〜R14 が何も出さない（`frozen_designs.yaml` と `test_claim_lint_semantic.py` のとおり） | B だけと書き、C は足していない理由を書いた |
| `templates/CHANGELOG.md`、`core-3-registry.md` の 5. | 誤り | 較正の R13 の件数を「2〜15 件」。最少は seeded-d・control-d の 3 件 | 3〜15 件にした |
| `templates/review/triage.yaml` の dc-02 | 不一致 | 理由に「独自クレームの prior_art_search の必須は案」が残り、R13 で実装したことと食い違う | その文を消した |
| `templates/review/triage.yaml` の dc-08 | 過大 | 問いは「受け手は完全一致で比べるか」まで言うが、R13 は value_normalization の欄があることだけを見て、`compare: case_insensitive` でも指摘しない（写しで確かめた） | 理由に、compare の値は規則が見ないことを書いた。区分は動かさない（要件 p04-design-checklist.R8 は「答える」で、欄の `compare` は必須。完全一致は p04-case-and-characters.R3 の実行テストが見る） |
| `templates/registry/token_types.schema.json` の client_type の `$comment` | 曖昧 | `Trace:` が 2 度書かれている | 反映しない（trace_check は通る。次に触るときに 1 つにする） |
| `registry_rules.py` の R12 | 曖昧 | typ が `application/at+jwt` でも warn になる。RFC 9068 §4 の受け手は受け入れるが、§2.1 は at+jwt を SHOULD とするので、指摘は文に合う | 反映しない |
| `templates/examples/scenario-b/design.md` の 3.3（送信者制約の比較） | 不一致 | 記入例 B の warn が 7 から 9 に増えた（EXT_AT の R12、理由つき）のに、生成した比較の表が古く、CI（claims）が落ちた | `variant_compare.py --write` で作り直した |
| `templates/examples/scenario-b/review-report-2026-11-23.md`、`test_review_record.py` | 不一致 | 記入例 B の 10 行（C-acr・C-roles・C-tenant-id など）に答えの列を足したので、2026-11-23 のレビューの記録で確認済みの印が古くなり、CI（trace・browser）が落ちた | `templates/CONTRIBUTING.md` 3. の手順どおり、記録は変えずにレポートを作り直し、変わった行を `CHANGED_AFTER_REVIEW` に足した |
| パイロット B の FROZEN の info | 曖昧 | 省いた指摘が 1 件ずつ並び、同じ行が繰り返される（R12 KC_AT が 2 回など）。生成した節には入らない | 反映しない |

R13 が較正の対照の全設計で出る件は、#104 の R4 と同じく「新しく求める列が無い」だけで、較正の期待値を変えず LINT_LATER に 1 件ずつ載せる扱いが一貫している。誤検知としては数えない、とする記録の判断に同意する。

## 残ること

- R12 の JARM・SET、R13 の encoding・correlate_by、R14 の件数・email_verified・数値の ID・複数の IdP の sub、L62 の E-fapi-no-rotation.2 は、測る機会が 0 か少ない。error に上げる前に、機会のある設計で測る
- R13 は答えがあることだけを見る。答えの中身（探した記録が本当か、compare が exact か）は観点書と実行テスト
- スライドは `docs/slides.json` の本文（22 枚）で読んだ。p04-design-checklist の「比較」は完全一致で比べることまで言うが、R13 は compare の値を見ない（上の dc-08）

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による整理で、人による検証ではありません
