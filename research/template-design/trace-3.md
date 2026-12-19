# #3（台帳 v1）の未着手の要件の点検（対応表 #22）

作成方法：生成AI（Claude）を使って作成。LLM による判断で、人による検証ではありません（#20）

## 目的

#3 の完了基準は「対応表（#22）でこの issue に割り当てられた要件が、すべて実装済みになっている」です。この記録は、#3 の未着手の要件 98 件を 1 件ずつ見た結果です。要件の文とスライドの元（`docs/slides.json`）を読み、台帳のスキーマ（`claims`・`token_types`・`hops`）、`templates/registry/README.md` の列の説明、`questions.yaml`、カタログ、記入例、計画の項目のほかの成果物（lint・テンプレート・試験）を確かめました。

基準は、台帳 v1 の見直し（`research/reviews/registry-v1-trace-review.md`）と、前の 2 回の点検の独立点検（`research/reviews/trace-18-19-8-2026-12-16.md`・`trace-5-2026-12-19.md`）に合わせました。
- **宣言**の要件（決める・書く・答える）：列がスキーマにあり、意味が README かスキーマに書いてあれば満たす。任意の列なら、限界として note に書く
- **規定**の要件（〜にする・〜しない・〜だけを読む）：規則（スキーマ・R1・lint）か試験が、その規定を確かめるときだけ満たす。列があるだけ・description に書いただけでは満たさない
- 実際の失敗の形が、規則の読まない自由記述（`verification_method`・`enforced_at` の文など）にあるものは、実装済みにしない
- 規則が値を見ず宣言の有無だけを見るとき、要件が値を求めているなら（「下限を置く」「最長の寿命が切れてから」など）実装済みにしない

スキーマの列は足していません（列を足すには版を上げる必要があり、別の issue で扱う）。

## 件数

| | 未着手 | 実装済み |
| --- | --- | --- |
| #3（前） | 98（core 79・full 19） | 54 |
| #3（後） | 59（core 44・full 15） | 93 |
| #3（独立点検の後） | 66（core 50・full 16） | 86 |
| 全体（前） | 339 | 362 |
| 全体（後） | 300 | 401 |
| 全体（独立点検の後） | 307 | 394 |
| core（前） | 216 | 273 |
| core（後） | 181 | 308 |
| core（独立点検の後） | 187 | 302 |

## この PR で変えたもの

- **`req:` の印**：実装済みにした要件の計画の項目に `req:` を足した。台帳のスキーマは `$comment`（無い列には `"$comment": "Trace: req:…"` を足した。検証の意味は変わらない）、`questions.yaml` は `trace`、RULES.md は規則の行の注、テンプレート・試験は項目の印の行、カタログは `lifetime_impact` の注。どれも中身は変えていない
- **計画の項目の追加・付け替え**（本当に要件を確かめている規則を項目にした）：
  - `lint:L17` を p01-client-made-jwts.R3・p01-attack-patterns.R4・p03-cognito-token-use.R1 に（typ の列だけでは区別を強制しない。強制するのは L17）
  - `lint:L5` を p00-claims-are-contracts.R5・p01-self-contained-vs-reference.R3 に、`lint:L27` を p03-cognito-token-use.R3 に、`lint:R3b` を p03-custom-claim-injection.R4 に、`lint:L1a` を p03-confusing-differences.R2 に、`lint:L10` を p11-change-procedure.R2 に
  - `lint:L62` を p06-grant-types.R1 に。`planned_items.yaml` に `lint:L62`（#6、`origin: proposed`）を足し、`new_items.md` を作り直した
  - p11-why-govern.R3・p11-ownership.R4 の `test:consumer_contract`（ファイル全体。アンカーが無いと実装済みにできない）を、その要件を確かめる `test:consumer_contract#declared-reads` に付け替えた（p00-claims-are-contracts.R7 と同じ試験）
- **README（`templates/registry/README.md`）**：
  - 5.（スライド 61 の表）：「観点書が無いので未着手」の文を、今の状態（観点書が問う、任意の列は機械で見ない、名前・型・形は規則が無く未着手）に直した
  - 11.：「名前空間の下の名前が台帳に登録されているかを機械で確かめるのは L1b・L34」は言い過ぎだった。L1b は台帳の行の名前空間の宣言を見るだけで、L34 は無い。Keycloak だけ drift の D1 が見る、と直した
  - 3.2 の `jwks_cache_ttl` の意味に、更新の周期であることと L17 が有無を見ることを書いた
- **要件の note**：実装済みにした 39 件には根拠と限界を、未着手の 59 件には足りないものを書いた
- `templates/runtime/consumer_contract.md` の declared-reads の「要件」の行に 2 件を足した

## 要件ごとの判断

### 実装済みにした 39 件

独立点検（`research/reviews/trace-3-2026-12-19.md`）で、このうち 7 件（行の「限界」の列に **独立点検で未着手に戻した** と書いたもの）を未着手に戻した。実装済みは 32 件。

