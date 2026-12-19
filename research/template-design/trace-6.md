# #6（claim_lint の意味の規則）の未着手の要件の点検（対応表 #22）

作成方法：生成AI（Claude）を使って作成。LLM による判断で、人による検証ではありません（#20）

## 目的

#6 の完了基準は「対応表（#22）でこの issue に割り当てられた要件が、すべて実装済みになっている」です。この記録は、#6 の未着手の要件 122 件を 1 件ずつ見た結果です。

- 要件の文（`templates/trace/requirements.yaml`）と、元のスライド（`docs/slides.json`）を読んだ
- `tools/claim_lint`（`RULES.md`・`semantic.py`・`purpose.py`・テスト）に、要件が求めることを本当に見つける規則があるかを確かめた
- **この点検では lint の規則を新しく作っていない。** 規則の案は #68 で扱い、実装は別の作業にする

実装済みにしたのは、規則が要件の中心を読むものだけです。前の 2 回の独立点検（`research/reviews/trace-18-19-8-2026-12-16.md`・`trace-5-2026-12-19.md`）で、(1) 実際の失敗の形が、規則が読まない自由記述にある、(2) 記録がスキーマの列の強制を言い過ぎる、の 2 つが差し戻されました。そこで今回は、#12 の較正の誤り（`research/template-design/calibration/seeded_errors.yaml` と `set2/seeded_errors.yaml`。lint が何も出さなかったもの）を、要件ごとの反例として当てました。**反例が規則の読まない文に書かれていれば、宣言の規則があっても実装済みにしていません。**

## 件数

| | 未着手 | 実装済み |
| --- | --- | --- |
| 全体（前） | 339 | 362 |
| 全体（後） | 321 | 380 |
| core（前） | 216 | 273 |
| core（後） | 198 | 291 |
| #6（前） | 122 | 26 |
| #6（後） | 104 | 44 |

実装済みにした 18 件はすべて core です。#6 の core の未着手は 52 件から 34 件、full の未着手は 70 件のままです。

## 1. 実装済みにした 18 件

`req:` の印は、計画の項目のそれぞれに足した（RULES.md の規則の行、スキーマのプロパティの `$comment`、`templates/00_core.md` の節、`RENDER.md` の目録の行、`templates/catalog/token_kinds.yaml` の頭の注）。試験（`templates/runtime/negative_tests.md`）と観点書の印は、#8・#5 の作業のときからあった。規則の中身は変えていない。限界は、要件の `note` にも書いた。

