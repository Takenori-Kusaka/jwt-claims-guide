# core の未着手の締めくくり（#18・#5・#4・#8・#13）

2026-12-19。対応表（`templates/trace/requirements.yaml`）で、#18（7 件）・#5（6 件）・#4（9 件）・#8（3 件）・#13（2 件）が担当する tier core の未着手 27 件を、実装済みにできるかを 1 件ずつ決めました。

**これは LLM（Claude Opus 5.5）による判断と測定で、人の点検ではありません（#20）。** 「実装済み」は、成果物があり、その中から要件を `req:` で逆に指していることを `trace_check.py` で確かめた、という意味です。要件の文が言うことを、成果物が完全に保証するという意味ではありません。各要件の note に限界を書きました。

作成者の決定（2026-12-19）に従いました。

- core に要るものは作る。
- 新しい lint の規則の採否は、作成者に尋ねず、誤検知を測って決める。
- 新しい規則は warn で入れる（#73 の先例）。
- 既存の規則は抑えない・下げない。

## 1. 結果

| 担当 | 件数 | 実装済みにした | 未着手に残した |
| --- | --- | --- | --- |
| #18 | 7 | 6 | 1（p10-guidance-standards.R2） |
| #5 | 6 | 5 | 1（p12-antipatterns-2.R7） |
| #4 | 9 | 4 | 5（p03-custom-claim-injection.R2、p04-case-and-characters.R4、p05-three-principals.R1、p07-trust-boundary.R3、p12-review-viewpoints.R19） |
| #8 | 3 | 3 | 0 |
| #13 | 2 | 2 | 0 |
| 計 | 27 | 20 | 7 |

core の件数は、未着手 117・実装済み 372 から、未着手 97・実装済み 392 になりました。

## 2. 要件ごとの判断

### #18

| 要件 | 判断 | 何をしたか・限界 |
| --- | --- | --- |
| p02-delegation-client.R1、p05-confused-deputy.R2、p06-audit-trail.R2、p10-four-questions.R6、p10-delegation-chain-depth.R4（入れ子の act） | 実装済み | **L12 に文の部分を足しました**（triage の案 N24、warn）。照合の文（`enforced_at[].check`・`validates.checks`）に入れ子の act（act.act・内側の act・入れ子の act・その内側が／の）があり、同じ文に拒否や「記録だけ」などの語が無ければ出します。PR #101 の点検で、未着手に戻した理由は 2 つでした。1 つ目の「L12 が文を読まない」はこれで埋めました。2 つ目の「記入例 B の H15」は、checks を「内側の act（agent:expense）は監査の記録だけで、認可に使わない」に直しました。**限界**：文を読むので、言い換えはすり抜けます。拒否の語が同じ文にあれば、入れ子の act を判断に使っていても黙ります。受け手が実際に最も外側の act だけで認可するかは、`test:negative_tests#nested-act`（参照の受け手）で確かめます。レビューの記録（`examples/scenario-b/review.yaml`）の H15 の印は「前回の確認から変更あり」になりました。承認のハッシュは書き換えず、報告だけを作り直しました。見直しが要ります |
| p05-one-request-carries.R4（呼び出し元と利用者の両方の ID） | 実装済み | **L13 に両方の ID の部分を足しました**（warn）。q-sub と q-agent の両方を要ると答えたのに、片方に答える採用のクレームのどれにも `enforced_at` が無ければ出します。`registry:claims#enforced_at` に `req:` を付けました。**限界**：呼び出し元を mTLS で確かめる設計（クレームでない仕組み）の `channel` の中身は読みません。`enforced_at` の check の中身も読みません |
| p10-guidance-standards.R2（草案の行に版と確認日） | 未着手 | 草案に依存する行に確認日（`verified_on`）を求める部分を測り、**捨てました**。正しい設計書で出たからです：記入例 B の C-txn・C-req-wl・C-tctx・TXN と、凍結の対照 B・D の多くの行。版と見直しの契機は L14 がすでに見ています。確認日を必須にするなら、台帳の様式の変更（#3）として決めることです |