| ID | tier | 要件 | 成果物とアンカー（`req:` の場所） | 満たす理由 | 限界 |
| --- | --- | --- | --- | --- | --- |
| p00-claims-are-contracts.R1 | core | クレームごとに、書き込める主体（発行者）を 1 つに決める | `registry:claims#authoritative_writer`、`lint:L4` | authoritative_writer（R1 で必須。段階ごとの書き手と configurable_by）と L4（同じ段階に書き手が 2 つ以上、書き手と modifiers の重複を error） | — |
| p00-claims-are-contracts.R2 | core | 衝突しない名前と名前空間を決める | `registry:claims#namespace`、`lint:L1b` | namespace（R1 で必須、最上位は null）と L1b（名前空間なしの未登録名、宣言していない名前空間・URI でない名前空間、同じ名前で型か意味の違う行を error） | IdP の予約名との衝突（案 L34）は見ない |
| p00-claims-are-contracts.R5 | core | 値がいつまで正しいか、変わったらどう反映するか（寿命）を決める | `registry:claims#volatility`、`registry:claims#on_revoke`、`lint:L5`（足した項目：`lint:L5`） | volatility（R1 で必須。定義は README の 3.1）・propagation_delay（R1）・on_revoke と L5（volatility が受け入れの上限より短いのに、その秒数以内に効く失効の手段が無ければ error） | on_revoke は自由記述で、L5 は目録の revocation と introspection_cache_ttl を見る |
| p00-incident-signature-valid.R1 | core | 「署名が正しい」と「受け入れてよい」を分け、iss と検証の鍵の組を確かめる（鍵と発行者の対応） | `registry:token_types#issuers`、`template:modules/M_token_validation#issuer`、`test:negative_tests#untrusted-key` | token_types の issuers（iss と jwks_uri の対をスキーマで必須。鍵はそこからだけ取る）、M_token_validation の 2.（鍵と発行者の対応を問う）、試験 untrusted-key（別の発行者の鍵の署名を拒否）。p12-antipatterns-1.R5 と同じ根拠 | — |
| p01-jwt-structure.R1 | core | ヘッダーの値（alg・kid・typ）を受け手は鵜呑みにせず、受け手の設定と照合する | `registry:token_types#alg_allowlist`、`registry:token_types#typ`、`template:modules/M_token_validation#header-params` | 受け手の設定を台帳に持つ：alg_allowlist（R1・L17、試験 alg-none・alg-confusion）、typ（R1・L17、試験 typ-wrong）、key_source（header_key_params は reject だけをスキーマで許す。試験 jku-x5u・embedded-jwk）。M_token_validation の 4. が kid・jku・x5u・jwk・x5c を問う | kid を事前に取得した鍵の一覧の中だけで探すかは、テンプレートの問いだけで機械では見ない |
| p01-validation-order.R2 | core | alg が許可リストに入っているかを確かめる | `registry:token_types#alg_allowlist`、`template:modules/M_token_validation#alg`、`lint:L17`、`test:negative_tests#alg-none` | alg_allowlist（JWT で R1 必須の許可リスト）、L17（none、HS* と jwks_uri の発行者の並びを error）、M_token_validation の 3.、試験 alg-none | — |
| p01-dangerous-header-params.R1 | core | alg は禁止リストではなく許可リストで照合する | `registry:token_types#alg_allowlist`、`template:modules/M_token_validation#alg`、`test:negative_tests#alg-none` | alg_allowlist は許可リストの形しか持たない（禁止リストの列は無い）。JWT で R1 必須。M_token_validation の 3.、試験 alg-none | 「鍵ごとに 1 つ」は description だけで機械では見ない（p12-antipatterns-1.R1 の note と同じ） |
| p01-key-rotation-jwks.R1 | full | 検証の鍵は、設定した iss のメタデータの jwks_uri から取り、鍵がその発行者のものかを確かめる。jku・x5u はそのままたどらない（許可リストで SSRF を防ぐ） | `registry:token_types#issuers`、`registry:token_types#key_source`、`test:negative_tests#untrusted-key` | issuers（iss と jwks_uri の対）、key_source（header_key_params: reject だけをスキーマで許す）、試験 untrusted-key | key_source.from は configured_jwks_uri・static_keys も書ける（メタデータの jwks_uri に限らない）。どれを選んでも鍵は設定した取得元からだけ取る |
| p01-key-rotation-jwks.R2 | core | JWKS を kid ごとにキャッシュし、キャッシュの寿命と更新の周期を決める | `registry:token_types#jwks_cache_ttl`、`template:modules/M_token_validation#jwks-cache` | jwks_cache_ttl（採用した JWT の種別に無ければ L17 が error）、unknown_kid の refetch_min_interval_seconds、M_token_validation の 9. | L17 は宣言の有無だけを見て、値が十分かは見ない。「kid ごとに」キャッシュするかは列で表さない（受け手の実装） |
| p01-client-made-jwts.R3 | full | クライアントが作る JWT（assertion・Request Object・DPoP の proof）は、種類ごとに typ と検証の規則を分け、互いに受け入れない | `registry:token_types#typ`、`test:negative_tests#typ-wrong`、`lint:L17`（足した項目：`lint:L17`） | typ（種別ごと）と L17（種類の違う種別が同じ typ なら、排他の kind_discriminator が無い限り error）、試験 typ-wrong（dpop+jwt など AT でない typ を API が拒否） | 試験は API の側だけで、AS が assertion と Request Object を取り違えないかは IdP の製品の挙動で、試験していない |
| p01-self-contained-vs-reference.R3 | core | すぐ取り消す必要がある重要な操作は、参照型か問い合わせで判断する | `registry:claims#on_revoke`、`review:perspectives#q-revocation-delivery`、`lint:L5`（足した項目：`lint:L5`） | volatility を短く（0 を含む）書いたクレームは、L5 が、その秒数以内に効く問い合わせ・失効の手段（introspection・db_lookup・status_list など）を求める。on_revoke に反映の手段、観点書の q-revocation-delivery | どの操作が「重要」かは書き手が volatility で表す。値を長く書けば L5 は出ない（観点書で問う） |
| p01-attack-patterns.R4 | core | トークンの種類ごとに検証規則を分ける | `registry:token_types#typ`、`test:negative_tests#typ-wrong`、`lint:L17`（足した項目：`lint:L17`） | typ と L17（種類の違う種別の typ の重なりを error）、試験 typ-wrong | — |
| p02-roles-groups-entitlements.R5 | core | roles・groups を書いてよい発行者を限定し、別の発行者による詐称を受け入れない | `registry:claims#issuers`、`lint:L1b` | claims の issuers（R1 で必須。付けてよい iss）と L1b（クレームが載る種別の受け入れる iss が、クレームの issuers に無ければ error） | — |
| p03-cognito-token-use.R1 | core | API では種類を判別するクレーム（typ・token_use など）で AT だけを受け、ID トークンを拒否する | `registry:token_types#typ`、`template:modules/M_token_validation#typ`、`test:negative_tests#typ-wrong`、`lint:L17`（足した項目：`lint:L17`） | typ（無ければ (absent)）と kind_discriminator（token_use など）、L17（排他と言えない組は error）、M_token_validation の 7.（Cognito の token_use の行）、試験 typ-wrong（live で Keycloak の ID トークンを拒否） | — |
| p03-cognito-token-use.R3 | core | aud を必須とする検証部品をそのまま使わず、aud の無いトークンの扱いを検証の設定に明示する | `registry:token_types#required_claims`、`test:negative_tests#missing-required`、`lint:L27`（足した項目：`lint:L27`） | required_claims と audience_claim、L27（aud の欠けは error。Cognito の AT の client_id を audience_claim に書いたときだけ info）、試験 missing-required | — |
| p03-cognito-token-use.R6 | core | 署名と exp の確認だけではサインアウト・失効を検出できないので、失効の手段を決める | `registry:token_types#revocation`、`template:00_core#lifecycle`、`review:perspectives#q-revocation-delivery` | revocation（R1 で必須。手段と最悪の秒数をスキーマで必須。exp_only も明示の選択）、00_core の 9.、観点書の q-revocation-delivery。L5 が鮮度の許容より長い場合に手段を求める | — |
| p03-custom-claim-injection.R4 | core | リフレッシュ時にもフックが実行されるか（再計算の契機）を IdP ごとに書く | `registry:claims#recompute_trigger`、`catalog:issue_events#lifetime_impact`、`lint:R3b`（足した項目：`lint:R3b`） | カタログの I02（リフレッシュ）に IdP ごとの hook_invoked と lifetime_impact（#2）、台帳の recompute_trigger。R3b は hook_invoked が no の発行で独自クレームを運ぶ設計を error にする | recompute_trigger は R3b が読まない。カタログに IdP の行が無い IdP は見られない |
| p03-confusing-differences.R2 | core | scope は正規化した 1 つの形で内側に渡す | `registry:claims#shape`、`template:profiles/P5_internal_propagation#edge-conversion`、`lint:L1a`（足した項目：`lint:L1a`） | shape と L1a（登録名 scope の形は登録どおり space_delimited だけ）。IdP の scp は L1b の idp_defined の条件で入口だけが読む行に限られる。P5 の 1.（scope の形を入口でそろえる） | — |
| p04-token-is-snapshot.R1 | core | 載せたクレームは発行時点の写しで期限まで使われる前提で、値の変化が反映されるまでに許す時間を決める | `registry:claims#volatility`、`template:00_core#freshness`、`review:perspectives#q-freshness-mitigation` | volatility（R1 で必須。元になる事実の変化から受け手が古い値で判断しなくなるまでに許す秒数）、00_core の 9.2、観点書の q-freshness-mitigation | — |
| p04-type.R1 | core | クレームごとに型を 1 つに固定して台帳に書き、実際のトークンの型と一致することを確かめる | `registry:claims#type`、`test:consumer_contract#type-shape-match` | type（列挙の 1 つ、R1 で必須）と試験 type-shape-match（実際に発行したトークンの型と形が台帳と一致） | — |
| p04-single-issuer.R3 | core | 受け手は、許可した発行者のクレームだけを信じる | `registry:token_types#issuers`、`template:modules/M_token_validation#issuer` | token_types の issuers（許可する iss の一覧、JWT で R1 必須）、M_token_validation の 2.。試験 iss-mismatch・untrusted-key | — |
| p04-design-checklist.R1 | core | 「載せるか」：認可に使い、寿命の間に変わらないかを答える | `registry:README#slide-61-map`、`registry:claims#usage`、`registry:claims#volatility`、`review:perspectives#design-checklist` | README の 5. の表と usage・volatility（どちらも R1 で必須）、観点書の design-checklist | — |
| p04-design-checklist.R2 | core | 「既存」：登録名・IdP の既存クレームで足りないかを答える | `registry:README#slide-61-map`、`registry:claims#registered_ref`、`registry:claims#prior_art_search`、`review:perspectives#design-checklist` | README の 5. と registered_ref（IANA の登録名に無ければ L1a が error）・prior_art_search、観点書の design-checklist | **独立点検で未着手に戻した**（任意の列だけで、書かなくても検査が通る）。prior_art_search は任意の列（答えを残す場所。書いたかは観点書で問う） |
| p04-design-checklist.R4 | core | 「ツール」：受け手の全ツールで参照できるかを答える | `registry:README#slide-61-map`、`registry:claims#consumer_access_path`、`review:perspectives#design-checklist` | README の 5. と consumer_access_path、観点書の design-checklist | **独立点検で未着手に戻した**（任意の列だけで、書かなくても検査が通る）。consumer_access_path は任意の列。全ツールで実際に読めるかの試験（tool-access-path）は #21 に後回し |
| p04-design-checklist.R7 | core | 「欠落」：無い・null・false・空配列の意味を決めたかを答える | `registry:README#slide-61-map`、`registry:claims#absent_semantics`、`review:perspectives#design-checklist` | README の 5. と absent_semantics・on_missing（R1 で必須）、観点書の design-checklist | **独立点検で未着手に戻した**（任意の列だけで、書かなくても検査が通る）。absent_semantics は任意の列（認可のクレームで拒否しないなら L37 が absent を求める） |
| p04-design-checklist.R8 | core | 「比較」：大小の扱いを決め、完全一致で比べるかを答える | `registry:README#slide-61-map`、`registry:claims#value_normalization`、`review:perspectives#design-checklist` | README の 5. と value_normalization（case・compare・normalized_by を必須）、観点書の design-checklist | **独立点検で未着手に戻した**（任意の列だけで、書かなくても検査が通る）。value_normalization は任意の列 |
| p04-design-checklist.R9 | core | 「識別子」：名前ではなく変わらない ID かを答える | `registry:README#slide-61-map`、`registry:claims#paired_id`、`lint:L3`、`review:perspectives#design-checklist` | README の 5. と paired_id・identifier_properties（usage: identifier でスキーマ必須）、L3（変わりうる名前を識別子・認可に使うと error）、観点書の design-checklist | — |
| p04-design-checklist.R10 | core | 「書き手」：誰が書けるかを決め、申告の値と分けたかを答える | `registry:README#slide-61-map`、`registry:claims#provenance`、`registry:claims#authoritative_writer`、`review:perspectives#design-checklist` | README の 5. と authoritative_writer（R1）・provenance、観点書の design-checklist | **独立点検で未着手に戻した**（任意の列だけで、書かなくても検査が通る）。— |
| p04-design-checklist.R11 | core | 「サイズ」：上限と、超えたときの挙動を決めたかを答える | `registry:README#slide-61-map`、`registry:claims#max_bytes`、`registry:claims#overflow_strategy`、`review:perspectives#design-checklist` | README の 5. と max_bytes・overflow_strategy（R1。切り詰めは書けない）、観点書の design-checklist | — |
| p04-design-checklist.R12 | core | 「必須」：欠けたら拒否するか、発行者は 1 つかを答える | `registry:README#slide-61-map`、`registry:claims#on_missing`、`lint:L7`、`lint:L4`、`review:perspectives#design-checklist` | README の 5. と on_missing（R1）、L7（必須クレームの on_missing が拒否でない、逆向きも error）、L4（段階ごとの書き手が 1 つ）、観点書の design-checklist | — |
| p05-coarse-fine-layers.R4 | core | ロール・グループには roles・groups・entitlements の名前を使い、値の語彙は組織で決めて台帳に書く | `registry:claims#value_vocabulary`、`lint:L1a` | L1a（roles・groups・entitlements 以外の名前で役割を作ると error）と value_vocabulary（values と owner を必須） | **独立点検で未着手に戻した**（任意の列だけで、書かなくても検査が通る）。value_vocabulary は任意の列（p02-roles-groups-entitlements.R2 と同じ「宣言（任意）」） |
| p06-grant-types.R1 | full | 利用者の発行は認可コードを使い、公開クライアントは PKCE を使う | `registry:token_types#client_type`、`template:00_core#issuance-profile`、`lint:L62`（足した項目：`lint:L62`） | grants の列挙に implicit・password は無く、認可コードは authorization_code_pkce だけ（スキーマ）。client_type: public なら L62 が E-public-pkce（grants に authorization_code_pkce）を warn で求める。00_core の発行方式の選択 | 台帳 v1 の見直し（registry-v1-trace-review.md）で L62 が無いため戻した要件。L62 ができたので実装済みにした |
| p08-revocation-propagation.R1 | core | トークン種別ごとに、失効を届ける手段（イントロスペクション・状態リスト・SSF/CAEP）を選び、届くまでの時間を書く | `registry:token_types#revocation`、`review:perspectives#q-revocation-delivery` | revocation（R1 で必須。method と delay_seconds をスキーマで必須）、観点書の q-revocation-delivery | — |
| p09-pairwise-identifiers.R1 | full | 外部の受け手に出す sub をペアワイズにするかを、トークン種別ごとに決める | `registry:token_types#subject_type`、`review:perspectives#q-pairwise-external` | subject_type（public・pairwise）を種別ごとに書く。観点書の q-pairwise-external | **独立点検で未着手に戻した**（任意の列だけで、書かなくても検査が通る）。subject_type は任意の列（宣言（任意））。外部の受け手がいる種別で書いたかは観点書で問う |
| p10-four-questions.R5 | core | 誰が持つべきかは cnf で表し、DPoP・mTLS の鍵に束縛する | `registry:questions#q-holder`、`lint:L15`、`template:modules/M_sender_constraint#dpop-vs-mtls` | questions.yaml の q-holder（仕組みは cnf）、L15（送信者制約のある種別に cnf の行が無い、cnf の受け手の enforced_at が無いと warn）、M_sender_constraint の dpop-vs-mtls | — |
| p11-why-govern.R3 | core | クレームの集合を、受け手と事前に合意した契約として台帳と契約テストで管理する | `registry:claims#consumers`、`test:consumer_contract#declared-reads`（付け替え：`test:consumer_contract` → `test:consumer_contract#declared-reads`） | consumers（R1。読んでよい受け手）と試験 declared-reads（参照の受け手が読むクレームが consumers にあるか。外すと失敗する）。変更は L10（diff）が破壊的変更を error にする。p00-claims-are-contracts.R7 と同じ根拠 | 計画の項目をファイル全体（test:consumer_contract）から、その試験のアンカーに直した |
| p11-registry-fields.R1 | core | 名前：名前空間つきの完全な名前を決める | `registry:claims#name`、`registry:claims#namespace`、`lint:L1b` | name・namespace（R1）と L1b（p00-claims-are-contracts.R2 と同じ） | — |
| p11-change-procedure.R2 | core | 選択制→期日で既定→旧形式の廃止の段階で進め、台帳の状態を更新する | `registry:claims#status`、`registry:claims#sunset_on`、`lint:L18`、`lint:L10`（足した項目：`lint:L10`） | status（proposed・active・deprecated・sunset）・sunset_on、L18（deprecated・sunset を読む受け手を warn）、L10（sunset でない採用のクレームの削除・改名を error） | 段階の順（選択制 → 期日で既定）そのものは列の値で表すだけで、順序は見ない |
| p11-ownership.R4 | core | 受け手のチームは読むクレームを台帳に登録し、契約テストを持つ | `registry:claims#consumers`、`test:consumer_contract#declared-reads`（付け替え：`test:consumer_contract` → `test:consumer_contract#declared-reads`） | consumers（R1）と試験 declared-reads（受け手が読むクレームを台帳に登録していなければ失敗） | 計画の項目をファイル全体から、その試験のアンカーに直した |