| ID | 要件（短く） | 判断 | 成果物とアンカー | 満たす理由／限界 |
| --- | --- | --- | --- | --- |
| p01-dangerous-header-params.R4 | jku・x5u をたどらない | 実装済み | `lint:L25`、`registry:token_types#key_source`、`test:negative_tests#jku-x5u` | L25 が採用の JWT の種別に `key_source` を求め、スキーマが `header_key_params` を `reject` に固定する（たどる選択肢が無いので、要件の「たどるなら許可リスト」より厳しい）。試験が、URL を 1 回も取得せずに拒否することを確かめる |
| p01-dangerous-header-params.R5 | ヘッダーの jwk・x5c を信頼しない | 実装済み | `lint:L25`、`registry:token_types#key_source`、`test:negative_tests#embedded-jwk` | 同上。試験が jwk・x5c の鍵の署名を拒否する |
| p01-self-contained-vs-reference.R2 | 自己完結型には短い寿命で安定した属性だけ | 実装済み | `lint:L5`、`registry:claims#volatility` | L5 が、`volatility` が受け入れの上限（`max_lifetime`＋`max_clock_skew`）より短いクレームに、その秒数以内の失効の手段を求める。寿命の上限は L23。**限界**：宣言した `volatility` を信じる。#12 の A04 は、要求が即時なのに `volatility` を寿命と同じ値に書いて L5 を通った（`lint_note`） |
| p04-carry-or-query.R2 | 寿命の間に変わる値は載せず都度判定 | 実装済み | `lint:L5`、`registry:claims#volatility` | 同上。都度判定は、`note` にクレームの ID を書いた `db_lookup` かトークン全体の失効の手段として数える |
| p05-authz-models.R3 | ABAC では安定した属性だけ | 実装済み | `registry:claims#volatility`、`lint:L5` | 同上 |
| p08-stale-claims.R2 | 許容時間を超えるクレームに対策を書く | 実装済み | `lint:L5`、`registry:claims#on_revoke`、`review:perspectives#q-freshness-mitigation` | 短命化・都度判定・イベント（`ssf_caep` など）のどれかが無ければ L5 が error。`on_revoke` の文そのものは L5 は読まない（印は書く場所としての列に置いた）。限界は A04 と同じ |
| p03-keycloak-aud-lightweight.R4 | 交換で元に無いスコープ・宛先を出さない | 実装済み | `lint:L16`、`test:negative_tests#exchange-narrowing` | L16 が交換・作り直しのホップの aud・scope・authorization_details を上流と比べる（warn）。試験が Keycloak 26.8.0 の実物で、元に無い orders 宛てが出る交換を再現して指摘する。**限界**：`upstream` を書かないホップは比べない（下の T6-G） |
| p10-token-exchange-not-narrowing.R4 | 交換のサービスか受け手で、下流が上流を超えないか確かめる | 実装済み | `lint:L16`、`test:negative_tests#exchange-narrowing` | 同上。#12 の C16（上流に無い scope を足す）は L16 の warn の行に当たる（`set2/expected_lint.yaml` の H8） |
| p03-absorb-idp-differences.R5 | 入口で必須のクレームが無ければ拒否 | 実装済み | `lint:L7`、`test:negative_tests#missing-required-claim` | L7 が `required_claims` と `on_missing: 拒否` を両向きに突き合わせ、試験が欠落を拒否する（実物は軽量アクセストークン）。必須にしていない認可のクレームの欠落は見ない（L37） |
| p05-multitenancy.R3 | tid が iss のテナントと一致するか確かめる | 実装済み | `lint:L9`、`test:negative_tests#tenant-mismatch` | L9 が束縛のクレームを iss（か aud）と照合する宣言（`against`）を求め、試験が `tenant-iss-mismatch` で拒否する（実物でも）。**限界**：テナントをメールのドメインで決める書き方（#12 の B08）は文にだけあり、L9 は見ない。B08 は下の p06-flow-multitenant-saas.R1 の反例として扱った |
| p06-transaction-tokens.R3 | Txn-Token の寿命を分以下に宣言 | 実装済み | `registry:token_types#max_lifetime`、`lint:L23`、`template:00_core#token-inventory` | R1 が `max_lifetime` を必須にし、L23 が txn_token の上限 600 秒（`lifetime_caps.yaml`。筆者の提案）を超える宣言を、`lifetime_exception` が無ければ error にする |
| p06-flow-checklist.R1 | 段階ごとに書き手、フックには安定した属性だけ（項目 1） | 実装済み | `lint:L4`、`lint:L5`（足した）、`review:perspectives#checklist-p06-flow` | 前半は L4、後半は L5。観点書の cf-01 も「L4・L5 が確かめる」と書いている。**計画の項目に `lint:L5` を足した**（L4 だけでは後半を見ない） |
| p07-row-level-security.R1 | 製品が DB ロールとして読む名前と組織の汎用名を衝突させない | 実装済み | `lint:L1b`、`registry:claims#namespace` | L1b が名前空間なしの未登録名を error にする（`role` は IANA の登録名に無い）。組織の名前は名前空間の下に置かれ、PostgREST が読む最上位の `role` と衝突しない |
| p08-token-types-lifetimes.R1 | 寿命を種類ごとに別々に宣言 | 実装済み | `registry:token_types#max_lifetime`・`#kind`、`lint:R1`（L17 から替えた）、`lint:L23`、`template:00_core#lifecycle`・`#token-inventory`、`render:token-inventory` | R1 が採用の種別ごとに `max_lifetime`（RT・セッションは `idle_timeout` も）を必須にし、L22 が全種類に行を求め、L23 が 3 種類以上の同じ寿命を warn にする。**計画の `lint:L17` は kid・alg・typ の規則で寿命を見ないので、`lint:R1` に替えた**（L17 に印を書くと言い過ぎになる） |
| p08-token-types-lifetimes.R3 | 対話用の RT を AAL2 の 24 時間より長くしない | 実装済み | `lint:L23`、`template:00_core#lifecycle`・`#token-inventory` | L23 が refresh_token の上限 86400 秒を超える RT を、`lifetime_exception` が無ければ error にする。`idle_timeout` も求める |
| p08-token-types-lifetimes.R5 | 目録に種類を挙げ、カタログの各種類に採否 | 実装済み | `template:00_core#token-inventory`、`catalog:token_kinds`、`registry:token_types#decision`、`lint:L21`、`lint:L22` | L22 が 17 種類すべてに目録の行（採用か、却下＋理由）を求め、L21 が却下した種別の参照を error にする |
| p08-choosing-lifetime.R1 | 種類ごとの上限を決め、超えたら検出 | 実装済み | `lint:L23`、`template:00_core#lifetime-policy`・`#token-inventory`、`registry:token_types#max_lifetime` | L23 と `lifetime_caps.yaml`（AT・ID 3600 秒など）。`--lifetime-caps` で組織の上限に替えられる |
| p08-rotation.R1 | 公開クライアントの RT はローテーション＋再利用検知か送信者制約 | 実装済み | `lint:L15`、`registry:token_types#rt_rotation`、`template:modules/M_sender_constraint#rt-rotation` | L15 が公開クライアント（IdP ごとの例外の値も）の RT に、ローテーション＋`reuse_detection: yes` か送信者制約を求める。**計画の `calib:errors#rt-unprotected`（A05）は外した**：A05 は機密クライアント（seeded-a の `client_type: confidential`）のエージェントの RT で、この要件の例ではない。A05 が背くのは「エージェントに RT を出さない」なので、p10-per-tool-scopes.R5（未着手、L58）に移した |

## 2. 未着手のままの 104 件

「規則」の列は、その要件を片づける規則です。`L<番号>` は `templates/trace/planned_items.yaml` の未実装の規則、`N<番号>` は `templates/review/triage.yaml` の `proposed_rules`（#68）、`T6-<記号>` はこの点検で足す案（下の 3.）です。計画の項目が解決しない 67 件（`lint:L<番号>` が未実装の 65 件と、`registry:claims#effect` の列が無い 2 件）は、計画の項目がそもそも解決しないので、中身の判断の前に未着手と決まります。残りの 37 件は、計画の項目がすべて実在し、規則が要件の一部を見るのに、要件の中心を見ないものです。