### #5

| 要件 | 判断 | 何をしたか・限界 |
| --- | --- | --- |
| p12-antipatterns-2.R6、p12-review-viewpoints.R8（受け取ったトークンを渡さない） | 実装済み | **L41 を作りました**（warn）。`calib:errors#external-at-inside` に `req:` と説明を足しました。**限界**：ホップの `aud` を比べないので、同じ受け手の中の転送と、宛先の違う転送を区別しません |
| p12-antipatterns-2.R8、p12-review-viewpoints.R17（トークン全文のログ） | 実装済み | **L45 を作りました**（warn。`log_policy: 記録する`）。**限界**：宣言だけを見ます。ログの出力設定は読みません |
| p12-review-viewpoints.R3（定義：台帳に登録したか） | 実装済み | L61（発行の設定に台帳に無いクレーム名がある）は、`claim_lint drift` の D1 がすでに実装していました。RULES.md に L61 の行を置き、R1 の行に `req:` を付けました。テストは `test_claim_lint_drift.py` の `test_added_mapper_is_detected` です。**限界**：見るのは Keycloak だけです。読めないマッパーは D12 の warn になります |
| p12-antipatterns-2.R7（エージェントは act で委任を表す） | 未着手 | L55 は作りませんでした。台帳には、ホップの呼び出し元がエージェントかを表す列がありません。判定するには `from` の名前や文を読むしかありません。列を足しても、使う設計書が無いので機会は 0 です |

### #4

| 要件 | 判断 | 何をしたか・限界 |
| --- | --- | --- |
| p11-pre-add-questions-1.R4（問 4：予約名） | 実装済み | **L34 を作りました**（warn）。`idp_reserved.yaml` の一覧と比べます。Cognito は既存の `idps` を使います。Auth0 は新しく足した `l34_only` を使います（一次資料：Auth0 Docs「Create Custom Claims」、2026-12-19 に確認）。Auth0 を `idps` に入れなかったのは、L2 が `idps` を読むからです。入れると、較正の Auth0 の設計書で L2 の info が変わります。**限界**：見るのは、一次資料の一覧がある IdP だけです |
| p11-pre-add-questions-1.R8（問 8：ID・金額は文字列） | 実装済み | **L24 を作りました**（warn）。**限界**：オブジェクトの中の項目は見ません（較正の A07 は見逃します） |
| p11-pre-add-questions-2.R7（問 19：制限のクレーム） | 実装済み | 台帳に任意の列 `restrictive`（boolean）を足し、**L60 を作りました**（warn）。**限界**：まだどの設計書もこの列を使っていません。機会が 0 なので、誤検知は測れていません |
| p11-pre-add-questions-2.R13（問 25：発行前の確認と受け手のテスト） | 実装済み | アンカーの無い計画の項目 `test:consumer_contract` を、`#declared-reads` と `#issued-claims-present` に直しました。`M_idp_keycloak#token-preview` と、両方の節に `req:` を付けました |
| p03-custom-claim-injection.R2、p04-case-and-characters.R4 | 未着手 | Keycloak の SPI のマッパーの失敗、予約名、大小の扱いを、実物で確かめる環境が要ります |
| p07-trust-boundary.R3 | 未着手 | SQL Server の環境が要ります（CI では動かしません） |
| p05-three-principals.R1 | 未着手 | 計画の項目を `lint:R6` に替える案はあります。ただし、#2 の行列との分担の判断なので替えませんでした |
| p12-review-viewpoints.R19 | 未着手 | 観点書の検証・認可の段の表に pa-16・pa-11 を足すのは、観点書（#5）の変更です。較正の教材（`perspectives.md`）にも当たるので、この PR では変えませんでした |

### #8