### 未着手のままの 59 件

（独立点検で戻した 7 件は、上の表に残し、下の「足りないもののまとめ」の「任意の列を、条件つきで求める規則が無い」に足した。未着手は 66 件）

| ID | tier | 要件 | 足りないもの | 分類 |
| --- | --- | --- | --- | --- |
| p01-key-rotation-jwks.R3 | core | 知らない kid では JWKS を取り直し、取り直しの間隔に下限を置き、取り直しに失敗したら最後に取れた鍵で続ける | unknown_kid の値を見る規則。L17 は宣言の有無だけを見る。refetch_min_interval_seconds が 0、on_fetch_failure が reject の行を warn にする（スキーマは両方を許す） | 列はあるが、値を見る規則が無い（既存の規則の拡張で足りる） |
| p01-key-rotation-jwks.R4 | core | 新しい鍵は署名に使う前に公開し、古い鍵はその鍵で署名した最長の寿命のトークンが切れてから JWKS から外す | key_rotation の値を見る規則。retire_after_seconds が、その鍵で署名する種別の max_lifetime＋max_clock_skew より短い、publish_before_use_seconds が受け手の jwks_cache_ttl＋取り直しの間隔より短い、を error にする（L17 の拡張） | 列はあるが、値を見る規則が無い（既存の規則の拡張で足りる） |
| p01-client-made-jwts.R1 | full | クライアントの assertion（private_key_jwt）の aud は AS の issuer だけにし、AS はそれ以外の aud を拒否する | クライアントの assertion の種別の aud が AS の issuer 1 つだけかを見る規則（目録の aud と、AS の issuers の iss の照合） | 新しい規則が要る（列はある） |
| p01-client-made-jwts.R4 | full | クライアントが作る JWT に、組織の独自クレームを載せない（筆者の推奨） | 台帳の carried_in にクライアントが作る種別（assertion・Request Object・DPoP proof）を書いた組織のクレームを error にする規則 | 新しい規則が要る（列はある） |
| p01-id-token-vs-access-token.R3 | core | アクセストークンの typ を at+jwt にして ID トークンと区別する | AT の typ を at+jwt にすることを求める規則。L17 は種別どうしの typ の違い（か排他の kind_discriminator）だけを求め、at+jwt でなくても通る。IdP が選べない場合を除き、JWT の AT の typ が at+jwt でなければ warn にする（記入例 A は at+jwt） | 列はあるが、値を見る規則が無い（既存の規則の拡張で足りる） |
| p02-registered-claims.R6 | core | JWT のアクセストークンに RFC 9068 の必須クレーム（iss・exp・aud・sub・client_id・iat・jti）を入れる | L27 の RFC 9068 の検査は typ: at+jwt の種別だけで、却下の行で逸脱を記録すれば info に下がる。typ が JWT の AT（Keycloak の既定など）は見ない。記入例 A は client_id を却下して逸脱を記録している。計画の項目も lint:L17 で、検査をしているのは L27（項目の付け替えが要る） | 列はあるが、値を見る規則が無い（既存の規則の拡張で足りる） |
| p02-name-categories.R3 | core | 登録名で意味が十分に表せる属性は、その登録名を使う（まず登録簿を探す） | L1a の同義語の検査は roles・groups・entitlements だけ。名前空間の下に登録名と同じ名前・同義の名前（https://…/email など）を作っても出ない。名前空間つきの名前が IANA の登録名と同じなら warn にする規則が要る | 新しい規則が要る（列はある） |
| p02-user-identifier.R3 | full | ペアワイズの sub をアプリや IdP をまたいで突き合わせない | ペアワイズの sub を、アプリ・IdP をまたぐキーに使っていないかを見る規則（subject_type: pairwise の種別の sub を、別の aud の受け手が識別子に使う宣言） | 新しい規則が要る（列はある） |
| p02-user-identifier.R5 | core | 名前（表示）と ID（識別）を分け、複数の IdP をまたぐ社内キーが要るなら変わらない ID を独自クレームにする | 前半（名前を識別子にしない）は L3 が見るが、後半（複数の IdP をまたぐ社内キー）は見ない。IdP が複数の設計で、受け手が IdP の sub を識別子に使う宣言を warn にする規則 | 新しい規則が要る（列はある） |
| p02-scope.R4 | full | authorization_details の type は、自分が管理する URI を既定とする（推奨）。外れるなら理由を書く | authorization_details の type の語彙（value_vocabulary.values）が組織の名前空間の URI か、外れるなら理由があるかを見る規則 | 新しい規則が要る（列はある） |
| p02-auth-strength-session.R1 | core | acr の値の語彙と、どの値がどの水準かを台帳で定める | value_vocabulary は値の一覧と持ち主だけで、値ごとの水準（acr の値 → 保証の水準）を書く列が無い（スキーマの変更。#104 などで扱う）。q-auth-strength は pending の問いで answers から参照できない | 列が無い（スキーマの変更。版を上げる） |
| p02-delegation-client.R5 | core | sub だけを見ず、エージェントや別サービス経由の操作を act で本人の操作と区別する | エージェント・別サービス経由の操作を act で表しているかを見る規則（案 L55）。L13 は q-actor を「要る」とした設計で仕組みがあるかだけを見て、要るかどうかは書き手の回答 | エージェント・委任を表す規則が無い（案 L55 など） |
| p02-delegation-client.R6 | core | アクセストークンに client_id を入れ、azp（ID トークンの発行先）と区別して扱う | 台帳 v1 の見直しで戻したまま。L27 は typ: at+jwt の種別だけで client_id を求め、却下の記録で逸脱を許す。記入例 A は client_id を却下している。azp と区別しているかは not_meaning の自由記述 | 列はあるが、値を見る規則が無い（既存の規則の拡張で足りる） |
| p02-keys-events-identity-assurance.R4 | core | 確認済みの属性は verified_claims で運び、未確認の属性と混同させない | verification_method は自由記述で、確認済みの属性を verified_claims で運んでいるか、未確認の属性と同じ名前にしていないかを規則が読まない | 実際の失敗の形が、規則の読まない自由記述にある |
| p02-keys-events-identity-assurance.R5 | core | email_verified を本人確認済みの意味で使わない | email_verified を usage: authz・identifier（本人確認の意味）で使う行を warn にする規則。not_meaning は自由記述で規則が読まない | 新しい規則が要る（列はある） |
| p02-keys-events-identity-assurance.R6 | core | cnf に入れる鍵は 1 つだけにする | cnf の行が確認の方法（jkt か x5t#S256）を 1 つだけ持つかを見る規則。sender_constraint は値を 1 つ選ぶだけで、cnf の中の鍵の数は表さない | 新しい規則が要る（列はある） |
| p02-keys-events-identity-assurance.R7 | core | イベントトークン（SET）には exp を入れない（推奨。入れるなら理由を書く） | SET（kind の security_event_token）の required_claims・台帳に exp があり、理由（rationale）が無ければ warn にする規則 | 新しい規則が要る（列はある） |
| p02-check-before-creating.R4 | core | 探した場所と、使わなかった理由を書き残す | prior_art_search は任意の列で、計画の項目の R1 は必須にしていない（R1 に req: を書けない）。組織の名前空間の採用の行に prior_art_search を R1（か L72）で求める変更が要る | 任意の列を、条件つきで求める規則が無い |
| p03-entra-scp-roles-groups.R1 | core | 上限で消えうるクレーム（groups など）が無いことを「所属なし」と読まない | 台帳 v1 の見直しで戻したまま。上限で消えうるクレーム（overflow_strategy・IdP の超過）を「所属なし」と読まないかの規則（案 L33）が無い | 新しい規則が要る（列はある） |
| p03-keycloak-aud-lightweight.R3 | core | 組織の所属は確かな情報源から付ける（メールのドメインの一致だけで付けない） | 台帳 v1 の見直しで戻したまま。verification_method は自由記述で、メールのドメインで所属を付けていないかを規則が読まない | 実際の失敗の形が、規則の読まない自由記述にある |
| p03-custom-claim-injection.R3 | core | IdP の独自クレームの上限（合計バイト・件数）を、クレームのサイズの予算に入れる | IdP の独自クレームの上限（合計バイト・件数）を R8 の入力に持たない。path_limits.yaml は HTTP の経路の上限だけ。IdP ごとの上限の一覧（一次資料つき）と、R8 での比較が要る | 新しい規則が要る（列はある） |
| p04-namespace.R4 | full | ネストを扱えない IdP 向けに、同じ内容のフラットな名前も台帳に定義する | 台帳 v1 の見直しで戻したまま。flat_alias は任意で、ネストを扱えない IdP（・受け手のツール）があるときに求める規則が無い | 任意の列を、条件つきで求める規則が無い |
| p04-namespace-object-example.R2 | full | ネストできない IdP 向けに、同じ内容のフラットな名前も台帳に定義する | 同上（p04-namespace.R4） | 任意の列を、条件つきで求める規則が無い |
| p04-design-checklist.R3 | core | 「名前」：自社の名前空間か、予約名と照合したかを答える | lint:L34（予約名との照合）が無い | 提案の lint（L24〜L61）がまだ無い |
| p04-design-checklist.R5 | core | 「型」：型は 1 つか、ID は文字列かを答える | lint:L24（ID を文字列にしているか）が無い | 提案の lint（L24〜L61）がまだ無い |
| p04-design-checklist.R6 | core | 「形」：複数値は配列か、連結・文字列化していないかを答える | lint:L36（連結・文字列化した複数値）が無い | 提案の lint（L24〜L61）がまだ無い |
| p05-one-request-carries.R1 | core | 誰の権限で（sub）と誰が実行しているか（act・req_wl・mTLS の相手）を、別々のクレーム・チャネルで運び、1 つに混ぜない | L12 は not_this の問いに同じクレームで答える宣言を error にするが、エージェントの ID を sub に入れる（なりすまし）形は見ない（案 L55）。記入例 B の p10-agent-identity.R3 と同じ妨げ | エージェント・委任を表す規則が無い（案 L55 など） |
| p05-one-request-carries.R6 | core | 今の代理者は最も外側の act だけで判断し、入れ子の内側の act（過去の代理者）をアクセス制御に使わない（RFC 8693 §4.1） | 入れ子の act を認可に使う、実際に起きる形（enforced_at の check・ホップの checks の文）を読む規則（案 N24、担当 #68）。PR #101 の点検で戻した 5 件と同じ妨げ | 実際の失敗の形が、規則の読まない自由記述にある |
| p05-one-request-carries.R7 | core | Txn-Token の req_wl（求めたワークロード）を直接の通信相手とみなさない。直接の相手は mTLS（SPIFFE など）で確かめる | req_wl を直接の相手として照合する形は、enforced_at・ホップの checks の文に書かれ、規則が読まない（p06-validation-split.R3 と同じ）。L12 は req_wl の行で q-peer に答える宣言だけを見る | 実際の失敗の形が、規則の読まない自由記述にある |
| p05-coarse-fine-layers.R2 | core | authorization_details は宛先に合わせて絞って入れる（RFC 9396 §9.1） | L16 は交換・作り直しのホップで上流の部分集合かを見るだけで、宛先が使わない type を載せていないかは見ない（最初のトークンに全部の type を載せて、そのまま渡せば出ない）。type ごとに読む受け手（consumers）を持ち、ホップの to と照合する規則が要る | 新しい規則が要る（列はある） |
| p05-role-explosion.R4 | core | 上限に近い件数の一覧を、集約の兆候として見直す | typical_items を読む規則が無い。typical_items が max_items に近い（例：8 割以上）行を、集約の兆候として warn にする | 新しい規則が要る（列はある） |
| p05-system-privileges.R6 | core | 非人間の ID には、狭いスコープの短命なトークンを使う（IR 8587 §5.3.1.6） | 非人間の主体（client_credentials・ワークロード）の種別に、寿命の上限と狭い scope を求める規則が無い（L23 の上限は種類ごとで、主体の種類で分けない。scope の広さは案 L57） | 新しい規則が要る（列はある） |
| p05-multitenancy.R5 | core | 署名鍵をテナント単位にスコープするかを決める（共有の発行者は他のテナントのトークンも通しうる） | signing_key_scope は任意で、L9 はマルチテナントの設計でも求めない。計画のテンプレートの項目（M_multitenancy の 1.）は署名鍵のスコープを問わない（問うのは M_token_validation の 8.） | 任意の列を、条件つきで求める規則が無い |
| p05-confused-deputy.R1 | core | 委任の連鎖は act のネストで記録して見せる | 委任の連鎖を act のネストで記録しているか（交換し直すときに前の act を内側に残すか）を見る規則が無い。E-token-exchange（L62）は act・may_act の行の有無だけを見る | エージェント・委任を表す規則が無い（案 L55 など） |
| p06-edge-exchange.R2 | core | 内部トークンには、正規化した主体 ID・認証レベル・内部の aud を入れ、サービスは内部の形だけを読む | 台帳 v1 の見直しで戻したまま。内部トークンの中身（正規化した主体 ID・認証レベル・内部の aud）と、サービスが内部の形だけを読むことを見る規則が無い | 新しい規則が要る（列はある） |
| p06-transaction-tokens.R4 | core | Txn-Token の必須クレーム（txn・sub・scope・req_wl・aud）を token_types に宣言し、必須の欠落は拒否する。推奨（tctx・rctx）は宣言するだけで、無くても拒否しない | txn_token の種別の required_claims に txn・sub・scope・req_wl・aud があり、tctx・rctx が無いことを見る規則が無い（L27 は exp・aud・iss だけ）。記入例 B は満たしている | 列はあるが、値を見る規則が無い（既存の規則の拡張で足りる） |
| p06-access-context.R2 | core | アクセス元の値をトークンに入れるなら、認証時の値と分かる名前にし、意味しないことを書く | 台帳 v1 の見直しで戻したまま。アクセス元の値の名前の規則（認証時の値と分かる名前）を見る規則が無い。name の description に書いただけ | 新しい規則が要る（列はある） |
| p06-header-forwarding.R6 | core | 配列などをヘッダーに写すときの符号化（JSON→base64 など）を受け手と揃える | forwarded_headers の encoding は任意の自由記述で、配列を写すときに求める規則が無い。計画の試験はファイル全体（test:consumer_contract）を指し、ヘッダーの符号化の試験も無い | 任意の列を、条件つきで求める規則が無い |
| p06-return-results.R3 | core | JARM の応答では iss・aud・exp を必須とし、寿命を 10 分以内にする | JARM の応答の種別に iss・aud・exp の必須と寿命 600 秒以内を求める規則が無い | 新しい規則が要る（列はある） |
| p06-flow-browser-to-db.R3 | core | アクセストークンの宛先を resource（RFC 8707）で API に限る | 台帳 v1 の見直しで戻したまま。L56 は aud が 2 つ以上を warn にするが、resource（RFC 8707）で要求するかは台帳に列が無い（案 N29。スキーマの変更） | 列が無い（スキーマの変更。版を上げる） |
| p06-flow-partner-events.R7 | core | 失効を SSF・CAEP の SET で受け、txn で同じ原因のものを相関する | 台帳 v1 の見直しで戻したまま。revocation.method: ssf_caep は書けるが、txn で同じ原因を相関することを表す列が無い（スキーマの変更） | 列が無い（スキーマの変更。版を上げる） |
| p08-rotation.R2 | core | クライアントの種類（公開／機密／FAPI 対象）を宣言し、FAPI 対象の機密クライアントは送信者制約付きでローテーションしない | 台帳 v1 の見直しで戻したまま。L62 の E-fapi-no-rotation は client_type: fapi で RT をローテーションしないことだけを見て、RT が送信者制約付きかは見ない（fapi で sender_constraint: none でも出ない） | 列はあるが、値を見る規則が無い（既存の規則の拡張で足りる） |
| p08-rotation.R8 | core | FAPI の機密クライアントで RT のローテーションを既定にしない場合でも、クライアントはローテーションに対応できるように作る | クライアントがローテーションに対応できるかは、台帳で表せないクライアントの実装の性質。試験（クライアントの側の RT の置き換え）が要る | 実行時の性質で、試験が要る |
| p08-revocation-propagation.R3 | full | イントロスペクションの応答のキャッシュを、応答の exp を超えて使わない | 台帳 v1 の見直しで戻したまま。応答の exp との比較は実行時の性質で、introspection_cache_ttl の宣言では確かめられない。試験が要る | 実行時の性質で、試験が要る |
| p08-logout.R3 | full | Front-Channel Logout だけに頼らない（サードパーティのコンテンツを遮るブラウザでは届かない） | revocation の手段が front_channel_logout だけの種別を warn にする規則が無い | 新しい規則が要る（列はある） |
| p08-copies-outlive-token.R1 | full | 長い接続（WebSocket など）では、開いたときの exp を覚え、期限で切るか再認証させる（筆者の推奨） | lint:L49（接続の寿命とトークンの exp）が無い | 提案の lint（L24〜L61）がまだ無い |
| p08-copies-outlive-token.R2 | full | 認可の判断のキャッシュの寿命は、トークンの残りと剥奪の遅れの許容の短いほうにし、キーに主体・テナント・対象・操作・ポリシーの版を入れる（筆者の推奨） | introspection_cache_ttl はイントロスペクションの応答のキャッシュで、認可の判断のキャッシュ（寿命とキー）を表す列が無い（スキーマの変更） | 列が無い（スキーマの変更。版を上げる） |
| p08-copies-outlive-token.R3 | full | 分析基盤にはトークンを複製せず、台帳で許した派生値を仮名化した ID で移し、取り込みの時刻と元の削除の伝達を持たせる（筆者の推奨） | lint:L51 が無い。分析基盤への派生値・仮名化の ID・削除の伝達を表す列も無い | 提案の lint（L24〜L61）がまだ無い |
| p09-logs-traces.R2 | full | 記録するヘッダー・要素を許可リストで決める（全ヘッダーの記録をしない） | lint:L45（ログの許可リスト）が無い | 提案の lint（L24〜L61）がまだ無い |
| p10-four-questions.R1 | core | 利用者は iss と sub の組で表す（Entra は tid＋oid） | 利用者を iss と sub の組で表しているか（識別子の照合に iss を含めるか）を見る規則が無い。計画の q-iss は pending の問いで answers から参照できない | 新しい規則が要る（列はある） |
| p10-four-questions.R2 | core | エージェント・クライアントは client_id・azp・act.sub・req_wl で表し、現在のアクターは最も外側の act とする | 現在のアクターを最も外側の act とする部分は、入れ子の act の文の検査（案 N24）が要る（p05-one-request-carries.R6 と同じ） | 実際の失敗の形が、規則の読まない自由記述にある |
| p10-four-questions.R3 | core | 承認の内容は scope・authorization_details・acr・amr・auth_time で表し、宛先ごとに絞って入れる | 「宛先ごとに絞って入れる」は p05-coarse-fine-layers.R2 と同じ妨げ（L16 は上流との比較だけ） | 新しい規則が要る（列はある） |
| p10-per-tool-scopes.R4 | full | トークンはタスク単位で作り直し、ホップごとに交換して aud を 1 つにする | L56 は aud が 1 つかを見るが、タスク単位で作り直すことは見ない（案 L58） | 提案の lint（L24〜L61）がまだ無い |
| p10-human-approval-evidence.R2 | core | 承認内容を authorization_details に入れ、宛先ごとに絞って載せる | 「宛先ごとに絞って載せる」は p05-coarse-fine-layers.R2 と同じ妨げ | 新しい規則が要る（列はある） |
| p10-delegation-chain-depth.R1 | full | 委任の連鎖の深さの上限を組織の規則として決め、宣言する | lint:L59（max_delegation_depth が無い・超える）が無い | 提案の lint（L24〜L61）がまだ無い |
| p11-why-govern.R2 | full | 上限の超過や予約名との衝突で黙って欠落・置換されるクレームを把握し、欠落を「所属 0 件」と読まない | lint:L33・L34 が無い | 提案の lint（L24〜L61）がまだ無い |
| p11-reserved-names.R3 | core | 名前空間の下の名前は台帳への登録で割り当てる | 名前空間の下の名前が台帳に登録されているかを見る規則が無い（案 L61）。L1b は台帳の行の名前空間を見るだけ。Keycloak だけは drift の D1 が、設定が出すのに台帳に無いクレームを検出する（DRIFT.md。lint の種類の成果物ではない） | 新しい規則が要る（列はある） |
| p11-ownership.R2 | core | クレームの持ち主は、意味・値・鮮度に責任を持つ権威ある情報源の部門とする | 台帳 v1 の見直しで戻したまま。owner と source_system の関係（持ち主が権威ある情報源の部門か）を見る規則が無い（自由記述どうし） | 実際の失敗の形が、規則の読まない自由記述にある |
| p11-ownership.R3 | core | 発行の設定を変えられるのは発行者の運用者だけにする | deferred:codeowners（発行の設定の CODEOWNERS）は解決の手段が無い。着手するなら ci か具体の成果物に付け替える | 解決の手段の無い成果物（deferred） |

