# 作成者の判断による後回しと、#5 の未着手の要件の点検（対応表 #22）

作成方法：生成AI（Claude）を使って作成。LLM による判断で、人による検証ではありません（#20）

## 目的

- 前回の点検（`research/template-design/trace-18-19-8.md` の「作成者の判断が要るもの」）で判断を仰いだ 6 件について、作成者が 2026-12-19 に決めた後回しを対応表に記録する
- #5（レビューの教材）の未着手の要件 26 件を 1 件ずつ見る。#5 の完了基準は「対応表（#22）でこの issue に割り当てられた要件が、すべて実装済みになっている」

実装済みにしたのは、成果物が要件のとおりに働くものだけです。前回の独立点検（PR #101）で、規則が読まない自由記述が実際の失敗の形なのに実装済みにした件が差し戻されました。今回も、規則や試験が見ない部分が要件の中心にあるものは実装済みにしていません。

## 件数

| | 未着手 | 実装済み | 後回し |
| --- | --- | --- | --- |
| 全体（前） | 356 | 351 | 42 |
| 全体（後） | 339 | 362 | 48 |
| #5（前） | 26 | 94 | 0 |
| #5（後） | 15 | 105 | 0 |
| core（前） | 226 | 264 | 0 |
| core（後） | 216 | 273 | 0 |

core は 490 件から 489 件になった（p11-schema-contract-tests.R2 を full に移した）。

## 1. 作成者の判断による後回し（2026-12-19）

理由はどれも「動かす環境が要る（#21 で需要が出たら着手）」（https://github.com/Takenori-Kusaka/jwt-claims-guide/issues/21 ）。

対応表の規則（README の「状態」）に合わせて、次のように直した。
- `owner_issue` を #21 にし、`status: 後回し`・`tier: full` にした
- 担当の issue が計画の項目のどれかの issue と一致するように、#21 の新しい項目 `deferred:live-environments`（`origin: proposed`）を足し、各要件の先頭に置いた。もとの項目（試験・台帳の列など）は、着手するときの行き先として残した
- 理由・#21 へのリンク・要るものを、要件の `note` に書いた

| ID | 要件（短く） | もとの担当・tier | 要るもの |
| --- | --- | --- | --- |
| p07-connection-pool.R2 | 接続プールが前の文脈を残さない（PgBouncer を含む） | #8・full | PgBouncer の transaction pooling の環境で `pool-context-leak` を回す |
| p08-logout.R1 | Logout Token の検証 | #8・full | Logout Token を受ける RP の参照実装 |
| p06-flow-partner-events.R5 | push 配送のトークンの aud と送信元 | #8・full | push 配送の受け手の参照実装と記入例 |
| p08-async-processing.R5 | push 配送の aud・送信元のアカウント | #8・full | 同上 |
| p04-namespace.R2 | 受け手の全ツールで参照できるか確かめる | #8・full | 実物のゲートウェイ・メッシュ（CEL・JSONPath） |
| p11-schema-contract-tests.R2 | 発行前のフック・設定の変更を CI で Schema と照合 | #19・**core** | CI で Keycloak を起動し、PR の設定で発行し直して検証するジョブ。今の CI は保存した Keycloak のトークンを確かめるだけ |

p11-schema-contract-tests.R2 は core から full に移し、`tier_changes` に記録した（`changed_on: 2026-12-19`、理由に #21 と作成者の判断）。

あわせて、`templates/runtime/negative_tests.md`・`consumer_contract.md` の要件の担当の表記（#8 → #21）と、「未着手のまま」の注を直した。

## 2. #5 の未着手の要件

実装済みの検査（`trace_check.py`）は、計画の項目のすべてが実在の成果物に解決し、その中に `req:` があることを求める。観点書（`templates/review/`）の側の `req:` は 26 件ともすでにあった。妨げは、ほかの issue の成果物（lint・試験・台帳の列）だった。

`templates/review/` は直していない。問いを足していないので、区分（`triage.yaml`）・短い一覧（`short_list.md`）・レビューの記録のハッシュは変わらない。

### 実装済みにした 11 件