| 要件 | 判断 | 何をしたか・限界 |
| --- | --- | --- |
| p04-reject-missing-required.R4（正規の形の受理と攻撃の拒否） | 実装済み | `test:negative_tests#legit-idp-variants-accepted` を作りました。参照の受け手は `scenario_b.Edge` で、15 の確認をオフラインで動かします。**限界**：トークンは各社の文書の形を写した模擬で、実物の IdP の発行は確かめていません |
| p06-validation-split.R3（各サービスが mTLS の相手と req_wl を照合） | 実装済み | 記入例 B で Txn-Token を受けるのは、orders（H9）と ledger（H10）の 2 つだけです。両方で確かめるようにしました：H9 の checks に照合を足し、`scenario_b.Orders` を作り、`req-wl-changed` を広げました。**限界**：参照の受け手での確認で、実際のメッシュの設定ではありません |
| p08-rotation.R3（RT の再提示で系列も失効） | 実装済み | 実測（Keycloak 26.8.0、2026-11-23）を根拠に、シナリオ A の `reuse_detection` を unverified から yes に直しました。独立点検で、同じ台帳の `rt_strategy` の rationale と `design.md` の 9.・12. に「再利用の検知は確かめていない」が残っていたので直しました。PR #48 の点検は、この値を直すまで未着手としていました。**限界**：試験は live だけです。消えるのはクライアントのセッションで、SSO のセッションは残ります |

### #13

| 要件 | 判断 | 何をしたか・限界 |
| --- | --- | --- |
| p08-choosing-lifetime.R5 | 実装済み | `CONTRIBUTING.md` の 1. に「根拠の無い目安を規範の根拠にしない」を足しました。**限界**：機械では見ません |
| p08-downstream-after-expiry.R4 | 実装済み | `CONTRIBUTING.md` の 1. に、「いくつかの仕様を組み合わせた手順は `author-proposal` として表示する」をこの組み立てを例に足しました。P5 の「下流の呼び出し」の行にも、筆者の提案と書きました。**限界**：機械では見ません。P5 の行には追跡 issue の番号を書いていません（根拠の列ではなく、答えの例の列に書いた注記です） |

## 3. 新しい規則の誤検知の測定

対象は 12 件の設計書です：記入例 A・B、パイロット B・C（凍結の記録。`frozen_designs.yaml`）、較正の seeded A〜D と対照 A〜D。

- 「機会」は、規則が調べた行やホップの数です。
- 正しい設計（記入例・パイロット・対照）で出たものを誤検知と数えます。
- seeded で出たものは、種にした誤り（`seeded_errors.yaml`）に当たるかどうかで見ました。

| 規則 | 機会 | 指摘（どこで） | 誤検知 | 採否 |
| --- | --- | --- | --- | --- |
| L12（文の部分） | 1085 | 3：記入例 B の H15（正しい指摘。直した）、seeded-a の C-act・H11（A01） | 0 | 採用（warn） |
| L13（両方の ID） | 12 | 0 | 0 | 採用（warn） |
| L24 | 48 | 0 | 0 | 採用（warn） |
| L34 | 4（control-b・seeded-b の Auth0 の行） | 0 | 0 | 採用（warn） |
| L41 | 21 | 4：seeded-a の H12・H13（A09）、seeded-b の H5・H21（B02） | 0（最初の版は 3） | 直して採用（warn） |
| L45 | 144 | 0 | 0 | 採用（warn） |
| L60 | 0 | 0 | —（測れない） | 採用（warn。落ちる例・通る例のテストだけ） |
| （捨てた）草案の行の確認日 | — | 記入例 B の 4 行と、対照 B・D の多くの行 | 正しい設計で出た | 捨てた |

- **L41 の最初の版**：対照 B の H4・H5 と seeded-b の H4 で出ました。どれも、入口が受けたトークンを STS に subject_token として渡すホップです。そこで、受け手が交換・作り直しの担い手（`exchanger`）なら黙るように直しました。
- **L34**：既定どおり（`decision: 既定どおり`）の行は IdP 自身のクレームなので見ないことにしました。テストで、Keycloak の `typ` の行が仮に Auth0 の設計に入った場合に出ることが分かったためです。測った値は変わりませんでした。
- **パイロット B・C**：新しい指摘は無く、`frozen_designs.yaml` は変えていません。
- **較正の記録**：seeded の 6 件の指摘を `tools/calibration_check.py` の `LINT_LATER` に足しました。`design.md` の sha256 が変わったので `RENDER_DRIFT` も更新しました（PR #96・#115 の書き方に従った）。対照には何も足していません。