## 足りないもののまとめ

未着手の 66 件（独立点検で戻した 7 件を含む）を、足りないものの種類で分けました（1 件は 1 つの分類だけに入れた）。

| 分類 | 件数 | 担当の候補 | 要件 |
| --- | --- | --- | --- |
| 提案の lint（L24〜L61）がまだ無い | 9 | #6 | p04-design-checklist.R3、p04-design-checklist.R5、p04-design-checklist.R6、p08-copies-outlive-token.R1、p08-copies-outlive-token.R3、p09-logs-traces.R2、p10-per-tool-scopes.R4、p10-delegation-chain-depth.R1、p11-why-govern.R2 |
| 列はあるが、値を見る規則が無い（既存の規則の拡張で足りる） | 7 | #6 | p01-key-rotation-jwks.R3、p01-key-rotation-jwks.R4、p01-id-token-vs-access-token.R3、p02-registered-claims.R6、p02-delegation-client.R6、p06-transaction-tokens.R4、p08-rotation.R2 |
| 任意の列を、条件つきで求める規則が無い | 12 | #6・#3 | p02-check-before-creating.R4、p04-namespace.R4、p04-namespace-object-example.R2、p05-multitenancy.R5、p06-header-forwarding.R6、（独立点検で戻した）p04-design-checklist.R2、p04-design-checklist.R4、p04-design-checklist.R7、p04-design-checklist.R8、p04-design-checklist.R10、p05-coarse-fine-layers.R4、p09-pairwise-identifiers.R1 |
| 新しい規則が要る（列はある） | 22 | #6 | p01-client-made-jwts.R1、p01-client-made-jwts.R4、p02-name-categories.R3、p02-user-identifier.R3、p02-user-identifier.R5、p02-scope.R4、p02-keys-events-identity-assurance.R5、p02-keys-events-identity-assurance.R6、p02-keys-events-identity-assurance.R7、p03-entra-scp-roles-groups.R1、p03-custom-claim-injection.R3、p05-coarse-fine-layers.R2、p05-role-explosion.R4、p05-system-privileges.R6、p06-edge-exchange.R2、p06-access-context.R2、p06-return-results.R3、p08-logout.R3、p10-four-questions.R1、p10-four-questions.R3、p10-human-approval-evidence.R2、p11-reserved-names.R3 |
| エージェント・委任を表す規則が無い（案 L55 など） | 3 | #18 | p02-delegation-client.R5、p05-one-request-carries.R1、p05-confused-deputy.R1 |
| 実際の失敗の形が、規則の読まない自由記述にある | 6 | #6・#68 | p02-keys-events-identity-assurance.R4、p03-keycloak-aud-lightweight.R3、p05-one-request-carries.R6、p05-one-request-carries.R7、p10-four-questions.R2、p11-ownership.R2 |
| 列が無い（スキーマの変更。版を上げる） | 4 | #3（#104 など） | p02-auth-strength-session.R1、p06-flow-browser-to-db.R3、p06-flow-partner-events.R7、p08-copies-outlive-token.R2 |
| 実行時の性質で、試験が要る | 2 | #8 | p08-rotation.R8、p08-revocation-propagation.R3 |
| 解決の手段の無い成果物（deferred） | 1 | — | p11-ownership.R3 |