| ID | tier | 要件 | 判断 | 規則 | 理由 |
| --- | --- | --- | --- | --- | --- |
| p00-why-hard.R4 | full | 言語によって丸められる数値を ID に使わない（ID は文字列で運ぶ） | 未着手 | L24 | `lint:L24` が無い（未実装） |
| p00-incident-signature-valid.R2 | core | テナントのクレームを必ず照合し、内部の代理トークンにも署名と期限を求める | 未着手 | T6-L | テナントは L9、署名は R1（alg_allowlist）と L17（none）。期限は、required_claims を書かない JWT の種別では L27 が何も見ず、internal_token に exp を求める規則が無い |
| p00-incident-signature-valid.R3 | full | 変更できる属性（email など）を利用者のキーにせず、iss と sub の組をキーにする | 未着手 | L28 | `lint:L28` が無い（未実装）。L3 は変わりうる名前を見るが、sub を iss と組にしているかは見ない |
| p02-registered-claims.R2 | full | sub は発行者をまたいで一意ではないので、iss と組で使う | 未着手 | L28 | `lint:L28` が無い（未実装） |
| p02-user-identifier.R1 | full | 利用者の安定したキーは iss と sub の組か、組織が決めた変わらない ID だけにする | 未着手 | L28 | `lint:L28` が無い（未実装） |
| p02-tenant-org.R2 | full | テナントをクレームだけで分離せず、aud・iss・鍵の分離と重ねる | 未着手 | L29 | `lint:L29` が無い（未実装） |
| p02-scope.R5 | core | authorization_details は受け手向けに絞って入れる | 未着手 | T6-A | L16 は上流との比較だけで、最初の発行で受け手ごとに絞ったかは見ない（RULES.md の「一部だけ実装」） |
| p02-delegation-client.R2 | full | act の中には識別のクレームだけを入れ、権限・exp・aud を入れない | 未着手 | L30 | `lint:L30` が無い（未実装） |
| p02-check-before-creating.R6 | core | IdP の予約名と、衝突したときの挙動を確かめる | 未着手 | L34 | `lint:L34` が無い（未実装）。L2 は Cognito の一覧だけで、Keycloak は info。衝突したときの挙動（黙って外れる）は一覧に無い |
| p03-entra-oid-tid.R4 | core | トークンのテナントが保存データのテナントと一致するかを確かめる | 未着手 | T6-B | L9 はデータ層の照合の宣言があるかを見る。#12 の B06（BYPASSRLS の役割で繋ぎ、要求の引数の tenant_id で絞る）は validates の文にあり、L9 を通った |
| p03-custom-claim-injection.R1 | core | 受け手は、必要な独自クレームが無いトークンを拒否し、「無い」を既定の権限ありと読まない（fail-closed） | 未着手 | L37 | `lint:L37` は一部だけの実装（`absent_semantics.absent` の有無だけを見る。`effect` の列が無く、無いときに許すかは見ない）。L7 は required_claims と on_missing: 拒否 の行だけを見る。on_missing: 既定値 の認可のクレームは、absent_semantics に何を書いても L37 を通る（「無い＝権限あり」を見ない） |
| p03-confusing-differences.R3 | full | groups の超過（超過の印・欠落）を「所属なし」と読まない | 未着手 | L33 | `lint:L33` が無い（未実装） |
| p03-absorb-idp-differences.R4 | full | 内側のサービスが読むのは、組織の発行者が出した組織の名前空間のクレームだけにする | 未着手 | L32 | `lint:L32` が無い（未実装） |
| p04-carry-or-query.R4 | core | 受け手の一部しか要らないクレームは、宛先ごとに絞るか交換のときに付ける | 未着手 | T6-A | L16 は下流で足さないことを見る。受け手の一部しか読まないクレームが、読まない宛先のトークンに載ることは見ない |
| p04-claim-names.R1 | core | 意味が足りる登録名（roles・groups・act・authorization_details など）があればその名前を使う | 未着手 | N1 | L1a の名前の検査は roles・groups・entitlements の別名だけで、act・authorization_details の別名は見ない。prior_art_search は必須でない（案 N1） |
| p04-claim-names.R3 | full | 名前を、IdP と受け手の基盤（Kubernetes など）の予約名の一覧と、発行の前に機械的に照合する（衝突しても黙って外れる IdP がある） | 未着手 | L34 | `lint:L34` が無い（未実装） |
| p04-namespace.R3 | full | 「.」を含む名前をドット区切りで解釈するツールでは、キーの完全一致の参照（claim_path など）を使う | 未着手 | L35 | `lint:L35` が無い（未実装） |
| p04-type.R2 | full | ID は文字列で運ぶ（大きな数値はパーサによって化ける） | 未着手 | L24 | `lint:L24` が無い（未実装） |
| p04-type.R3 | full | 金額・数量は文字列で運ぶ | 未着手 | L24 | `lint:L24` が無い（未実装） |
| p04-type.R4 | full | 時刻は NumericDate（数値）で運ぶ | 未着手 | L24 | `lint:L24` が無い（未実装） |
| p04-type.R5 | full | 真偽は JSON の true / false で運び、文字列の "false" と混ぜない | 未着手 | L24 | `lint:L24` が無い（未実装） |
| p04-type.R6 | full | 複数の値を取りうるクレームは、1 件でも常に配列にする | 未着手 | L24 | `lint:L24` が無い（未実装） |
| p04-shape.R1 | full | 複数値を区切り文字で連結せず、文字列の配列にする | 未着手 | L36 | `lint:L36` が無い（未実装） |
| p04-shape.R2 | full | 空白区切りは scope だけに使い、それ以外の複数値は配列にする | 未着手 | L36 | `lint:L36` が無い（未実装） |
| p04-shape.R3 | full | 構造は JSON の文字列にせずオブジェクトのまま載せる（IdP の制約で文字列化するなら台帳に理由と解析の規則を書く） | 未着手 | L36 | `lint:L36` が無い（未実装） |
| p04-absent-null-false-empty.R2 | core | 許可を与えるクレーム（roles など）は、無いときに何も許さない | 未着手 | L37 | `lint:L37` は一部だけの実装（`absent_semantics.absent` の有無だけを見る）。計画の項目 `registry:claims#effect` の列が無い |
| p04-absent-null-false-empty.R3 | full | 制限をかけるクレーム（区分・地域など）は、無いときに拒否する | 未着手 | L37 | `lint:L37` は一部だけの実装。計画の項目 `registry:claims#effect` の列が無い |
| p04-absent-null-false-empty.R4 | full | 上限で欠落しうるクレームは、無いことを 0 件とみなさず、認可に使わない | 未着手 | L33 | `lint:L33` が無い（未実装） |
| p04-absent-null-false-empty.R5 | full | false は真偽値のクレームだけ、空配列は複数値のクレームだけで使い、「無い」と区別する | 未着手 | L24 | `lint:L24` が無い（未実装） |
| p04-case-and-characters.R1 | full | 識別子の値は小文字の ASCII に限る | 未着手 | L38 | `lint:L38` が無い（未実装）。N1（value_normalization を必須に）も同じ |
| p04-immutable-identifiers.R1 | core | 認可の条件は、改名や再利用で別の主体を指しうる名前ではなく、変わらない ID で書く | 未着手 | T6-C | L3 は台帳の行の名前と identifier_properties を見る。照合の文で変わりうる名前を使う書き方（#12 の C08：preferred_username で引く、D11：台帳に行の無い emp_no で引く、B08：メールで引く）は見ない |
| p04-split-by-writer.R3 | core | 本人が編集できる値（user_metadata など）に依存した行単位の制御をしない | 未着手 | T6-D | L31 は台帳の provenance・configurable_by を見る。#12 の A13 は台帳が書き手を hr-sync とし、本人が編集できることは本文と IdP の設定にだけあった |
| p04-size-budget.R3 | full | 上限で欠落・切り捨てが起きうる値で認可しない | 未着手 | L33 | `lint:L33` が無い（未実装） |
| p04-forward-compatibility.R2 | core | 受け手が判断に使うクレームは、受け手の側で必須と宣言し、無ければ拒否する | 未着手 | L37 | `lint:L37` は一部だけの実装（`absent_semantics.absent` の有無だけを見る。`effect` の列が無く、無いときに許すかは見ない）。判断に使うクレームを必須にしたかは見ない。on_missing: 既定値 なら L7 は当たらず、L37 は absent_semantics の有無だけ |
| p04-reject-missing-required.R1 | core | 誤拒否を避けるために必須の確認や宛先の確認を外さない | 未着手 | T6-E | L7 は 1 つの版の中の整合を見る。L10 は必須化（足す）を error にするが、必須を外す・on_missing を拒否から変える弱めは出さない |
| p04-single-issuer.R1 | core | クレームを書くのは組織の発行者 1 か所（IdP か入口のトークン交換）に限る | 未着手 | T6-F | L4 は段階ごとに書き手が 1 つかを見る。書き手が組織の発行者かは見ない（RULES.md の「要件の文が規則より広い」の例） |
| p04-single-issuer.R2 | core | 各サービスは、クレームを独自に追記したりトークンを再発行したりしない | 未着手 | T6-F | サービスが書き手・作り直しの exchanger になることを止める規則が無い |
| p04-namespace-object-example.R3 | core | 名前空間のオブジェクトには発行者が確かめた値だけを入れ、文書ごとの権限や氏名・メールは載せない | 未着手 | L51 | `lint:L51` が無い（未実装）。発行者が確かめた値は L31 が見る。氏名・メールを名前空間に載せることは L6 がブラウザ・ログのときだけ見る。文書ごとの権限は L69 の warn だけ |
| p05-three-principals.R2 | full | sub が利用者にもクライアントにもなり、名前空間が重なりうるなら、受け手が区別できる手段を用意する（RFC 9700 §4.15.1） | 未着手 | L39 | `lint:L39` が無い（未実装）。registry:token_types#subject_kind の列も無い |
| p05-role-explosion.R1 | full | 役割 × テナント × 対象の組み合わせをロールの名前に焼き込まない | 未着手 | L40 | `lint:L40` が無い（未実装）。L69 はエンドポイントごとの許可を名前・max_items で見るだけ |
| p05-system-privileges.R2 | full | ワークロードのトークンを、受け手が利用者のトークンと区別できるようにする | 未着手 | L39 | `lint:L39` が無い（未実装）。同上 |
| p05-confused-deputy.R4 | full | 受け取ったトークンをそのまま次へ渡さず、自分宛てに発行されたトークン以外を受け入れない | 未着手 | L41 | `lint:L41` が無い（未実装） |
| p06-stage-map.R3 | full | 認証時の段階で書くのは認証の事実（方式・時刻・強さ）だけにし、業務の権限の詳細を入れない | 未着手 | L42 | `lint:L42` が無い（未実装） |
| p06-stage-map.R4 | full | 発行時フックでは比較的安定した属性だけを足し、秒単位で変わる状態や生の個人情報を足さない | 未着手 | L42 | `lint:L42` が無い（未実装）。安定は L5、ブラウザ・ログの個人情報は L6 が見るが、フックに生の個人情報を足すことは見ない（案 N14） |
| p06-stage-map.R6 | full | サービス間では呼び出し全体で不変の文脈と取引 ID を運び、外部のアクセストークンそのものを運ばない | 未着手 | L41 | `lint:L41` が無い（未実装） |
| p06-stage-map.R7 | full | 追加認証・承認の段階では、より新しい認証の事実と承認された取引の内容だけを足し、承認していない操作を足さない | 未着手 | L42 | `lint:L42` が無い（未実装） |
| p06-issuance-hook.R1 | core | フックで足すクレームが無いトークンは、受け手が「権限なし」として拒否する。既定の権限にしない | 未着手 | L37 | `lint:L37` は一部だけの実装（`absent_semantics.absent` の有無だけを見る。`effect` の列が無く、無いときに許すかは見ない）。フックが書く認可のクレームを fail closed にしたかは見ない（L7 は必須と宣言した行だけ） |
| p06-edge-exchange.R1 | full | 外部のトークンは入口で検証して終わらせ、内部専用のトークンに作り替える。内側のホップに外部のトークン種別を運ばない | 未着手 | L41 | `lint:L41` が無い（未実装）。#12 の B02 は lint に届かなかった |
| p06-transaction-tokens.R2 | core | Txn-Token を Authorization ヘッダーで送らず、アクセストークンとして受け入れない。外部の AT を中に含めない | 未着手 | N25 | L43 は目録の transport だけを見る。外部の AT を含める宣言と、ホップの文に書いた Authorization での送り方は見ない（#12 の B03） |
| p06-transaction-tokens.R5 | full | 作り直しでは権限の削減と値の追加だけを許し、scope の拡大と txn・sub・aud の変更を禁じる | 未着手 | L44 | `lint:L44` が無い（未実装） |
| p06-transaction-tokens.R7 | full | トークン全体をログに出さない | 未着手 | L45 | `lint:L45` が無い（未実装） |
| p06-narrow-downstream.R1 | core | 「下流は aud・scope・寿命・独自クレームのどれでも上流を超えない」を規則として書き、静的に検査する（根拠は author-proposal） | 未着手 | N27 | aud・scope・独自クレームは L16 が見る。寿命は、ホップの max_lifetime を運ぶ種別より短く書くと見えない（#12 の D15。control-d の warn が seeded-d で消えた）。upstream を書かないホップも比べない（案 T6-G） |
| p06-narrow-downstream.R5 | full | 受け取ったトークンを交換せずに別の宛先へそのまま渡さない | 未着手 | L41 | `lint:L41` が無い（未実装） |
| p06-validation-split.R1 | full | 入口で検証しても、各サービスが共通の検証部品で署名・iss・exp を再確認する | 未着手 | N28 | L46 は validates.mode: none だけを見る。共通の部品で署名・iss・exp を確かめるかは文（#12 の C19：approval-svc が枠組みの既定に任せる） |
| p06-header-forwarding.R1 | core | クレームをヘッダーに転記する入口は、同名ヘッダーを除去してから検証・書き込みをし、サービスは入口が書いたヘッダーだけを読む | 未着手 | T6-H | L8 は forwarded_headers に書いたヘッダーを見る。#12 の B16（縮退時に入口が X-Tenant-Id・X-User-Id を書く）はカタログの回答とホップの note にあり、L8 を通った |
| p06-audit-trail.R5 | core | ログでは sub をハッシュなどで隠し、tracestate に個人情報を入れない | 未着手 | L50 | `lint:L50` が無い（未実装）。sub の値のままの記録は L6 が見るが、tracestate は台帳に写し先が無く見ない（integrity_until の place に trace が無い） |
| p06-audit-trail.R6 | full | トークンそのものをログに残さない | 未着手 | L45 | `lint:L45` が無い（未実装） |
| p06-return-results.R2 | core | 結果の JWT は typ で種類を分け、種類ごとに検証規則を分ける。署名つきイントロスペクション応答などを AT として受けない | 未着手 | N25 | L17 は種類の違う種別が同じ typ かを見る。受け手の検証部品が 2 種類を受け入れる書き方（#12 の B03：AT と Txn-Token の両方を受ける）は validates の文にあり、見ない |
| p06-flow-browser-to-db.R5 | core | 行の絞り込みに Txn-Token の tctx のテナントを使う | 未着手 | T6-B | 絞り込みに使う値が tctx のテナントかは見ない（#12 の B06・B07） |
| p06-flow-multitenant-saas.R1 | core | 入口で iss とテナントの対応と aud を確かめる | 未着手 | T6-C | L9 は束縛のクレームと iss の照合の宣言を見る。#12 の B08（テナントをメールのドメインで決める）は enforced_at の文にあり、L9 を通った |
| p06-flow-multitenant-saas.R3 | full | テナントを入口で Txn-Token の tctx に固定し、以降のホップでは書き換えない | 未着手 | L44 | `lint:L44` が無い（未実装） |
| p06-flow-multitenant-saas.R4 | core | テナントを書ける者を発行時フックと TTS の 2 つに限る | 未着手 | T6-F | テナントの書き手を 2 つに限るかは見ない（L4 は段階ごとに 1 つ） |
| p06-flow-multitenant-saas.R6 | core | 社内の照合には不変の ID を、外部にはアプリごとの値を使う | 未着手 | L52 | `lint:L52` が無い（未実装）。社内の照合の不変の ID は L3。外部へのアプリごとの値（ペアワイズ）は見ない |
| p06-flow-partner-events.R4 | full | トピックへは発行者のワークロード ID で発行し、メタデータには利用者の間接参照と txn だけを入れ、AT を入れない | 未着手 | L47 | `lint:L47` が無い（未実装） |
| p06-flow-checklist.R2 | core | フックの失敗でクレームが欠けたら、受け手は拒否する（項目 2） | 未着手 | L37 | `lint:L37` は一部だけの実装（`absent_semantics.absent` の有無だけを見る。`effect` の列が無く、無いときに許すかは見ない）。同上 |
| p06-flow-checklist.R3 | full | 外部のトークンは入口で終わらせ、内部専用の形に替える（項目 3） | 未着手 | L41 | `lint:L41` が無い（未実装） |
| p06-flow-checklist.R4 | full | 受け取ったトークンを、別の宛先へそのまま渡さない（項目 4） | 未着手 | L41 | `lint:L41` が無い（未実装） |
| p06-flow-checklist.R5 | core | 下流は aud・scope・寿命で上流を超えない（項目 5） | 未着手 | N27 | 同上 |
| p06-flow-checklist.R6 | full | Txn-Token は専用ヘッダーで送り、アクセストークンにしない（項目 6） | 未着手 | N25 | 同上。B03 は目録の transport を txn_token_header のままにして、ホップの文で Authorization: Bearer で送った |
| p06-flow-checklist.R7 | full | 入口でも、各サービスでも検証する（項目 7） | 未着手 | N28 | 同上。#12 の B12（exp を見ずに受け入れる）も文にだけあった |
| p06-flow-checklist.R8 | core | 利用者が送った ID 系のヘッダーは、除去してから書き込む（項目 8） | 未着手 | T6-H | 同上 |
| p06-flow-checklist.R10 | full | sub・act・txn・承認 ID を分けて残し、トークン全文は残さない（項目 10） | 未着手 | L45 | `lint:L45` が無い（未実装） |
| p07-trust-boundary.R4 | full | DB の権限を選ぶクレームを最高権限として扱い、書ける発行元を限定し、名前空間を付けて製品の設定で対応付ける | 未着手 | L48 | `lint:L48` が無い（未実装）。registry:claims#privilege_level の列も無い |
| p07-lifetime-mismatch.R1 | full | プールの接続の最大寿命を、接続を開いたトークンの寿命以下にする | 未着手 | L49 | `lint:L49` が無い（未実装） |
| p07-masking.R1 | full | マスキングを解除するロールを選ぶクレーム・scope を最も機微なクレームとし、その発行ポリシーを平文の閲覧権として管理する | 未着手 | L48 | `lint:L48` が無い（未実装）。同上 |
| p07-data-layer-checklist.R4 | core | 認可には、本人が書き換えられない属性だけを使う（項目 4） | 未着手 | T6-D | 同上（A13 は返金の上限を担当者本人が書き換えられる） |
| p07-data-layer-checklist.R5 | full | DB ロールを選ぶクレームは高権限として発行元を限定する（項目 5） | 未着手 | L48 | `lint:L48` が無い（未実装） |
| p07-data-layer-checklist.R8 | full | トークンと接続の寿命を分け、プール接続の寿命を決める（項目 8） | 未着手 | L49 | `lint:L49` が無い（未実装） |
| p07-data-layer-checklist.R10 | core | クレームが欠けたら全件を許さず拒否し、DDM・RLS だけに頼らない（項目 10） | 未着手 | L37 | `lint:L37` は一部だけの実装（`absent_semantics.absent` の有無だけを見る。`effect` の列が無く、無いときに許すかは見ない）。欠けたときに全件を許すかは effect の列が無く見ない。DDM・RLS だけに頼らないかは観点書の問い |
| p08-refresh-reevaluation.R2 | core | 再計算されない・確かめられない IdP では AT を短くし、重要な判断は PDP に問い合わせる | 未着手 | T6-I | L5 は AT の寿命と volatility を比べる。リフレッシュで値を計算し直さない IdP では RT の続く間ずっと古い値が残るが、その性質を台帳に表す列が無い |
| p08-async-processing.R1 | full | キューやジョブの DB に利用者の AT・RT を入れない | 未着手 | L47 | `lint:L47` が無い（未実装） |
| p08-downstream-after-expiry.R1 | full | 利用者の RT（offline_access）をジョブ側に保持して延命しない | 未着手 | L47 | `lint:L47` が無い（未実装） |
| p08-decision-table.R2 | core | 公開クライアントは AT 1 時間以内、RT はローテーション＋再利用検知か送信者制約、ログアウトで RT を失効させる | 未着手 | T6-J | RT は L15、AT の 1 時間は L23 が見る。ログアウトで RT を失効させるか（revocation の手段）は見ない |
| p08-decision-table.R6 | full | 長時間ジョブ・非同期処理は利用者の RT を持たず、分単位で取り直す | 未着手 | L47 | `lint:L47` が無い（未実装） |
| p09-jws-is-readable.R1 | full | クレームを載せる前に、トークンが通るすべての場所（ブラウザ・ゲートウェイ・ログ・トレース）で誰が読めるかを問う | 未着手 | L50 | `lint:L50` が無い（未実装）。L65 は confidential_from を書いたクレームだけを見る |
| p09-jws-is-readable.R3 | full | 機微な情報を載せるなら暗号化（JWE）と受け手の認証か TLS のみを選び、最も簡単な対策として含めないことを先に検討する | 未着手 | L50 | `lint:L50` が無い（未実装） |
| p09-do-not-carry.R1 | full | 認証の秘密（パスワード・API キー）をトークンに載せない | 未着手 | L51 | `lint:L51` が無い（未実装）。L70 は名前からの推測との食い違いを warn にするだけ |
| p09-do-not-carry.R2 | full | 氏名・住所・生年月日などの機微な属性は、identity API・UserInfo で必要な受け手だけが取得する | 未着手 | L50 | `lint:L50` が無い（未実装） |
| p09-do-not-carry.R3 | full | sub に平文の個人情報（メール・社員番号）を入れず、不透明な ID かペアワイズの sub にする | 未着手 | L52 | `lint:L52` が無い（未実装） |
| p09-jwe-sd-jwt.R3 | full | SD-JWT では iss・aud・exp・cnf を選択的開示にしない | 未着手 | L53 | `lint:L53` が無い（未実装）。registry:token_types#selective_disclosure の列も無い |
| p09-jwe-sd-jwt.R4 | full | SD-JWT では鍵束縛を使い、保持者が開示を減らして第三者に転送できないようにする | 未着手 | L53 | `lint:L53` が無い（未実装） |
| p09-logs-traces.R1 | full | ログ・トレースにトークン全文と Authorization ヘッダーを残さない | 未着手 | L45 | `lint:L45` が無い（未実装） |
| p09-url-browser.R1 | full | AT を URI のクエリパラメータで渡さず、Authorization ヘッダーで送る | 未着手 | L54 | `lint:L54` が無い（未実装） |
| p10-four-questions.R4 | full | 宛先は aud で表し、1 つに絞る（MCP はサーバーの正規の URI） | 未着手 | N29 | L56 はホップの aud の数を見る。aud で表すこと（L27 が必須にする）は満たすが、MCP のサーバーの正規の URI かは見ない |
| p10-per-tool-scopes.R1 | full | ツールごとの最小スコープで始め、ワイルドカード・包括的なスコープを禁止する | 未着手 | L57 | `lint:L57` が無い（未実装） |
| p10-per-tool-scopes.R5 | full | エージェント用のトークンは分単位の短命とし、RT を出さない | 未着手 | L58 | `lint:L58` が無い（未実装）。計画に calib:errors#rt-unprotected（A05）を移した |
| p10-mcp-authorization.R3 | full | 受け取ったトークンを上流 API に渡さず、上流には別のトークンを使う（パススルー禁止） | 未着手 | L41 | `lint:L41` が無い（未実装） |
| p10-delegation-chain-depth.R2 | core | 各ホップの権限が前のホップの部分集合であることを確かめる | 未着手 | T6-G | L16 と試験 exchange-narrowing は upstream を書いた交換を見る。受けたトークンでなく自分の資格情報で下流を呼ぶホップ（#12 の B11・D12）は upstream が無く、比べない |
| p11-contract-test-gaps.R2 | full | ID は文字列で運び、2^53 を超える数値になる変更を検出する | 未着手 | L24 | `lint:L24` が無い（未実装）。test:consumer_contract#format-change-cases はある |
| p11-reserved-names.R1 | full | IdP・受け手のプラットフォームの予約名・予約接頭辞と衝突する名前を使わない | 未着手 | L34 | `lint:L34` が無い（未実装）。L2 は Cognito の一覧だけ |
| p11-reserved-names.R4 | full | 発行の段階で、予約名と台帳に無い名前を拒否する検査を入れる | 未着手 | L34 | `lint:L34` が無い（未実装）。L61 も要る |
| p11-audit-metrics.R2 | core | 廃止予定のクレームを読む受け手を、契約テストの宣言から集計する | 未着手 | T6-K | L18 は台帳の consumers から廃止予定の読み手を出す。契約テストの宣言から集計していない。計画の test:consumer_contract はアンカーが無く、実装済みにできない |
| p11-audit-metrics.R8 | full | 監査・指標の収集でもトークン全文をログに残さない | 未着手 | L45 | `lint:L45` が無い（未実装） |
| p12-priorities-deferrals.R6 | full | 委任の深さは標準を待たず、組織の規則と入口の検査で上限を設ける | 未着手 | L59 | `lint:L59` が無い（未実装） |