| ID | 判断 | 成果物とアンカー | 満たす理由 |
| --- | --- | --- | --- |
| p01-id-token-vs-access-token.R1 | 実装済み | `review:contrasts/id-vs-access-token#misuse`（m-1）、`test:negative_tests#typ-wrong` | 対比表の誤用 m-1 が「送らない」を、試験が「受け入れない」を確かめる。live で Keycloak の ID トークンを API に送ると typ-mismatch で拒否（`research/runtime/run-live-2026-11-23.md`）。両方の `req:` は #8 の試験を作ったときからあった |
| p06-flow-browser-to-db.R2 | 実装済み | 同上 | 同上 |
| p10-agent-checklist.R7 | 実装済み | `review:perspectives#q-approval-from-as`、`test:negative_tests#approval-mismatch` | 問いが「承認を AS が本人に確かめ、受け手が照合するか」を問う（区分 C）。試験が承認と食い違う金額・相手先・対象、取り消した承認を拒否する（オフラインで PASS） |
| p12-review-viewpoints.R13 | 実装済み | `review:perspectives#stage-authorization`（`q-object-level-authz`）、`test:negative_tests#bola-other-owner` | 試験が Postgres で持ち主（owner_sub＝sub）を照合し、他人のオブジェクトを拒否する（live・オフラインとも PASS） |
| p12-antipatterns-1.R1 | 実装済み | `review:perspectives#ap-1-1`、`registry:token_types#alg_allowlist`（`$comment` に `req:` を足した）、試験 alg-none・alg-confusion | 列が許可リストを持ち、L17 が none と HS*・jwks_uri の並びを error にする。「鍵ごとに 1 つ」はスキーマの description だけで、機械では見ない（独立点検の指摘。note に書いた）。すでに実装済みの p01-attack-patterns.R1 と同じ成果物 |
| p12-antipatterns-1.R3 | 実装済み | `registry:token_types#required_claims`（`req:` を足した）、試験 aud-wrong | required_claims に aud が無いと L27 が error。受け手が自分宛てかは試験が確かめる |
| p12-antipatterns-1.R4 | 実装済み | `lint:L9`（RULES.md の L9 の行の注に `req:` を足した）、試験 tenant-mismatch | L9 はマルチテナントの種別に tenant_binding、束縛のクレームと iss（か aud）の照合、全受け手の enforced_at、データ層の照合を求める。発行者の許可リストは `issuers` |
| p12-antipatterns-1.R5 | 実装済み | `registry:token_types#issuers`（`req:` を足した）、試験 untrusted-key | 列が iss と jwks_uri を対で持ち、鍵はそこからだけ取る。試験が別の発行者の鍵の署名を拒否する |
| p12-antipatterns-1.R8 | 実装済み | `lint:L27`（`req:` を足した）、試験 expired | L27 が exp の欠けと、max_clock_skew が無いか 300 秒を超えることを error にする |
| p12-antipatterns-2.R5 | 実装済み | `lint:L8`（`req:` を足した）、試験 spoofed-identity-header | L8 が strip_inbound と同名のヘッダーを捨てる宣言を求める。試験が変種・重複のヘッダーを入口で除去・拒否する |
| p10-agent-checklist.R3 | 実装済み | `review:perspectives#q-single-aud-resource`、`lint:L56`（`req:` を足した） | L56 が AT・内部トークンのホップの aud が 2 つ以上なら warn にする。`resource` で要求するかは台帳に列が無く L56 は見ない（案 N29）が、その部分は提出前の自己点検（`.github/PULL_REQUEST_TEMPLATE/design_doc.md` の q-single-aud-resource の行）に置いてある。限界は note に書いた |

`registry`・`lint` の成果物は #3・#6 の担当だが、`req:` を足しただけで中身は変えていない（前回の L14・L11 と同じ扱い）。`docs/claims/` は、スキーマと RULES.md を取り込むので作り直した（`build_claims_viewer.py`。build id だけが変わる）。

### 未着手のままの 15 件

どれも、ほかの issue の lint か試験が無い。小さく安全に足せるもの（問いの行、手順の文、試験 1 件）で満たせるものは無かった。問いはすでにある。足りないのは機械の検出で、新しい lint の規則（#6・#18）は誤検出の確かめが要るので、この PR では作らない。

| ID | 要件（短く） | 足りないもの |
| --- | --- | --- |
| p09-checklist.R1 | 認証の秘密・平文の個人情報を載せない | `lint:L51`（#6）。台帳の `data_category` で秘密・平文の個人情報を検出する規則 |
| p09-checklist.R5 | ネストの両方の層を検証する | `test:negative_tests#nested-inner-unsigned`（#8）。ネストした JWT（JWE の中の JWS）を受ける受け手が記入例に無い |
| p09-checklist.R6 | URL・クエリにトークンを載せない | `lint:L54`（#6）。transport の URL のクエリ・フラグメントの検出 |
| p09-checklist.R7 | ログ・トレースにトークン全文を出さない | `lint:L45`（#6）。log_policy の列と、ログの許可リストの検査 |
| p10-agent-checklist.R2 | sub＝利用者、act・client_id＝エージェント | `lint:L55`（#18）。ホップの呼び出し元がエージェントかを台帳で表す欄 |
| p10-agent-checklist.R4 | 受け取ったトークンを渡さない、交換の宛先・範囲 | `lint:L41`（#6）と、`lint:L16` の `req:`（L16 は交換の縮小を見るが、パススルーそのものは見ないので足していない） |
| p10-agent-checklist.R5 | ツールごとの最小スコープ、昇格の記録 | `lint:L57`（#6）。ワイルドカード・包括的なスコープの検出 |
| p10-agent-checklist.R6 | タスク単位の短命トークン、RT を出さない | `lint:L58`（#6） |
| p10-agent-checklist.R8 | 委任の深さの上限と根元からの一括失効 | `lint:L59`（#6）。`max_delegation_depth` の列 |
| p12-antipatterns-2.R6 | 受け取ったトークンを上流へそのまま渡さない | `lint:L41`（#6）。`calib:errors#external-at-inside` の索引の `req:` もまだ無い（L41 と一緒に足す） |
| p12-antipatterns-2.R7 | エージェントは act で委任を表す | `lint:L55`（#18） |
| p12-antipatterns-2.R8 | トークン全文をログに出さない | `lint:L45`（#6） |
| p12-review-viewpoints.R3 | 台帳に登録したか | `lint:L61`（#6）。発行の設定（マッパー・フック）に台帳に無いクレーム名があるかの検出。`lint:R1` は必須列を見るだけで、登録の漏れは見ない |
| p12-review-viewpoints.R8 | 受け取ったトークンを渡さない | `lint:L41`（#6） |
| p12-review-viewpoints.R17 | トークン全文をログに残さない | `lint:L45`（#6） |

L41・L45・L55 の 3 つで 8 件が片づく。優先するならこの 3 つ。

## 確かめたこと

- `python tools/trace_check.py`・`--tier core`：OK
- `python tools/template_check.py`・`review_check.py`・`review_triage.py --check`・`calibration_check.py check`・`build_claims_viewer.py --check`・`check_slide_refs.py templates`：OK
- `pytest`（trace・review・template・viewer の build・registry・claim_lint・runtime・calibration の関係するテスト）