### 優先するなら

- **既存の規則の値の検査（7 件）**は小さい。L17 で `unknown_kid`・`key_rotation` の値を見る（p01-key-rotation-jwks.R3・R4）、AT の typ が at+jwt でなければ warn（p01-id-token-vs-access-token.R3）、L27 の RFC 9068 の検査を typ が JWT の AT にも広げる（p02-registered-claims.R6・p02-delegation-client.R6。記入例 A の client_id の却下を見直す判断が要る）、txn_token の required_claims の 5 つ（p06-transaction-tokens.R4。記入例 B は満たす）、`client_type: fapi` で RT に送信者制約が無いこと（p08-rotation.R2。`issuance_effects.yaml` の E-fapi-no-rotation に足す）
- **提案の lint（9 件）**：L34・L24・L36 で設計のチェックリストの残り 3 件、L45・L49・L51・L58・L59・L33 で 6 件
- **自由記述（6 件）**は、入れ子の act の文（案 N24、#68）と、req_wl の文（p05-one-request-carries.R7）が中心。記入例 B の H15 の直しとレビューのし直しを含む（`trace-18-19-8.md` の「点検の後の直し」）
- **スキーマの変更（4 件）**：acr の値ごとの水準（`value_vocabulary`）、`resource` の要求（案 N29）、SSF・CAEP の txn の相関、認可の判断のキャッシュ。版を上げる変更として別の issue で扱う