## 3. 足りない規則と、片づく要件（まとめ）

LLM の判断で、人の判断ではありません（#20）。件数の多い順。「core」はそのうち core の件数です。1 件は 1 つの規則にだけ数えた（ほかにも要る規則は 2. の理由の列に書いた）。

| 規則 | 件数 | core | 片づく要件 |
| --- | --- | --- | --- |
| L24 | 8 | 0 | p00-why-hard.R4、p04-type.R2、p04-type.R3、p04-type.R4、p04-type.R5、p04-type.R6、p04-absent-null-false-empty.R5、p11-contract-test-gaps.R2 |
| L37 | 7 | 6 | p03-custom-claim-injection.R1、p04-absent-null-false-empty.R2、p04-absent-null-false-empty.R3、p04-forward-compatibility.R2、p06-issuance-hook.R1、p06-flow-checklist.R2、p07-data-layer-checklist.R10 |
| L41 | 7 | 0 | p05-confused-deputy.R4、p06-stage-map.R6、p06-edge-exchange.R1、p06-narrow-downstream.R5、p06-flow-checklist.R3、p06-flow-checklist.R4、p10-mcp-authorization.R3 |
| L45 | 5 | 0 | p06-transaction-tokens.R7、p06-audit-trail.R6、p06-flow-checklist.R10、p09-logs-traces.R1、p11-audit-metrics.R8 |
| L34 | 4 | 1 | p02-check-before-creating.R6、p04-claim-names.R3、p11-reserved-names.R1、p11-reserved-names.R4 |
| L47 | 4 | 0 | p06-flow-partner-events.R4、p08-async-processing.R1、p08-downstream-after-expiry.R1、p08-decision-table.R6 |
| L50 | 4 | 1 | p06-audit-trail.R5、p09-jws-is-readable.R1、p09-jws-is-readable.R3、p09-do-not-carry.R2 |
| L28 | 3 | 0 | p00-incident-signature-valid.R3、p02-registered-claims.R2、p02-user-identifier.R1 |
| L33 | 3 | 0 | p03-confusing-differences.R3、p04-absent-null-false-empty.R4、p04-size-budget.R3 |
| L36 | 3 | 0 | p04-shape.R1、p04-shape.R2、p04-shape.R3 |
| L42 | 3 | 0 | p06-stage-map.R3、p06-stage-map.R4、p06-stage-map.R7 |
| L48 | 3 | 0 | p07-trust-boundary.R4、p07-masking.R1、p07-data-layer-checklist.R5 |
| N25 | 3 | 2 | p06-transaction-tokens.R2、p06-return-results.R2、p06-flow-checklist.R6 |
| T6-F | 3 | 3 | p04-single-issuer.R1、p04-single-issuer.R2、p06-flow-multitenant-saas.R4 |
| L39 | 2 | 0 | p05-three-principals.R2、p05-system-privileges.R2 |
| L44 | 2 | 0 | p06-transaction-tokens.R5、p06-flow-multitenant-saas.R3 |
| L49 | 2 | 0 | p07-lifetime-mismatch.R1、p07-data-layer-checklist.R8 |
| L51 | 2 | 1 | p04-namespace-object-example.R3、p09-do-not-carry.R1 |
| L52 | 2 | 1 | p06-flow-multitenant-saas.R6、p09-do-not-carry.R3 |
| L53 | 2 | 0 | p09-jwe-sd-jwt.R3、p09-jwe-sd-jwt.R4 |
| N27 | 2 | 2 | p06-narrow-downstream.R1、p06-flow-checklist.R5 |
| N28 | 2 | 0 | p06-validation-split.R1、p06-flow-checklist.R7 |
| T6-A | 2 | 2 | p02-scope.R5、p04-carry-or-query.R4 |
| T6-B | 2 | 2 | p03-entra-oid-tid.R4、p06-flow-browser-to-db.R5 |
| T6-C | 2 | 2 | p04-immutable-identifiers.R1、p06-flow-multitenant-saas.R1 |
| T6-D | 2 | 2 | p04-split-by-writer.R3、p07-data-layer-checklist.R4 |
| T6-H | 2 | 2 | p06-header-forwarding.R1、p06-flow-checklist.R8 |
| L29 | 1 | 0 | p02-tenant-org.R2 |
| L30 | 1 | 0 | p02-delegation-client.R2 |
| L32 | 1 | 0 | p03-absorb-idp-differences.R4 |
| L35 | 1 | 0 | p04-namespace.R3 |
| L38 | 1 | 0 | p04-case-and-characters.R1 |
| L40 | 1 | 0 | p05-role-explosion.R1 |
| L54 | 1 | 0 | p09-url-browser.R1 |
| L57 | 1 | 0 | p10-per-tool-scopes.R1 |
| L58 | 1 | 0 | p10-per-tool-scopes.R5 |
| L59 | 1 | 0 | p12-priorities-deferrals.R6 |
| N1 | 1 | 1 | p04-claim-names.R1 |
| N29 | 1 | 0 | p10-four-questions.R4 |
| T6-E | 1 | 1 | p04-reject-missing-required.R1 |
| T6-G | 1 | 1 | p10-delegation-chain-depth.R2 |
| T6-I | 1 | 1 | p08-refresh-reevaluation.R2 |
| T6-J | 1 | 1 | p08-decision-table.R2 |
| T6-K | 1 | 1 | p11-audit-metrics.R2 |
| T6-L | 1 | 1 | p00-incident-signature-valid.R2 |