## 4. 確かめたこと

- `python tools/claim_lint` を、記入例 A（warn 3）と記入例 B（warn 7。H15 を直した後）に流しました。
- `python tools/calibration_check.py check`：OK
- `python tools/trace_check.py`・`--tier core`：OK
- `python tools/runtime_tests/run.py --env offline`：35 件すべて通過（独立点検で 36 から直した）
- `template_check`・`review_check`・`review_triage --check`・`check_slide_refs`・`build_claims_viewer --check`、記入例 A・B とパイロット B・C の `render --check`、`variant_compare --check`、記入例 B の `review_record check`・`report --check`：OK
- pytest はファイルごとに、時間の上限つきで流しました。ブラウザの試験（`test_claims_*_ui`・`test_viewer` など）は、メモリが足りないので流していません。CI で確かめます。
- 既存の試験を 2 か所直しました。どちらも、記入例を直したことに合わせたものです。
  - `test_claim_lint_semantic.py` の L15 の落ちる例：記入例 A の RT が yes になったので、反例として unverified を明示しました。
  - `test_review_record.py` の `CHANGED_AFTER_REVIEW`：H15 を足しました（#64 の先例と同じ）。
- 規則と列が増えたことに合わせて、件数を直した試験：
  - `test_review_triage.py`：A の内訳、書き手の点検の問いの数・行の数、監査の問いの数（39→42）。T3 の反例は、まだ無い L55 に替えました。
  - `test_review_check.py`：V6 の反例は、まだ無い L36 に替えました。
  - `test_build_claims_viewer.py`：台帳の列の数（74→75）。
- `tools/review_triage_audit.py`：ap-2-8（L45）と ap-2-3（L24）について、答えを No にする変え方を足しました。2 問とも規則が指摘を出しました（`triage-audit.md`）。cf-10 は独立点検で外しました（上の 5.）。
- `tools/tests/test_claim_lint_closeout.py`（新規）は、規則ごとに落ちる例（反例）と通る例（正しい設計）を持ちます。

## 5. 残したこと（後の作業）

- **`templates/review/triage.yaml` で変えたこと**：作った規則を `proposed` から `lint` に移しました（`review_check.py` の V14・T3 が求める）。
  - 規則が問いを全部決める ap-2-8（L45）と ap-2-3（L1a・L24）は、書き手の自己点検（`interim: B`）から外れました。cf-10 は、独立点検（`research/reviews/core-misc-2026-12-19.md`）で、前半の「sub・act・txn・承認 ID を分けて記録する」を L45 が見ないと分かったので、案 N32 にして書き手の自己点検に残しました。
  - 規則が一部だけを見る問いには、残りを新しい案にして `interim: B` に残しました：dc-03・pa-04（L34。一覧の無い IdP は案 N30）、cf-03・cf-04・ap-2-6（L41。aud の比較は案 N31）、pa-08（L24。オブジェクトの内側は N5）。
  - q-agent-delegation-claims は、N24 を L12 の文の部分として入れました。ただし言い換えを見ないので、`proposed: [N24]` と `interim: B` を残しました。
  - 規則が warn のまま書き手の点検から外れるのは ap-2-8・ap-2-3 の 2 問です。ap-2-3 の見出しにある「配列を区切り文字列にする」は、dc-06・pa-07（案 L36、書き手の点検）が見ます。
- **人の一覧から外すか**：残した `interim: B` の問いを lint に任せるかは、#56・#68 の測定で決めます。
- **規則を error に上げるか**：次のメジャー版で、機会が増えたら測り直して決めます。
- **記入例 B のレビューの記録**：H15 の行の見直し（人の点検、#20）が残っています。H9 の行には確認の印がありません。