### 小さく安全に足せなかったもの

README の文や表の行を足すだけで満たせる要件は無かった（この PR の README の直しは、今の状態に合わせた記述の訂正）。未着手の 59 件は、どれも規則・列・試験のどれかが要る。規則を足すと記入例 A・B と較正の設計書の結果が変わりうるので、誤検出の確かめを含む #6・#18 の PR で扱う。

## 判断が分かれうるもの

独立点検で見てほしい点です。

- **任意の列の「宣言」**：p04-design-checklist の R2・R4・R7・R8、p05-coarse-fine-layers.R4、p09-pairwise-identifiers.R1 は、答えを残す列が任意で、書かなくても検査は通る。台帳 v1 の見直しの「宣言（任意）」と同じ扱いで実装済みにし、note に限界を書いた。甘いと見るなら、まとめて未着手に戻す
- **p01-client-made-jwts.R3**：L17 は目録の種別どうしの typ の重なりを見る。試験 typ-wrong は API の側だけで、AS が assertion・Request Object・DPoP proof を互いに受け入れないかは IdP の製品の挙動で試験していない
- **p01-jwt-structure.R1**：alg・typ・鍵の取得元は列と規則と試験がある。kid を事前に取得した鍵の一覧の中だけで探すかは、テンプレートの問いだけ
- **p01-self-contained-vs-reference.R3**：「重要な操作」を書き手が `volatility` を短くして表すことに頼る。長く書けば L5 は出ない
- **p06-grant-types.R1**：台帳 v1 の見直しで「L62 が無い」として戻した要件。L62 ができ、`grants` の列挙に implicit・password が無いので実装済みにした。L62 は warn
- **p01-id-token-vs-access-token.R3**：記入例 A は at+jwt だが、規則は at+jwt を求めない（区別だけを求める）ので未着手にした。区別が目的と読むなら実装済みにできる

## 確かめたこと

- `python tools/trace_check.py`・`--tier core`：OK
- `python tools/template_check.py`・`review_check.py`・`review_triage.py --check`・`calibration_check.py check`・`catalog_check.py`・`check_slide_refs.py templates`：OK
- `python tools/claim_lint templates/examples/scenario-a`・`scenario-b`：error 0（規則は変えていないので、指摘は変わらない）
- `python tools/build_claims_viewer.py`：スキーマ・RULES.md・README を取り込むので作り直した（build id と取り込んだ文だけが変わる）。`--check`：OK
- pytest：`test_trace_check.py`・`test_registry_v1.py`・`test_template_check.py`・`test_catalog_check.py`・`test_build_claims_viewer.py`・`test_review_check.py`・`test_runtime.py` の 293 件が通過。`test_claim_lint_multi_idp.py`・`test_claim_lint_semantic.py` は 500 秒の上限で約 7 割（170 件）まで進み、失敗は 0 件（最後までは流していない。規則のコードは変えていない）