読み方：
- **件数で先に効くのは L24・L37・L41**（3 つで 22 件）。ただし L24・L41 の 15 件はすべて full
- **core に効くのは L37（6 件）と、この点検の案 T6-A〜L（19 件）**、それに N25・N27・N1（5 件）。core の未着手 34 件のうち、未実装の L の規則（L37 以外）で片づくのは L34・L50・L51・L52 の 4 件だけで、残りは既存の規則の「宣言の外にある書き方」を読む拡張です
- 案の多くは、規則が読まない文（`enforced_at.check`・`validates.checks`・ホップの `note`・カタログの回答）に誤りを書いた #12 の誤りから導いた。文を語で読むと正しい設計に指摘が出る（RULES.md の L46）ので、T6-B・T6-D・T6-I のように**列を足して宣言にする案**を先に検討する。T6-C・T6-H は文を読む案で、L74 と同じく warn から始め、対照の設計書（control-a〜d）で誤検知を測ってから決める

### この点検で足す案（#68 に足す候補）

| 案 | 中身 |
| --- | --- |
| T6-A | 受け手ごとの絞り込み：クレーム（authorization_details を含む）が載る種別・ホップの aud に、そのクレームの consumers に無い受け手がいれば warn |
| T6-B | データ層の絞り込みの出どころ：db_connection のホップに接続の役割（RLS をすり抜けるか）と絞り込みの値の出どころ（検証したクレーム・tctx か、要求の引数か）の列を足し、すり抜ける役割・要求の引数なら error（L9 の拡張） |
| T6-C | 照合の文の変わりうる名前：enforced_at.check・validates.checks に L3 の変わりうる名前（email・preferred_username・upn、メールのドメイン）か台帳に行の無いクレーム名があれば warn（L3・L74 の拡張） |
| T6-D | 本人が編集できる属性（drift）：IdP の設定の書き出しで、利用者が編集できる属性（Keycloak のユーザープロファイルの edit に user）を、usage が authz・identifier の行に写すマッパーがあれば error（DRIFT.md の新しい規則） |
| T6-E | 必須の弱め（L10 の拡張）：前の版から required_claims の名前を外す、on_missing を拒否から変える、を warn |
| T6-F | 書き手の限定：authoritative_writer・modifiers の writer、reissue・exchange の exchanger が組織の発行者（catalog_answers の idp と、宣言した STS・TTS）でなければ error |
| T6-G | 上流の無いホップ：トークンを受けたサービスから出るホップが upstream を書かず、別の種別（自分の client credentials の AT など）で下流を呼べば warn |
| T6-H | 書いていない ID 系ヘッダー：ホップの note・validates.checks・カタログの回答の文に X-…-Id の形のヘッダー名があり、forwarded_headers に無ければ warn（L8 の拡張） |
| T6-I | リフレッシュで計算し直さない IdP：その性質を台帳に宣言し、L5 の比較に AT でなく RT・セッションの寿命を使う（L5 の拡張） |
| T6-J | ログアウトでの RT の失効：公開クライアントの RT の revocation にログアウトの手段（rp_initiated_logout・back_channel_logout・revocation_endpoint・session_delete）が無ければ warn（L15 の拡張） |
| T6-K | 契約テストからの集計：test:consumer_contract に受け手ごとの宣言のアンカーを置き、L18 がそこから廃止予定の読み手を数える |
| T6-L | 内部のトークンの期限：採用の JWT の種別（internal_token・txn_token を含む）に required_claims が無いと L27 が何も見ないので、required_claims を求め、exp・iss・aud を必須にする（L27 の拡張） |

`templates/review/triage.yaml` の `proposed_rules` には足していない。足すと観点書の区分の検査（`review_triage.py`）と対応づけが要るので、#68 で採否を決めるときに一緒に足す。

## 4. すでに実装済みの要件で、同じ反例が当たるもの（直していない）

この点検の対象（#6 の未着手）の外なので、状態は変えていない。同じ基準で読み直すと、次は実装済みのままでよいかを独立点検で確かめるべきです。

| 要件（担当） | 頼る規則 | 当たる #12 の誤り |
| --- | --- | --- |
| p12-antipatterns-2.R5（#5）、p00-why-hard.R6・p06-stage-map.R5（#6、前から実装済み） | L8 | B16：入口が書く X-Tenant-Id・X-User-Id がカタログの回答とホップの note にだけあり、L8 は何も出さない。試験 spoofed-identity-header は参照の受け手が除くことを確かめる |
| p02-user-identifier.R2（#6、前から実装済み） | L3 | C08（preferred_username で引く）・D11（台帳に行の無い emp_no で引く）。どちらも照合の文にだけある |
| p04-split-by-writer.R2（#6、前から実装済み） | L31 | A13：本人が編集できることが本文と IdP の設定にだけあり、台帳の書き手は hr-sync |
| p06-flow-multitenant-saas.R2（#8）、p12-antipatterns-1.R4（#5） | L9 | B08（テナントをメールのドメインで決める）・B06（BYPASSRLS の役割と要求の引数で絞る） |

## 計画の項目の変更（3 件）

| 要件 | 変更 | 理由 |
| --- | --- | --- |
| p06-flow-checklist.R1 | `lint:L5` を足した | 項目 1 の後半（フックには安定した属性だけ）は L5 が見る。観点書の cf-01 も L4・L5 を名指す |
| p08-token-types-lifetimes.R1 | `lint:L17` を `lint:R1` に替えた | L17 は kid・alg・typ の規則で、寿命を見ない。種類ごとの `max_lifetime` を必須にするのは R1 |
| p08-rotation.R1 → p10-per-tool-scopes.R5 | `calib:errors#rt-unprotected` を移した | A05 は機密クライアントのエージェントの 30 日の RT。公開クライアントの要件の例ではなく、「エージェントに RT を出さない」に背く |

`calib:errors#rt-unprotected` の順（`planned_items.yaml` の 10 番目＝#12 の例 10）は変えていない。

## 確かめたこと

- `python tools/trace_check.py`・`--tier core`：OK
- `python tools/template_check.py`・`review_check.py`・`review_triage.py --check`・`calibration_check.py check`・`catalog_check.py`・`check_slide_refs.py templates`：OK
- `python tools/build_claims_viewer.py`：スキーマと RULES.md を取り込むので作り直した（build id だけが変わる）。`--check`：OK
- `pytest`：`test_trace_check.py`（103 件）と、触ったファイルを読む `test_catalog_check.py`・`test_registry_v1.py`・`test_template_check.py`・`test_claim_lint_render.py`（157 件）が通過。`tools/tests` の全体は流していない（規則の中身は変えていない）

## 残ること

- 実装済みにした 18 件のうち 8 件は宣言の値を信じる規則（L5・L9・L16）に頼る。限界は要件の `note` と 1. の表に書いた
- 案 T6-A〜L は誤検知を測っていない。#68 で採るときに、記入例 A・B、パイロット B・C、較正の 8 つの設計書で測る
- 人による点検は未実施（#20）。作成とは別の LLM のセッションによる独立点検は `research/reviews/trace-6-2026-12-19.md`（2026-12-19。2. の L37 の理由と 67 件の内訳を直した）
