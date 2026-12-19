# claim_lint の規則

設計書の台帳（`claims.yaml`）・トークン目録（`token_types.yaml`）・カタログへの回答（`catalog_answers.yaml`）を検査する規則です。#16（縦の一本）で R1・R2・R8 とスライドの参照の解決を作り、#17 で網羅の規則（R2 の強化・R3・R3b・R4・R6・R9・R10。`tools/claim_lint/coverage.py`）を足しました。#6 で意味の規則（L1a〜L73 の一部と L10。`tools/claim_lint/semantic.py`・`diff.py`）を足しました。下の「意味の規則」の節にあります。#18 で目的と仕組みの宣言の整合の規則（L11〜L14。`tools/claim_lint/purpose.py`）を足しました。下の「目的と仕組みの規則」の節にあります。#58 で、複数の IdP と入口での作り直しを検査できるように R2・R3・R3b・REF・L1b・L2・L7・L16・L17・L27・L62 を広げ、L74 を足しました。下の「複数の IdP と作り直しのホップ（#58）」の節に、足した部分と重大度と測った値があります。

```
python tools/claim_lint templates/examples/scenario-a                 # 人向けの表
python tools/claim_lint templates/examples/scenario-a --format json   # 機械向けの JSON
python tools/claim_lint <設計書のディレクトリ> --profile lite         # Lite：R2・R4 を warn に下げる（R6 はもとから warn）
python tools/claim_lint diff --base origin/main <設計書のディレクトリ>  # L10：前の版と比べて互換性を壊す変更
```

IdP の実際の設定と台帳のずれ（`claim_lint import keycloak`・`claim_lint drift`、規則 D0〜D15。#30、D15 は core-6 の 2 回目）は、台帳の中の宣言どうしではなく設定の書き出しとの比較なので、`DRIFT.md` に分けて書きました。

error が 1 件でもあれば終了コード 1 です。error の規則は抑止できません（`templates/CONTRIBUTING.md` の 2.）。

| ID | 内容 | 重大度（Full／Lite） | 根拠 |
| --- | --- | --- | --- |
| SCHEMA | `templates/registry/claims.schema.json`・`token_types.schema.json`・`hops.schema.json`（台帳 v1、template_version 0.3.0。0.2.0 で書いた設計書もそのまま通る）の検証（JSON Schema 2020-12）。YAML の日付は文字列として読む。同じキーを 2 回書くと失敗する（LOAD） | error | #3 |
| LOAD | ファイルが読めるか。`claims.yaml`・`token_types.yaml`・`catalog_answers.yaml` が無い、YAML として読めない、同じキーが 2 回ある、は error。`hops.yaml` が無い・中身が空（コメントだけ、`{}`）のときは、Lite では info（ホップを書かない Lite の設計は置かない）、Full では warn（Full では経路のホップを書く。無いと、ホップを読む規則 L8・L15・L16・L21・L23・L43・L67 が何も見ない。PR #69 の点検で足した。新しい指摘なので warn から） | error／error（`hops.yaml` が無い・空：warn／info） | #3、#60 |
| TODO | スキーマが求める欄が、まだ書かれていない（値が null・空白だけの文字列・空の配列・空のオブジェクト）。`tools/new_design.py` が作る空の設計書の空欄がこれに当たる。1 欄に 1 件だけ出し、同じ欄の SCHEMA は出さない（#60）。書いた値の形が違うときは SCHEMA。重大度は SCHEMA と同じ error で、引き下げていない。`hops: []` は「ホップを書くか、`hops.yaml` を置かない」、`namespaces: []` は「キーを書かない」と直し方を添える。台帳 0.3.0 の任意の列（`idp_defined`・`kind_discriminator`・`audience_claim`・`exceptions`・`upstream`・`added_claims`・`aud_mapping`。#58）を空で書いたときも TODO になり、空の列は宣言として数えない（その列が答えるはずだった L1b・L17・L27・L16 の error は残る） | error | #60、research/template-design/pilot.md の 7. |
| R1 | 必須の列が空でない。下の「R1 の必須の列」。スライド 134 の 12 項目を載せる行の必須の列にし、欠ければ検出する（req:p11-registry-fields.R13）。対応表の要件：req:p00-claims-are-contracts.R4 req:p00-why-hard.R3 req:p02-check-before-creating.R2 req:p12-review-viewpoints.R3 | error／error | slide:p11-registry-fields、#3 <!-- req:p08-token-types-lifetimes.R1 --> |
| R2 | カタログ（`templates/catalog/`）の全イベントに「該当」か「対象外」の回答がある（線引きは「この設計で起こりうるか」。`templates/registry/README.md` の 13.1。#64）。「対象外」には `assumption`（起きない前提）と `breaks_when`（崩れる条件）があり、どちらも `tools/catalog_check.py` の種の項目と同じ中身の検査（10 字以上、同じ文字の繰り返しでない、イベントの ID・名前そのものでない）と、仮の値（TODO・TBD・xxx・未定など）でないことの検査を通り、互いに同じでない。「該当」には関係するトークン種別か説明がある。回答の `token_types` は、トークン目録（`token_types.yaml`）の ID でなければならない（目録にない ID は、どちらのプロファイルでも error）。Lite だけ、下の「Lite の既定の回答の引き継ぎ」を使える（IdP が複数の設計書では使えない。#58）。カタログにない ID への回答と、同じイベントへの 2 つの回答は、どちらのプロファイルでも error。マイナーの版で末尾に足したイベント（カタログの行の `asked_from`。値は、その行を足した**台帳の版**（`templates/registry/*.schema.json` の `template_version`。版はこの 1 つの軸だけを使う）。U29・U30 は 0.3.0。#63）は、台帳の今のマイナーの版が `asked_from` と同じ間だけ、回答が無いことを warn にし、次のマイナーの版から、ほかの行と同じ重大度（Full は error）にする（猶予はマイナーの版 1 つ。版の比較はコードで行う）。`asked_from` は、ファイルの `_added`（版の歴史）にその版で載る行にしか効かず（`tools/catalog_check.py` の ASKED が、今の版より後の値・載っていない行・既存の行への付け足しを error にする。claim_lint も載っていない行の `asked_from` を読まない）、既存の行の error を下げられない。回答を問わないのは、`tools/claim_lint/frozen_designs.yaml` に載る**凍結した記録**だけ（パスと `catalog_answers.yaml` の sha256 と記録の台帳の版。sha256 が合わなければ外さず、FROZEN の warn）。そのときは、問わなかったイベントを FROZEN の info で出す（設計書の生成の区間には入れない。記録した時の区間を保つため）。設計書のファイルの版のコメントは見ない（書き手が自分で外せないように）。答えた回答の中身の検査は、ほかの行と同じ。**理由が妥当かは機械では判定しない**（「対象外です対象外です。」のような文は通る）。妥当性は抜き取りの点検（#13）で見る | error／warn | `templates/CONTRIBUTING.md` の 2.「対象外の書き方」、report Q9 の R2、#4 の改訂（縮小 Lite）。10 字は筆者の提案（tracking #16） |
| R3 | 設計書の `idp` で、IdP の契機の一覧を確かめる。分類は `sources.md` の「契機の一覧を持つ IdP と、持たない IdP」による。**一覧あり・カタログの IdP**（Auth0：`auth0-protocol`・`auth0-trigger`・`auth0-grant`。Keycloak：トークン端点の grant の一覧 `keycloak-grant-types`（`OAuth2GrantType` の実装 10 個）と `keycloak-settings`）は、`seeds.yaml` で `idp: <IdP>` の一覧について、`catalog_check.closure()` の差集合（どの行にもひもづかず、対象外でもない項目）と件数の食い違いを error にする。Keycloak にはフックが呼ばれる契機の一覧はないが、grant の一覧は列挙できる（PR #33 の独立点検）。**一覧あり・カタログにない IdP**（Cognito。#21）は、設計書の `idp.trigger_list` に一覧の全項目と、ひもづくイベントか対象外（前提と崩れる条件）を書き、`idp.trigger_list_source`（url・verified_on）を付ける。**文書で未確認**（Entra・Okta：一覧があるかを文書で確かめていない。`unverified.md` の V07・V08）と、**一覧が存在しない**（設計書が `idp.enumerable: false` と宣言し、`idp.enumerable_source` に確かめた出どころを書いた IdP）は、R9 の `searched` に、その IdP の名前を含む具体的な出どころ（URL、ファイルのパス、15 字以上の文書の名前）を書く。2 つは別のメッセージを出す。一覧の有無が分からない IdP は `idp.enumerable` を宣言する。`idp` が無ければ error。**複数の IdP（#58）**：`idp` を対応の配列で書くと、IdP ごとに同じ検査をする（対象は `idp[<name>]`）。配列の要素に name が無い、同じ name が 2 回ある、`token_types` が配列でない・トークン目録にない ID を含む、`kind` が product・self_built でない、は error。IdP が 2 つ以上あるのに `token_types` の無い要素がある、採用した AT・ID トークンの種別がどの要素の `token_types` にも無い（R3b・L2・L27・L74・drift がその種別を見なくなる）、も error。AT の種別を 2 つ以上の IdP の `token_types` に書くと warn。種別を、出さない IdP の要素に付け替えた疑い（その IdP だけが持つ種別どうしで目録の `issuers` の `iss` が 1 つも重ならない、同じ `iss` を受け入れる種別が別の IdP の要素に分かれている、AT・ID トークンでない種別が IdP の種別と同じ `iss` を受け入れるのにどの要素にも無い）も warn。**組織が自分で作る発行者**（`kind: self_built`。製品でない STS・入口）：`trigger_list` に一覧の全項目と、ひもづくイベントか対象外を書き、`trigger_list_source` に、一覧を定める文書（`document`：パスか 15 字以上の名前。公開の URL があれば `url`）と日付（`verified_on`）を書く。URL は求めない。まだ無い発行者は `planned: true`。製品の IdP の名前に self_built は書けない（error）。名前が製品の名前を語として含む（`auth0-tenant` など。`-`・`_` で区切った語の一致で、`central-sts` は当たらない）と warn | error／error | #17、`templates/catalog/sources.md`、#58（パイロット #9 のシナリオ B の欠陥 5・シナリオ C の欠陥 D4） |
| R3b | 設計書の IdP の列（カタログの `idp.<IdP>`）で `hook_invoked: no` の発行イベントに「該当」と答え、その発行で独自クレームを運ぶ（クレームの `issue_events` にそのイベントがあるか、回答の `token_types` とクレームの `carried_in` が重なる）なら error。`unknown`・`conditional` は warn で、書き手が回答の `hook_checked` に確かめた方法を書けば info に下げる（`hook_checked` の中身が本当かは機械では確かめない）。発行イベントの「該当」に `token_types` が無ければ error（照合を外せないように。照合にはカタログの `tokens_issued` の種類に当たる目録の行を使う）。独自クレームは、名前空間の付いたクレームと、IANA の JWT Claims にない名前で `usage` が protocol でないもの（IdP 自身が書く Keycloak のペイロードの `typ` は数えない）。発行者が IdP でない行（`issuer` が gateway・tts など）と、IdP が起こさない行（`occurs: no`）は見ない。カタログの IdP でない IdP は照合できないので warn。IdP が複数（#58）なら、IdP ごとに、その IdP の `token_types` に載る独自クレームと、その種別を出す発行だけを照合する。`hook_checked` は、その IdP の名前を含む文か、IdP ごとの対応（`{auth0: "…"}`）で書く。名前空間なしの `idp_defined` の行（IdP 自身が書く名前）は独自クレームに数えない（名前空間つきの行は、`idp_defined` を書いても独自クレームのまま）。`kind: self_built` の発行者は見ない（発行者そのものがクレームを書くので、呼ばれないフックが無い）。この規則に結びつく要件 p03-cognito-pre-token-hook.R2（Cognito の V2_0 の M2M の検出がない）と p06-issuance-hook.R2（「失敗する発行」の欄がカタログにない）は、足りない部分があるので未着手のまま（PR #33 の独立点検） | error（no・token_types が無い）・warn（unknown・conditional）／同じ | slide:p03-cognito-pre-token-hook、slide:p06-issuance-hook、#2 の `hook_invoked` <!-- req:p12-review-viewpoints.R5 req:p03-custom-claim-injection.R4 --> |
| R4 | 設計書の `subject_states` に、カタログの行列（`subject_state_matrix.md`）の 9 状態 × 7 層の全セルがあり、結果が「発行・再計算・失効・影響なし」のどれかで、根拠（`basis`）が R2 と同じ中身の検査を通る（「影響なし」も根拠が要る）。**結果は、この設計の対策を入れた後の、実際に起きる結果を書く**（カタログの行列は対策の前の姿。行列と違う結果のセルは、`basis` にその結果にしている対策を台帳・目録・ホップの ID で書き、レビュアーがその対策の実在を確かめる。`templates/registry/README.md` の 13.2。#64）。機械は、結果が行列と違うことも、`basis` の対策の実在も見ない。使わない層は `unused_layers` に理由を書けば、その層のセルを省ける。ただし、その層の採用の行が `token_types` にあれば error。セッションの 2 つの層（どちらも `kind: session`）は `stored_at` で見分ける（`idp` なら IdP のセッション、それ以外は RP・BFF のセッション）。`stored_at` が無くて見分けられないときは warn。同じ根拠の文が多くのセルに並ぶことは検査しない（抜き取りの点検で見る）。**足した状態の猶予**（#104）：行列の状態は `seeds.yaml` の `subject-states` の項目で、マイナーの版で足した項目（ログアウト・委任の取り消し。台帳の版 0.3.0）は `asked_from` を持ち、一覧の `_added` に載る（`catalog_check.py` の ASKED）。台帳のマイナーの版が `asked_from` と同じ間は、その状態の回答が無いことを warn にとどめ、次のマイナーの版から error（R2 のイベントと同じ）。凍結した記録（`frozen_designs.yaml`）は、記録の版より後に足した状態を問わない（FROZEN の info に名前を出す） | error／warn | #17、#2 の行列、slide:p08-stale-claims |
| R6 | 主体の種類（利用者・ワークロード・システム。slide:p05-three-principals）× 発行イベント（「該当」と答えたもの）× 段階（カタログのそのイベントの `stage`）について、2 因子ずつの組（主体×イベント、主体×段階、イベント×段階）が、`pairwise.combinations` のどれかの組み合わせ（`note` つき）に一度は出る。主体の種類には「該当」か「対象外＋理由」を答える。数えるのは、この設計のトークンの主体（`sub`、委任なら `act`）として現れる種類で、部品があるだけでは数えない（入口が利用者の内部トークンを作り直すだけなら、入口はワークロードに数えない。`templates/registry/README.md` の 13.3。#64）。**pairwise を網羅の目標にするのは筆者の提案（author-proposal、tracking #17）** で、下の「R6 の証拠の状況」のとおり、拾える割合には幅がある（req:p05-three-principals.R3） | warn／warn | report の R6（NIST ACTS）、`research/template-design/notes/coverage_lifecycle.md` |
| R8 | トークン種別ごとの最悪のサイズと、経路の上限。下の「R8 の計算」。配列の max_items と overflow_strategy（切り詰めは書けない）を求め、超えたら「載せるか、問い合わせるか」へ誘導する（req:p02-roles-groups-entitlements.R4 req:p04-carry-or-query.R3 req:p04-size-budget.R1 req:p04-size-budget.R2 req:p06-edge-exchange.R3 req:p11-registry-fields.R7） | error／warn／info（Lite も同じ） | report Q9。しきい値は筆者の提案（tracking #16） <!-- req:p06-issuance-hook.R3 req:p09-do-not-carry.R5 req:p12-antipatterns-2.R1 req:p12-review-viewpoints.R6 --> | <!-- req:p11-pre-add-questions-2.R1 -->
| R9 | 設計書の `outside_enumeration`（「この列挙の外に契機はないか」）に、回答（`answer`）・回答者（`respondent`）・日付（`date`）・探した範囲（`searched`：見た資料・図）がある。回答が「なし」だけなら error。同じ意味の「ありませんでした」「見つかりませんでした」「特に見つからなかった」「None found」「N/A」と、その繰り返し・括弧の中の補足だけを足したもの（「なし（特になし）」）も「なし」とみなす（`coverage.py` の `NONE_WORDS`。列挙した語だけを落とす）。仮の値（TODO・TBD・xxx・未定など、同じ文字の繰り返し）は、回答・回答者・探した範囲のどれでも error。日付は実在の日で、実行した日の翌日より後でない。探した範囲の各項目は短すぎず、少なくとも 1 つは具体的な出どころ（URL、ファイルのパス、15 字以上の文書の名前）。見つかった契機（`found`）には扱い（`handled_as`）を書く | error／error | report の R9（Threat Modeling Manifesto の 4 つ目の問い）、#11 の約束の範囲 |
| R10 | 出どころ・上限の `review_by` が過ぎている：`seeds.yaml` の一覧、カタログの行（`issue_events`・`use_events`・`token_kinds`）、`path_limits.yaml`（`--limits` で渡したファイル）の上限、`token_types` の `size.path` にその場で宣言した上限（スキーマに `verified_on`・`review_by` を足した）。上限のファイルとその場の宣言で `review_by` が無い・日付でないときも warn（カタログの行と一覧は `catalog_check` の COLUMNS・SOURCES が守る）。ファイルごとに 1 件にまとめ、ID を並べる。範囲はカタログと上限だけで、設計書が自分で書く IdP の挙動（design.md の「Keycloak 26.3 からの既定」など）の確認日は見ない（req:p03-recent-changes.R1） | warn／warn | slide:p03-recent-changes、`sources.md`（見直しの期限は確かめた日の 90 日後。筆者の提案、tracking #17） |
| REF | ファイルの間の参照が実在する（#3 の台帳 v1 で追加）：台帳の `answers`・`does_not_answer` は `templates/registry/questions.yaml` の `questions` の ID（`pending` の問いはスライドに同じ文言がないので参照できない）、`paired_id`・`alt`（`C-` の行）・`namespaces[].namespace_version`・トークン目録の `tenant_binding.claim`・ホップの `custom_claims`・`forwarded_headers[].claim` は台帳の行、ホップの `token_type` はトークン目録、`upstream`（ID を 1 つか配列。#58）と `aud_mapping[].upstream` はホップ、`added_claims[].claim`・`from` は台帳の行。ホップの `id` は重複せず、`upstream` をたどって循環しない（自分自身を含む。配列ならどの枝でも）。`data_category_extensions` の `key` は `parent` の子（`parent` + `.` で始まる）。`hops.yaml` が無いときは info（交換・作り直しのホップがない設計では書かなくてよい） | error（`hops.yaml` が無いのは info） | #3。シナリオ A で誤検知 0 件（足した直後の指摘 0 件） |
| SLIDE | `refs` の `guide-slide` の ID と、入力のファイルの中の `slide:<id>` が、実在のスライドを指す（`tools/check_slide_refs.py` の解決を使う） | error | #15 |
| ACCEPT | **直さずに残す warn の理由**（#59）。`catalog_answers.yaml` の `accepted_warnings`（`[{rule, target, reason}]`。`rule`・`target` は claim_lint の出力の規則と対象をそのまま書く）に書いた理由を、当たる warn の内容の末尾に「（残す理由：…）」として付ける（JSON では `accepted_reason` も）。**warn は消えず、件数も重大度も変わらない**（表・JSON・render の 1. の表・エディタに理由ごと出る）。理由を書く場所はこの 1 か所だけ。次の行は、それ自体が ACCEPT の warn：今の warn のどれにも当たらない（規則が直った・行が変わった・ID の書き違い。古い理由が残り続けないように）、error に当たる（**error には理由を付けて残せない**。error の規則は抑止できない）、info に当たる、同じ warn に 2 行ある、`rule`・`target` が無い、`reason` が無いか 10 字未満（R2 と同じ長さ。理由は付けない） | warn | #59（パイロット #9 の指摘 B-R1 F08・C-R2 F23）、`templates/CONTRIBUTING.md` の 2. |

## 意味の規則（#6。`tools/claim_lint/semantic.py`・`diff.py`）

台帳・目録・ホップ・カタログへの回答の**宣言**どうしを突き合わせる規則です。受け手が宣言どおりに照合しているかは静的には分かりません。実際の照合は #8 の実行テストで確かめます。error にした規則も「宣言が矛盾していない」ことしか保証しません。

列の「シナリオ A」は、2026-11-23 に `templates/examples/scenario-a` で測った値です。**機会**は規則が調べた行の数（`--format json` の `checked`）、**足した直後**は規則を足した直後、記入例に手を入れる前の指摘の数、**誤検知**はそのうちの誤り、**後**は記入例に欄を足した後の指摘の数です。決め方は下の「意味の規則の重大度の決め方」。

| ID | 内容 | 重大度 | 根拠（版付き） | シナリオ A（機会／足した直後／誤検知／後） |
| --- | --- | --- | --- | --- |
| L1a | 名前空間なしの IANA 登録名（`tools/claim_lint/iana_jwt_claims.yaml`。IANA の claims.csv を 2026-11-23 に取得、163 件）に `registered_ref` がない、型か形が登録と違う（NumericDate は integer・number のどちらも可）。役割・グループ・資格に roles・groups・entitlements 以外の名前（`user_roles` など）を作る。登録どおりの使用（`roles` を string の配列で、`registered_ref` つき）は通る（req:p02-roles-groups-entitlements.R1）。**core-6 の部分（warn。新しい部分なので warn から入り、次の major 版で error にする。#73 の前例。`research/template-design/core-6-rules.md`）**：act の別名（actor・act_as・on_behalf_of・obo・delegator・impersonator など）と authorization_details の別名（authz_details・auth_details・rar・permission_details など）を作る（RFC 8693 §4.1、RFC 9396 §2） | error（core-6 の部分は warn） | RFC 7519 §4.1、IANA JSON Web Token Claims、RFC 9068 §7.2.1.1、RFC 7643 §4.1.2 | 19（採用・既定どおりの全行。登録名の検査はそのうち 14 行）／1（C-sid に registered_ref がない）／0／0 <!-- req:p12-review-viewpoints.R1 req:p03-confusing-differences.R2 req:p05-coarse-fine-layers.R4 req:p11-pre-add-questions-1.R3 --> <!-- req:p04-claim-names.R1 --> |
| L1b | 名前空間なしの未登録名（IdP が既定で出し、誰も読まない名前は info）。`namespaces` に宣言していない名前空間、URI でない名前空間。同じ名前の行が型か意味の違うまま複数ある。クレームが載る種別の `issuers` の `iss` が、クレームの `issuers`（`{tenant}` は 1 区画のワイルドカード）にない（req:p01-attack-patterns.R8 req:p02-name-categories.R1 req:p02-name-categories.R2 req:p03-auth0-namespace.R1 req:p04-claim-names.R2 req:p04-single-issuer.R5 req:p11-pre-add-questions-1.R4）。「閉じた範囲で使うなら理由を書く」私的名の逃げ道は設けていない（厳しい側）。**IdP が決めた名前（#58）**：`idp_defined: {idp}` の行は、(1) その IdP が `catalog_answers.yaml` の `idp` にあり、(2) 名前が `tools/claim_lint/idp_claims.yaml` のその IdP の一覧にあり（一次資料で確かめた名前だけ。URL と確かめた日つき）、(3) `carried_in` がその IdP の出す AT・ID トークンの種別だけで、(4) どのホップも別のトークンで運ばずヘッダーにも転記せず、(5) `consumers` のすべてが、その種別を入口のホップ（`kind: entry`）で受け取り、組織のトークンに作り直す入口（reissue・exchange のホップの `exchanger`）である（ID トークンに載る行では、その IdP のトークンを持つクライアントも可：ID トークンの `aud` の名前か、その IdP の AT を運ぶ**入口のホップ（`kind: entry`）**の `from`。IdP の AT を別のホップで受け取るサービスや、入口でないホップで AT を転送するサービスは、クライアントに数えない。PR #70 の再点検 3）、のすべてを満たすときだけ info にする。IdP のトークンを直接受け取って読むサービス（入口の無い設計の API）は、今までどおり error。1 つでも欠けると error のまま（どの条件を欠くかをメッセージに出す）。「同じ名前の行」の検査は、条件を満たす `idp_defined` の行では同じ IdP の中だけで行う（Entra の `scp` は文字列、Okta の `scp` は配列）。草案が定める名前は、`tools/claim_lint/draft_claims.yaml` に（草案の名前と版 → 名前と節）で固定したものだけを warn にする（組織の名前空間に移せないため。#4 のシナリオ B、Txn-Token の `req_wl`・`tctx`・`rctx`）。`registered_ref` がその版の草案の、その名前を定める節（`draft_claims.yaml` に記録した節と一致）を指し、`spec_version` に同じ版があり、`usage` が authz・identifier でないことが条件。架空の草案・草案に無い名前・認可に使う名前は error のまま（PR #44 の点検 B06 の 2 つの悪用の例をテストにした） | error | RFC 7519 §4.2・§4.3、slide:p02-name-categories | 19／0（info 1：Keycloak の `typ`）／0／0 <!-- req:p12-antipatterns-2.R4 req:p00-claims-are-contracts.R2 req:p02-roles-groups-entitlements.R5 req:p11-registry-fields.R1 --> <!-- req:p07-row-level-security.R1 --> |
| L2 | IdP が書き換えを許さないクレームを、`modifiers` かフック（`authoritative_writer` の writer に「フック」「hook」「Lambda」）で書く。一覧は `tools/claim_lint/idp_reserved.yaml`（出典 URL と確認日つき）。今は Cognito だけ（Pre token generation の「Claims and scopes reference」、2026-11-23 に確認）。一覧のない IdP は info（req:p03-cognito-pre-token-hook.R3）。IdP が複数（#58）なら IdP ごとに見て、その IdP の `token_types` に載るクレームだけを一覧と比べる。`kind: self_built` の発行者は見ない | warn | Amazon Cognito Developer Guide（Pre token generation Lambda trigger） | 0（Keycloak の一覧がない。info 1）／0／—／0 |
| L3 | `usage` が identifier・authz のクレームが、変わりうる名前（email・preferred_username・upn・name・username・cognito:username など）か、`identifier_properties` が stable: false・reassignable: true・id_scheme が email／phone／username か、`data_category` が user.contact.*（`id_scheme` と食い違えばそれも出す）。display は対象外（req:p02-user-identifier.R2 req:p03-entra-oid-tid.R2 req:p03-cognito-token-use.R4 req:p09-do-not-carry.R4）。**core-6 の部分（warn。新しい部分なので warn から入り、次の major 版で error にする。#73 の前例。`research/template-design/core-6-rules.md`）**：`usage: identifier` のクレームを外部の受け手（`recipients_external`）に渡すのに、アプリごとの値（`identifier_properties.pairwise: true` か `id_scheme: pairwise`）でない。**core-6 の 2 回目の部分（warn。`tools/claim_lint/pass2.py`。下の「core-6 の 2 回目」の節）**：`L3.match_key`：受け手が保存データを引くキー（`enforced_at[].key`）、テナントを決める値（ホップの `added_claims` の from）、テナントの束縛（`tenant_binding.claim`）が変わりうる値（メール・ユーザー名など）か台帳に無い | error（core-6 の部分は warn） | OpenID Connect Core 1.0 §5.7、slide:p04-immutable-identifiers | 7／0／0／0 <!-- req:p07-db-token-auth.R1 req:p12-antipatterns-1.R6 req:p04-design-checklist.R9 req:p11-pre-add-questions-1.R12 --> <!-- req:p06-flow-multitenant-saas.R6 --> <!-- req:p04-immutable-identifiers.R1 req:p06-flow-multitenant-saas.R1 --> |
| L4 | `authoritative_writer` の同じ段階に書き手が 2 つ以上。同じ書き手が書き手と `modifiers` の両方にいる。`modifiers` の追加・抑止・上書きの区別はスキーマが必須にしている（Cognito のフックが scope を追加・抑止する例は通る）（req:p06-stage-map.R2）。**core-6 の部分（warn。新しい部分なので warn から入り、次の major 版で error にする。#73 の前例。`research/template-design/core-6-rules.md`）**：作り直し・交換のホップ（`exchanger` のある reissue・exchange）の exchanger が、組織の発行者（`catalog_answers` の `idp` の名前、`kind: entry` のホップの行き先、そのホップの種別を出す IdP）でない。サービスが自分でトークンを作り直す・クレームを足す書き方を出す。`authoritative_writer` の writer は自由記述なので見ない。**core-6 の 2 回目の部分（warn。`tools/claim_lint/pass2.py`。下の「core-6 の 2 回目」の節）**：`L4.writer_ref`：組織のクレームの書き手（`authoritative_writer`・`modifiers` の `writer_ref`）が組織の発行者（IdP・交換の担い手・入口）でない。`writer_ref` が無ければ書くよう求める | error（core-6 の部分は warn） | slide:p06-stage-map、#3 | 19／0／0／0 <!-- req:p12-review-viewpoints.R4 req:p00-claims-are-contracts.R1 req:p04-design-checklist.R12 --> <!-- req:p06-flow-checklist.R1 req:p11-pre-add-questions-2.R3 --> <!-- req:p04-single-issuer.R2 --> <!-- req:p04-single-issuer.R1 req:p06-flow-multitenant-saas.R4 --> |
| L5 | `volatility`（値の元になる事実が変わってから反映までに許す秒数。定義は `templates/registry/README.md` の 3.1。`never` は元になる事実がトークンの寿命の間に変わりえない値として見ない。`0` は即時の反映が要る値で、寿命が 0 より長い種別では遅れ 0 の失効の手段が要る。`never` は #39 でスキーマに入った。スキーマに `never` が無い古い設計書では、0 を前の意味（変わらない）で読む）が、載る種別の受け入れの上限（`max_lifetime`＋`max_clock_skew`）より短いのに、その秒数以内に効く失効の手段がない。数えるのはトークン全体を終わらせる手段（introspection・status_list・ssf_caep・back_channel_logout・revocation_endpoint）と、`note` にそのクレームの ID（`C-…` を語として完全一致）を書いた db_lookup。`propagation_delay` が `volatility` を超える（`unbounded`〔上限なし。#104〕は、秒数の `volatility` をどれも超えるとして数える）。手段とクレームの結びつきは `note` の ID でしか表せない（限界）。**core-6 の部分（warn。新しい部分なので warn から入り、次の major 版で error にする。#73 の前例。`research/template-design/core-6-rules.md`）**：ログインのときだけ計算するクレーム（`recompute_trigger` に login があり、refresh・exchange・reissue・never が無い）を、同じ発行者（`issuer` が同じ）の RT で更新する AT に載せ、`volatility` が RT の `max_lifetime` より短く、その秒数以内の失効の手段（上と同じ数え方）も `introspection_cache_ttl` も無い | error（core-6 の部分は warn） | slide:p08-stale-claims、slide:p04-carry-or-query | 8／0／0／0 <!-- req:p04-token-is-snapshot.R2 req:p06-issuance-hook.R3 req:p06-access-context.R1 req:p12-antipatterns-2.R2 req:p00-claims-are-contracts.R5 req:p01-self-contained-vs-reference.R3 --> <!-- req:p01-self-contained-vs-reference.R2 req:p04-carry-or-query.R2 req:p05-authz-models.R3 req:p06-flow-checklist.R1 req:p08-stale-claims.R2 req:p11-pre-add-questions-1.R2 --> <!-- req:p08-refresh-reevaluation.R2 --> |
| L6 | 個人情報・要配慮個人情報のクレームが、`stored_at: browser` か `visible_to` に browser のある種別に載る。`log_policy: 記録しない` のクレームが、トークン全体を記録する種別（`log_policy: 記録する`）に載るか、`integrity_until` でログに写る。識別子（個人情報）を値のまま記録する（req:p09-logs-traces.R4）。「ログの出力設定に現れる」は、出力設定の入力がないので見ていない。**監査ログで利用者を記録し、後から引く書き方**（`iss`＋`sub` を鍵つきハッシュで仮名化して記録し、引くときも同じ鍵で計算した値で探す）は、下の「#59 で決めた書き方」の 2.。P4 の 8. はここを指す（#59）。**core-6 の部分（warn。新しい部分なので warn から入り、次の major 版で error にする。#73 の前例。`research/template-design/core-6-rules.md`）**：組織の名前空間（`namespace` のある行）に氏名・連絡先（名前が email・name・given_name・family_name・phone_number・address・birthdate など、または `data_category` が user.contact・user.name）を載せる。**core-6 の 2 回目の部分（warn。`tools/claim_lint/pass2.py`。下の「core-6 の 2 回目」の節）**：`L6.trace`：利用者に関わるクレームを `integrity_until` の `place: trace`（traceparent・tracestate・トレースの属性）に写す | error（core-6 の部分は warn） | slide:p09-logs-traces、slide:p06-flow-browser-to-db | 28／0／0／0 <!-- req:p06-flow-browser-to-db.R1 --> <!-- req:p04-namespace-object-example.R3 --> <!-- req:p06-audit-trail.R5 --> |
| L7 | 種別の `required_claims` にあるクレームの `on_missing` が拒否でない。required_claims の名前（名前空間は `namespace + name` の書き方も可）が台帳の行にない。**逆向き**（#16 の A08）：`on_missing: 拒否` のクレームが、その受け手が受ける JWT の種別（`aud` が受け手を含む）の `required_claims` にない。**#58 で足した部分（warn）**：`idp_defined` の行は、種別の `aud` に受け手がいなくても、ホップがその種別を受け手（入口）に届けていれば同じ検査をする（IdP の AT の aud は入口の後ろの API を指すため） | error（`idp_defined` の行の逆向きは warn） | RFC 7519 §4、RFC 9068 §4、slide:p04-reject-missing-required | 31／0／0／0 <!-- req:p12-review-viewpoints.R5 req:p12-review-viewpoints.R12 req:p01-validation-order.R8 req:p11-schema-contract-tests.R5 req:p04-design-checklist.R12 --> <!-- req:p03-absorb-idp-differences.R5 --> <!-- req:p04-reject-missing-required.R1 --> |
| L8 | ホップの `forwarded_headers` で `strip_inbound` が true でない。`integrity_until` で http_header に写すクレームに、同名のヘッダーを捨てる宣言がない（req:p00-why-hard.R6 req:p06-stage-map.R5 req:p12-antipatterns-2.R5）。**core-6 の 2 回目の部分（warn。`tools/claim_lint/pass2.py`。下の「core-6 の 2 回目」の節）**：`L8.issuer_down`：内部で作るトークン（internal_token・txn_token）に発行者が止まったときの経路（`on_issuer_unavailable`）が無い。縮退の経路（`fallback_hops`）がトークンを運ばず、利用者をヘッダーで運ぶ | warn | slide:p06-header-forwarding、OWASP Identity Propagation Cheat Sheet | 0（ヘッダーに写さない）／0／—／0 <!-- req:p12-review-viewpoints.R9 req:p11-pre-add-questions-2.R5 --> <!-- req:p06-header-forwarding.R1 req:p06-flow-checklist.R8 --> |
| L9 | マルチテナント（`tenant_binding` がある、`lite_criteria.multitenant` が Yes、`data_category` に system.operations.tenant）なのに、JWT の AT・内部・Txn-Token に `tenant_binding` がない。`by` の 5 つ（iss・aud・tid・org_id・claim）すべてを見る：claim・tid・org_id は束縛のクレーム（`tenant_binding.claim`、無ければ tid／org_id・organization の名前の行）を特定し、見つからなければ error。束縛に使うクレーム（と iss・aud）に、全受け手の `enforced_at` がない。束縛のクレームを iss（か aud）と照合する宣言（`against`）がない。データ層（`hops` の db_connection の宛先か `against: data_layer`）の照合がない。iss だけでテナントを分ける設計（`by: [iss]`）は通る（req:p02-tenant-org.R4）。IdP のテナント（Entra の `tid`）を固定するだけの単一テナントの設計は `tenant_binding` を書かない（下の「#59 で決めた書き方」の 5.。`lite_criteria.multitenant` が No なのに `tenant_binding` があれば、メッセージにその書き方を添える）。**core-6 の 2 回目の部分（warn。`tools/claim_lint/pass2.py`。下の「core-6 の 2 回目」の節）**：`L9.tenant_filter`：DB の接続のホップに行を絞るテナントの出どころ（`tenant_filter`）が無い。要求の引数で絞る、BYPASSRLS のロール、テナントの束縛でないクレーム、受け取らないトークン、Txn-Token を受けるのに AT で絞る | error | slide:p05-multitenancy、slide:p02-tenant-org | 1／1（C-tenant-id の iss との照合に `against` がない）／0／0 <!-- req:p05-multitenancy.R1 req:p05-multitenancy.R4 req:p10-delegation-chain-depth.R5 req:p12-review-viewpoints.R14 req:p01-attack-patterns.R3 req:p06-flow-multitenant-saas.R2 req:p12-antipatterns-1.R4 --> <!-- req:p05-multitenancy.R3 --> <!-- req:p00-incident-signature-valid.R2 --> <!-- req:p03-entra-oid-tid.R4 req:p06-flow-browser-to-db.R5 --> |
| L15 | 公開クライアント（`issuance_profile.client_type: public`）の RT に、ローテーション＋再利用の検知（`reuse_detection: yes`）も送信者制約もない。送信者制約のある種別に cnf の行がない。ただし**不透明な RT（`kind: refresh_token` で `format` が jwt でない）には cnf の行を求めない**（#59 で直した誤検知。不透明なトークンはクレームを持たず、RT は発行者にしか戻らないので、束縛の鍵・証明書は発行者が自分の記録で持つ。パイロット C の AGENT_RT。凍結した記録 C は記録した時の形で当てる）。cnf の受け手の `enforced_at` がない（req:p02-keys-events-identity-assurance.R2）。**core-6 の部分（warn。新しい部分なので warn から入り、次の major 版で error にする。#73 の前例。`research/template-design/core-6-rules.md`）**：公開クライアントの RT の `revocation` に、ログアウトで失効させる手段（rp_initiated_logout・back_channel_logout・front_channel_logout・revocation_endpoint・session_delete）が無い | warn（core-6 の部分は warn） | RFC 9700 §2.2.2・§4.14.2、RFC 9449 §4.3・§5、RFC 8705 §3.1・§4 | 0（機密クライアント・送信者制約なし）／0／—／0 <!-- req:p10-four-questions.R5 --> <!-- req:p08-rotation.R1 --> <!-- req:p08-decision-table.R2 --> |
| L16 | **下流ほど絞る**：`upstream` のあるホップで、独自クレーム（`custom_claims`）が上流にない（error。例外なし。上流のトークンに移す）。交換・作り直しのホップ（と、種別の変わるサービスのホップ）で、`aud`・`scope`・`authorization_details` の集合が上流の部分集合でない、または寿命が上流より長い（warn）。Txn-Token を改変せずに渡すホップ（同じ Txn-Token の種別のサービスのホップ）でも、`scope` が上流の部分集合かを見る（Txn-Token の scope は同じか狭い：draft-ietf-oauth-transaction-tokens-11 §13.6）。上流がセッション（トークンでない）のときは見ない。**例外は 2 つだけ**：(1) `kind: exchange` のホップで `aud_replacement: true` を宣言し、aud が 1 つで、ホップの行き先（`to` のサービス）と一致し、ワイルドカード・入口全体の宛先でなく、上流の aud に交換を求めるサービス（`from`）があり、`narrowing_exception.aud` に理由がある（10 字以上）とき、aud の置き換えを info にする（slide:p06-narrow-downstream の例：入口 → orders → inventory）。条件を 1 つでも欠くと error。作り直しのホップでは使えない。(2) Txn-Token のホップの寿命が上流より長いとき、`narrowing_exception`（文字列か `max_lifetime`。10 字以上）に理由があれば info（§6・§13.15。2026-11-23 に本文で確認）。scope・authorization_details と、Txn-Token でない交換の寿命には例外を設けない（`narrowing_exception` にそのキーを書くとスキーマの誤り）。落ちる例はケーススタディの実測（Keycloak 26.8 の交換で、元のトークンに無かった orders 宛てが出た。slide:p10-token-exchange-not-narrowing）と、PR #44 の再点検の 11 通り（`tools/tests/test_claim_lint_semantic.py` の L16 のシナリオ B の回帰テスト） **複数の上流と、作り直しで足す値（#58）**：`upstream` が配列なら、上流の 1 つずつと比べる。`added_claims` に書いた独自クレームは、(a) ホップが新しいトークンを作り（`kind` が reissue・exchange で `exchanger` がある）、(b) そのクレームが `custom_claims` にあり、(c) 台帳でそのホップの種別に載る行で、(d) `source: external_source` なら行に `source_system` があり、`source: upstream_claims` なら `from` の行がどれかの上流の `custom_claims` にある、のすべてを満たすときだけ「上流に無い」から除く（info に、足すクレームと出どころを出す）。条件を欠けば error。`upstream_claims` で、ある上流が `from` を 1 つも運ばなければ warn。`added_claims` の `external_source` で、権限のクレーム（roles・groups・entitlements・scope・scp・permissions）を足す、認可に使うクレーム（`usage: authz`）の `system` が台帳の行の `source_system` と合わない、は warn。作り直しのホップの `aud_mapping`（`{upstream, aud, via, value}`）は、`aud` がホップの行き先（`to`）と一致し、`value` がその上流の aud（`via: aud`）か scope（`via: scope`）にあるとき、その aud の値を「上流に無い」から除き、対応づけを info に出す。`aud_mapping` を作り直し以外のホップに書く、`upstream` に無いホップを指す、`added_claims`・`aud_mapping` を書いたのに `upstream` が無い、は warn。**core-6 の部分（warn。新しい部分なので warn から入り、次の major 版で error にする。#73 の前例。`research/template-design/core-6-rules.md`）**：(1) **宛先ごと**：`kind: service` のホップで、運ぶ種別の認可のクレーム（`usage: authz` の roles・groups・entitlements・authorization_details と、組織の独自クレーム。scope は除く）を、`consumers` に無いサービスに届ける。後のホップが交換・作り直し（subject_token として発行者に渡す）か、同じ種別を consumers に届けるなら出さない。Txn-Token の種別は信頼ドメイン全体が宛先なので見ない。(2) **寿命の隠れ**（#12 の D15、#68 の N27）：そのまま渡すホップ（作り直し・交換でない）の `max_lifetime` が、運ぶ種別の `max_lifetime` より短い。または、後のホップが同じ種別をそのまま運び、このホップより長い寿命を書く（トークンは下流で長くならない）。作り直し・交換のホップは、種別の上限より短い寿命で出せるので、前者は見ない。(3) **upstream の無いホップ**：利用者のトークン（access_token・internal_token・txn_token の種別）を受けたサービスが、upstream を書かずに別の種別かトークンなしで下流を呼ぶ（#12 の B11・D12、T6-G）。入口と `idp` の発行者が自分で呼ぶホップは見ない。**core-6 の 2 回目の部分（warn。`tools/claim_lint/pass2.py`。下の「core-6 の 2 回目」の節）**：`L16.ad_receivers`：authorization_details の type が 2 つ以上なのに type ごとの受け手（`value_vocabulary.consumers_by_value`）が無い。ホップの `authorization_details` に、受け手が読まない type がある | error（独自クレームの部分と、`added_claims` の条件）／warn（交換・作り直しのホップで aud・scope・authorization_details・寿命が上流を超える部分と、#58 で足した `from`・`aud_mapping` の部分。シナリオ A に該当のホップがなく、機会 0）（core-6 の部分は warn） | author-proposal（slide:p06-narrow-downstream の組織規則、tracking #6）。scope は draft-ietf-oauth-transaction-tokens-11 §13.6（発行の scope は元のトークンと同じか狭い）・§13.15（置き換え）・RFC 8693 §5 | 独自クレームの部分 1（H3。H2 は上流がセッションなので見ない）、広げる部分 0（`checked` の `L16.widen`）／0／0／0。発行されたトークンで同じことを確かめる実行版は `test:negative_tests#exchange-narrowing`（#8、`tools/runtime_tests/narrowing.py`） <!-- req:p12-review-viewpoints.R7 req:p10-token-exchange-not-narrowing.R1 --> <!-- req:p03-keycloak-aud-lightweight.R4 req:p10-token-exchange-not-narrowing.R4 --> <!-- req:p02-scope.R5 req:p04-carry-or-query.R4 req:p06-narrow-downstream.R1 req:p06-flow-checklist.R5 req:p10-delegation-chain-depth.R2 --> <!-- req:p02-scope.R5 --> |
| L17 | 採用した JWT の種別に `unknown_kid`・`jwks_cache_ttl` がない（#16 の A09。見るのは宣言の有無で、値が十分かは見ない）。`alg_allowlist` に none、または HS* と `jwks_uri` の発行者が並ぶ。種類の違う種別が同じ `typ`（ヘッダーに typ が無い種別は `(absent)` と書き、同じ typ として扱う）。**#58**：同じ typ の種別のすべてに `kind_discriminator` があり、**種類の違う組のすべてが宣言から排他と言えるときだけ** info にする（同じクレームに別の `value`、片方が `absent: true`、`{claim: aud}` どうしで宛先の列が重ならない）。証明に使える要素は、`value` ならその種別に載る台帳の行があり、`on_missing` が拒否で、**値が台帳の行の `allowed_values.enum`・`value_vocabulary.values` にあるもの**（発行者がその値を載せると台帳が宣言し、受け手が無ければ拒む。`iss` は、書いた値がその種別の `issuers` の `iss` にあることに加え、**受け入れる `issuers` の `iss` の集合どうしが重ならないときだけ**排他とみなす（aud と同じ。5 つの IdP の `iss` を受け入れる ID トークンに 1 つの値だけを書いても、ほかの種別と区別できたことにはならない。PR #70 の再点検 3）。値は文字列にそろえて比べる。時刻・乱数・ハッシュのクレーム exp・iat・nbf・auth_time・updated_at・jti・nonce・at_hash・c_hash・s_hash・sid は `value` で区別できない）、`{claim: aud}` なら宛先の列が空でないもの、`absent` ならその種別の `required_claims` にも台帳の行（`carried_in`）にも無いもの。排他と言えない組が 1 つでもあれば、もとの error のまま（列を書いただけでは下がらない）。`absent` が種別と矛盾していれば、それも error。排他は言えたが使えない要素が残っているときは、その要素を warn。1 つでも `kind_discriminator` の無い種別があれば今までどおり error。`typ`・`alg_allowlist`・`issuers`・`max_lifetime`・`key_rotation` の有無は R1 が見る。**core-6 の 2 回目の部分（warn。`tools/claim_lint/pass2.py`。下の「core-6 の 2 回目」の節）**：`L17.accepts`：1 つの検証（`validates.accepts`）が種類（kind）の違うトークンを受ける。種類の違うトークンを受けるサービスのホップに `accepts` が無い | error | RFC 8725 §3.1・§3.11、slide:p01-key-rotation-jwks | 2／0／0／0 <!-- req:p10-delegation-chain-depth.R5 req:p12-antipatterns-2.R9 req:p12-review-viewpoints.R11 req:p01-validation-order.R2 req:p01-client-made-jwts.R3 req:p01-attack-patterns.R4 req:p03-cognito-token-use.R1 --> <!-- req:p06-return-results.R2 req:p06-transaction-tokens.R2 --> |
| L18 | status が deprecated・sunset のクレームを読む受け手（`consumers`）がいる。`sunset_on` を過ぎたか sunset なら、その旨を出す（req:p11-schema-contract-tests.R6）。**core-6 の 2 回目の部分（warn。`tools/claim_lint/pass2.py`。下の「core-6 の 2 回目」の節）**：`L18.by_consumer`（info）：受け手ごとに、読む廃止予定・廃止のクレームの数（台帳の `consumers` から。宣言が実際と合うことは test:consumer_contract#declared-reads） | warn | slide:p11-change-procedure | 0（deprecated の行がない）／0／—／0 <!-- req:p04-forward-compatibility.R4 req:p11-change-procedure.R2 --> <!-- req:p11-audit-metrics.R2 --> |
| L21 | 却下した種別を参照している（採用のクレームの `carried_in`、ホップ、該当のカタログへの回答）。目録で採用・既定どおりの種別が、どこからも参照されていない（warn）。目録にない ID の参照は R8・REF・R2 が error にする。シーケンス図の参照は、図の ID の書き方が #4 で決まるまで見ない | error（参照）／warn（未参照） | slide:p08-token-types-lifetimes | 8／0／0／0 <!-- req:p08-token-types-lifetimes.R5 --> |
| L22 | カタログの種類（`templates/catalog/token_kinds.yaml`、17 件）のうち、目録に行（採用か、却下＋理由）がないもの | error（Lite は warn） | #2、slide:p08-token-types-lifetimes | 17／0／0／0 <!-- req:p08-token-types-lifetimes.R5 --> |
| L23 | 採用した種別の `max_lifetime` が組織の上限（`tools/claim_lint/lifetime_caps.yaml`。`--lifetime-caps` で自組織のファイルに替える）を超えるのに `lifetime_exception` がない。RT とセッションに `idle_timeout` がない・絶対的な上限を超える・上限を超える（#16 の A14）。寿命を platform 以外（tenant_admin など。`lifetime_set_by`）が設定できるのに、受け手が exp − iat ≤ max_lifetime を強制する宣言（exp の `enforced_at` かホップの `validates.checks`）がない（#16 の A01）。3 種類以上がすべて同じ寿命なら warn（スライドの「1 つの数字で語らない」） | error／warn（同じ寿命） | NIST IR 8587 §5.3.1.1、NIST SP 800-63B-4 §2.2.3、RFC 6749 §4.1.2（上限ごとの根拠はファイルに書いた）、slide:p08-choosing-lifetime | 6／0／0／0 <!-- req:p08-choosing-lifetime.R2 --> <!-- req:p06-transaction-tokens.R3 req:p08-token-types-lifetimes.R1 req:p08-token-types-lifetimes.R3 req:p08-choosing-lifetime.R1 --> |
| L25 | 採用した JWT の種別に `key_source` がない（ヘッダーの jku・x5u をたどらず、jwk・x5c を信頼しない。`header_key_params: reject` はスキーマが固定する） | error | RFC 8725 §3.10、slide:p01-dangerous-header-params | 2／0／0／0 <!-- req:p01-dangerous-header-params.R4 req:p01-dangerous-header-params.R5 --> |
| L27 | `required_claims` を宣言した JWT の種別で、exp・aud・iss が無い。**#58**：aud の欠けは、`audience_claim` を書き、その種別を出す IdP（`idp` の `token_types`）の**すべて**について、その名前が `tools/claim_lint/idp_claims.yaml` の `audience_claim` と一致し、`required_claims` にあり、`typ` が at+jwt でなく、その種別に aud の台帳の行もホップの aud も無いときだけ info にする（今は Cognito の AT の `client_id` だけ。aud を持つ IdP も出す種別、リソースの束縛で aud を持つと宣言した種別は、aud が必須のまま）。条件を欠けば error。`max_clock_skew` が無いか 300 秒を超える（上限は筆者の提案、tracking #6）。`typ: at+jwt` なら RFC 9068 §2.2 の REQUIRED（iss・exp・aud・sub・client_id・iat・jti）が `required_claims` にあるか、台帳の却下の行で逸脱を記録している（記録があれば info。#16 の A07）（req:p01-attack-patterns.R5 req:p12-antipatterns-1.R8）。**core-6 の部分（warn。新しい部分なので warn から入り、次の major 版で error にする。#73 の前例。`research/template-design/core-6-rules.md`）**：採用の JWT の `internal_token`・`txn_token` に `required_claims` が無い（上の検査は required_claims を書いた種別だけを見るので、書かないと exp・iss・aud を何も見ない） | error（core-6 の部分は warn） | RFC 9068 §2.2、RFC 7519 §4.1.4 | 2／1（IDT に max_clock_skew がない）／0／0（info 1：AT の client_id の逸脱） <!-- req:p03-cognito-token-use.R3 --> <!-- req:p00-incident-signature-valid.R2 --> |
| L31 | `usage` が authz・identifier のクレームの `provenance` が「本人が編集できる値」「呼び出し側の申告」。書き手（`authoritative_writer`・`modifiers`）の `configurable_by` に platform 以外（tenant_admin・end_user・client・caller）がいるのに、`enforced_at` に iss・API 側の設定・データ層との照合（`against` の iss・api_config・data_layer）がない。他のクレームとの照合（`against: [other_claim]` と `with`）は、その相手が同じ条件を満たせば通る（#16 の A01）（req:p03-cognito-pre-token-hook.R4 req:p04-split-by-writer.R2 req:p07-three-db-paths.R4 req:p07-row-level-security.R2 req:p07-cloud-attributes.R1）。**core-6 の部分（warn。新しい部分なので warn から入り、次の major 版で error にする。#73 の前例。`research/template-design/core-6-rules.md`）**：組織の名前空間の行で、`usage` が authz・identifier でないのに `provenance` が「本人が編集できる値」「呼び出し側の申告」（authz・identifier は上の検査）。**core-6 の 2 回目の部分（warn。`tools/claim_lint/pass2.py`。下の「core-6 の 2 回目」の節）**：drift の **D15**（`tools/claim_lint/DRIFT.md`）：Keycloak のユーザープロファイルで本人が編集できる属性（Who can edit に user、または管理外の属性で Unmanaged Attributes が Enabled）を、マッパーが authz・identifier のクレームに写す | error（core-6 の部分は warn） | slide:p04-split-by-writer、slide:p07-row-level-security | 7／7（`against` の列がなかった）／0／0 <!-- req:p12-antipatterns-1.R7 req:p12-review-viewpoints.R15 --> <!-- req:p04-namespace-object-example.R3 --> <!-- req:p04-split-by-writer.R3 req:p07-data-layer-checklist.R4 --> |
| L37 | 認可のクレーム（`usage: authz`）が無いときに拒否しない（`on_missing` が既定値・無視）のに、`absent_semantics.absent` がない。「無いときに何を許すか」は core-6 の 2 回目で足した列 `absent_effect` で見る（下の部分）。**core-6 の 2 回目の部分（warn。`tools/claim_lint/pass2.py`。下の「core-6 の 2 回目」の節）**：`L37.absent_effect`：無いときに拒否しない認可のクレームの `absent_effect` が grants_default・grants_all（fail-open）、または `absent_effect` が無い。`L37.db_only`：テナントのクレームの照合がデータ層（DB）だけにある | error | slide:p04-absent-null-false-empty | 1／0／0／0 <!-- req:p03-custom-claim-injection.R1 req:p04-absent-null-false-empty.R2 req:p04-forward-compatibility.R2 req:p06-issuance-hook.R1 req:p06-flow-checklist.R2 req:p07-data-layer-checklist.R10 --> |
| L43 | 採用した Txn-Token の運搬（`transport`）が `txn_token_header` でない。外部の AT を含める宣言は見ていない。**core-6 の 2 回目の部分（warn。`tools/claim_lint/pass2.py`。下の「core-6 の 2 回目」の節）**：`L43.hop_transport`：Txn-Token を運ぶホップの `transport` が txn_token_header でない。`L43.embedded`：Txn-Token に載るクレームの `embedded_token` がアクセストークン | warn | draft-ietf-oauth-transaction-tokens-11 §12.1（Txn-Token ヘッダーを使う、MUST）・§12（Authorization ヘッダーを使わない、MUST NOT）。独立点検で本文を確かめた、slide:p06-transaction-tokens | 0（Txn-Token を却下）／0／—／0 <!-- req:p06-transaction-tokens.R1 --> <!-- req:p06-transaction-tokens.R2 --> |
| L46 | トークンを受け取って使うホップ（`kind` が entry・service・exchange・reissue・browser。セッションは除く）の受け手が、検証しないと宣言している（`validates.mode: none`）。**検証すると書いたホップの中身（`validates.checks`）は見ていない**。自由記述なので、語で読むと正しい設計に指摘が出る（下の「優先の規則」）。DB・ブローカーのホップは見ない：ブローカーから受け取る側には、検証を交換先に任せる形があり、`none` だけでは決まらない（対照 B の H12・対照 D の H21）（#68） | warn | slide:p06-validation-split、slide:p06-flow-checklist | 1／0／—／0 |
| L56 | アクセストークン・内部トークン（`access_token`・`internal_token`）を運ぶホップの `aud` が 2 つ以上。ホップに `aud` が無いとき、採用の種別を運ぶホップが無いときは、種別の `aud` を見る。種別が宛先を並べていても、ホップごとに 1 つなら出ない（1 つのトークンの宛先は 1 つ）。理由があって 2 つ以上にする設計（シナリオ B の H2：Keycloak が `resource` に対応しない）でも出る。理由はホップの `note` に、ホップが無ければ種別の `rationale` に書く（書いても warn は残る。ホップを書かない Lite で、宛先ごとに別のトークンを出す種別にも出る）。ID トークン・アサーション・Txn-Token と、`kind: jwt` の種別は見ない。`resource` で宛先を要求するかと、種別の複数の宛先が 1 つのトークンに入るかは、台帳に列が無いので見ない（案 N29）（#68。パイロット #9 の指摘 B-R1 F02）（req:p10-agent-checklist.R3） | warn | slide:p10-agent-checklist、RFC 8707 §2（`resource`。複数も許す）・§3（1 つを勧める。宛先が複数のトークンは、どの宛先でも有効）。禁止ではない | 1／0／—／0 |
| L62 | `issuance_profile` の選択から `templates/registry/issuance_effects.yaml` で導かれる要件（`check` の `op`：present・absent・equals・includes・all_consumers・not_required）を台帳が満たしていない。宣言から決められない検査（`grant:` の値）は info。**#58**：`when` は、項目の `value` か、IdP ごとの例外（`exceptions`）のどれかの値が条件に当たれば成り立つとして読む（L63・L64・L15 の公開クライアントの判定も同じ）。要件の `check` のうち発行方式そのものを見るもの（`issuance_profile.<項目>`）は、`value` と例外の値の**すべて**が満たすときだけ合格にする。`exceptions` が設計書の IdP のすべてにある（`value` を使う IdP が無い）は error（例外ではなく `value` を変える）。`exceptions` の `idp` が `catalog_answers.yaml` の `idp` に無い、値が `value` と同じ、同じ IdP が 2 回ある、は warn | warn（全 IdP の例外は error） | 表の行ごとの `refs` | 0（どの行の when も成り立たない）／0／—／0 <!-- req:p06-grant-types.R1 --> | <!-- req:p08-rotation.R2（E-fapi-no-rotation.2：FAPI 対象でローテーションしないなら AT に送信者制約。#3） -->
| L63 | FAPI 2.0（`conformance_profile: fapi2_security`）なのに、AT に送信者制約がない、PAR・PKCE を使わない（`E-fapi2`） | warn | FAPI 2.0 Security Profile（Final）§5.3.2.1・§5.3.2.2 | 0／0／—／0 |
| L64 | mTLS を入口で終端するのに、証明書を渡すヘッダーに、同名を捨てる規則と入口だけが書けるという信頼境界がない（`E-mtls-entry`） | warn | RFC 8705 §6.5、author-proposal（tracking #3） | 0／0／—／0 |
| L65 | クレームの `confidential_from` の相手が、載る種別の `visible_to`（トークン全体を記録する種別では logs も）にいる。JWE を使い、その相手が復号できない（`jwe.decryptors` にいない）なら通る。相手の書き方：役割（browser・gateway など）か `hop:<名前>`（経路の特定の中継）。`hop:<名前>` は gateway でもあるので、`confidential_from: [gateway]` はすべての `hop:<名前>` に当たり、`confidential_from: [hop:nginx]` は `visible_to: [gateway]` にも当たる | error | RFC 7515 §1（JWS は読める）、RFC 7516、slide:p09-jws-is-readable | 3／0／0／0 |
| L66 | JWE を使う種別で、ネストが「署名してから暗号化」でない。内側の JWS を検証する設定（`alg_allowlist`・`issuers`）がない。復号できる相手が `visible_to` にない | warn | RFC 7519 §11.2、slide:p09-jwe-sd-jwt | 0（JWE を使わない）／0／—／0 |
| L67 | 認可・識別子のクレームを HTTP ヘッダーに写す（`integrity_until` の http_header、または target がヘッダーを指す other）のに、そのヘッダーを入口だけが書ける（`forwarded_headers` の `strip_inbound`・`written_only_by`）と宣言していない。写し先の `trust_boundary` が「なし」などの中身のない値。ほかの写し先（DB のセッション変数など）に何を求めるかは見ていない（一部の実装） | warn | slide:p06-header-forwarding、slide:p08-copies-outlive-token | 0（ヘッダーへの写しがない。信頼境界の中身の検査は 1 行：C-tenant-id の db_session）／0／—／0 |
| L68 | 接続元の詳細（IP・端末の識別子。名前か `data_category` の user.device）をトークンに載せる | warn のみ | slide:p09-do-not-carry | 19／0／—／0 |
| L69 | 認可の配列のクレームで、名前・説明がエンドポイント・操作ごとの許可を思わせるか、`max_items` が 50 を超える | warn のみ | slide:p09-do-not-carry、slide:p05-role-explosion | 1／0／—／0 |
| L70 | 名前から推測した分類（password・secret・api_key → user.authorization.credentials、email、phone、birth）と `data_category` が食い違う、または無い。推測は名前だけによる | warn のみ（error にしない） | research/claims-as-code/report.md、fideslang 3.1.4 | 2／0／—／0 |
| L71 | 台帳・目録・ホップの YAML に、メールアドレス（example.com などの予約の名前を除く）・電話番号・JWT・秘密らしい文字列（秘密鍵・AWS のアクセスキー・`sk_live_` など）がある | warn のみ | slide:p09-do-not-carry、`.gitleaks.toml` | 3 ファイル／0／—／0 |
| L72 | 組織の名前空間で採用・status が proposed 以上（**status を書かない行は active とみなす**。#73）の共有クレームに、追加前の 25 問の回答（設計書のディレクトリの `claim_request_*.md`。「- 対象：」の行に台帳の ID を `` ` `` で書き、`\| 番号 \| 問い \| 回答 \|` の表に 1〜25 が並ぶ）が揃っていない（空欄・未定・TBD など）。#4 で error に上げた：追加前の 25 問は Lite でも必須の関所（slide:p11-pre-add-questions-1 の「答えられない問いが残るなら共有クレームにしない」）で、シナリオ A の共有クレーム 4 つに 25 問を揃えた後の指摘は 0 件（誤検知 0）。シナリオ B でも 9 つで 0 件。縮小 Lite では status は「生成」の列で書き手は書かないので、#73 で status の無い行も検査するようにした。その分は warn（それまで通っていた Lite の設計書を落とさないため。次のメジャー版で error にする）で、メッセージの末尾に「status が無いので active とみなした」と出る。記入例 A・B とパイロットの 2 つの設計書は、共有クレームがすべて status を書いているので、件数は変わらない | error（Lite も同じ）。status の無い行は warn（#73） | slide:p11-pre-add-questions-1・slide:p11-pre-add-questions-2 | 4／3（C-user-id・C-roles・C-v に 25 問がない）／0／0（#4 で 3 ファイルを足した後） | <!-- req:p11-pre-add-questions-1.R1 req:p11-pre-add-questions-1.R2 req:p11-pre-add-questions-1.R3 req:p11-pre-add-questions-1.R4 req:p11-pre-add-questions-1.R5 req:p11-pre-add-questions-1.R6 req:p11-pre-add-questions-1.R7 req:p11-pre-add-questions-1.R8 req:p11-pre-add-questions-1.R9 req:p11-pre-add-questions-1.R10 req:p11-pre-add-questions-1.R11 req:p11-pre-add-questions-1.R12 req:p11-pre-add-questions-1.R13 req:p11-pre-add-questions-2.R1 req:p11-pre-add-questions-2.R2 req:p11-pre-add-questions-2.R3 req:p11-pre-add-questions-2.R4 req:p11-pre-add-questions-2.R5 req:p11-pre-add-questions-2.R6 req:p11-pre-add-questions-2.R7 req:p11-pre-add-questions-2.R8 req:p11-pre-add-questions-2.R9 req:p11-pre-add-questions-2.R10 req:p11-pre-add-questions-2.R11 req:p11-pre-add-questions-2.R12 req:p11-pre-add-questions-2.R13 req:p11-pre-add-questions-2.R14 -->
| L73 | `--profile lite` なのに、#4 の Lite の判定の 5 問（`catalog_answers.yaml` の `lite_criteria`：crosses_boundary・multitenant・delegation_or_exchange・new_issuer・regulated）に答えていない、または 1 つでも Yes（#16 の A17）。Full では見ない。Yes があるのに Lite の欄で書いた設計書の扱いは 1 つ：この warn で知らせ、レビューの受け付け（`templates/review/procedure.md` の段 0）で Full に書き直すよう返す（`templates/README.md` の「Lite と Full の判定」、#61）。error にしないのは、測定の記録（シナリオ A、パイロットのシナリオ C）を CI で検査し続けるためと、error の規則の追加が版のメジャーに当たるため | warn | #4 の Lite の定義、research/template-design/gate1.md の 5. | Lite で 1／1（multitenant が Yes）／0／1 |
| L74 | ホップの受け手の検証（`validates.checks`）が、そのホップのトークンを出す IdP の固有のクレーム（`tools/claim_lint/idp_claims.yaml` の一覧の名前。ヘッダーのパラメータと同じ名前の typ・alg・kid と、検証の文でふつうの語として出る idp・ver・version・username は除く）を名指ししているのに、台帳に、その種別に載るその名前の行が無い。行が無いと、欠落時の扱い（`on_missing`）・識別子の性質・`required_claims` が宣言されない（#58。パイロット #9 の指摘 B-R1 F01・B-R2 R2-03）。**限界**：検証の文は自由記述なので、名前がそのまま書いてある場合しか拾えない。IdP と種別の結びつき（`idp` の `token_types`。IdP が 1 つなら AT・ID トークンの全種別）が無い種別、一覧に無い IdP・一覧に無い名前、`upstream_issuer.source_attribute` の文は見ない | warn | author-proposal（tracking #58）、slide:p04-reject-missing-required、slide:p03-absorb-idp-differences | 1（AT のホップ。Keycloak の一覧の名前は検証の文に出てこない）／0／—／0 |
| L75 | 設計書が IdP で使うクライアント認証（`issuance_profile.client_auth` の `value`、その IdP の `exceptions` があればその値）が、`tools/claim_lint/idp_client_auth.yaml` のその IdP の一覧（製品の文書が機密のクライアントに書いている方式。文書の URL と確かめた日つき）に無い。`none`（公開クライアント）、`kind: self_built` の発行者、一覧の無い IdP は見ない（#104。#64 の確かめで、IdP ごとに使える方式の一覧が無いと分かった）。**限界**：一覧は文書に載っている方式で、載っていない方式（`not_found`）を製品が拒むとは限らない。プランや機能の条件（`conditions`。Auth0 の private_key_jwt は Enterprise など）は見ない | warn | author-proposal（tracking #104）、RFC 9700 §2.5、各社の文書（`idp_client_auth.yaml` の `sources`） | 1（Keycloak の client_secret_basic）／0／—／0 |
| L10 | `python tools/claim_lint diff --base <git ref> <設計書>`：前の版と比べて、採用のクレームの削除（前の版で sunset なら info）・改名・型・形・用途の変更、必須化（on_missing が拒否に、`required_claims` に名前を足す）、語彙（`value_vocabulary.values`）から値を消す・変える、受け手のいるクレームを種別から外す、採用の種別の削除・typ の変更を error、語彙に値を足すのを info、description・not_meaning の変更を warn にする（req:p11-why-govern.R4）。**core-6 の部分（warn。新しい部分なので warn から入り、次の major 版で error にする。#73 の前例。`research/template-design/core-6-rules.md`）**：前の版と比べて、`on_missing` を拒否から外す、採用の種別の `required_claims` から名前を外す（aud を含めば「宛先の確認を外す」）。誤拒否は発行者の側で直し、受け手の確認を外さない（slide:p04-reject-missing-required）。git の履歴の 65 の比較（記入例 A 32・B 20、パイロット B 5・C 6、対照 A・B 各 1）で 0 件 | error（description は warn）（core-6 の部分は warn） | slide:p11-why-govern、slide:p11-change-procedure | main との比較で 0。履歴との比較：befd117（#16 の最初）から 2 件（C-scope の形を single から space_delimited に直した、AT の required_claims に azp を足した＝A08）、b684571 から 1 件。どちらも正しい検出（scope は宣言の訂正で、実物のトークンは変わっていない）／誤検知 0 <!-- req:p11-change-procedure.R2 --> <!-- req:p04-reject-missing-required.R1 --> |

`against` と `with` は、この PR で `enforced_at` の要素に足した任意の列です（`templates/registry/README.md` の `enforced_at`）。

### 意味の規則の重大度の決め方

新しい規則は warn で入れ、**シナリオ A で 1 行以上を調べ（機会が 1 以上）、誤検知が 0 件のものだけ** を error にしました（`semantic.py` の `SEV`。`tools/tests/test_claim_lint_semantic.py` が「error の規則はシナリオ A で機会が 1 以上」を確かめる）。#17 の R3b の `no` の分岐は機会 0 のまま error にしましたが、#6 では機会 0 の規則（L2・L8・L15・L43・L62〜L64・L66・L67）と、規則の中で機会 0 の部分（L16 の aud・scope・寿命）を warn に留めました。誤検知を測れていないからです。シナリオ B（#4）で機会ができたら測り直し、誤検知 0 なら error に上げる PR を出します。

ほかに warn に留めたもの：
- L18：#6 の本文が warn
- L68〜L71：#6 の本文が「warn から始める」（L70 は error にしない）
- L72：3 件とも正しい指摘だが、25 問の様式（`templates/claim_request.md`）は #4 で決まる。#4 で C-user-id・C-roles・C-v の 25 問を書いてから error に上げる
- L73：Lite の判定の 5 問は #4 で決まる。シナリオ A は Full に当たるのに Lite で書いた例（意図して残した正しい指摘）

**シナリオ A の誤検知は全規則で 0 件でした。** 足した直後の指摘は 15 件（L1a 1・L9 1・L27 1・L31 7・L72 3・L73 は Lite で 1・L1b／L2／L27 の info を除く）で、すべて正しい指摘（宣言の欄が無いか、値が足りない）でした。L72・L73 の 4 件を除いて、記入例に欄を足しました（`design.md` の 13.）。シナリオ A は 1 件だけなので、誤検知 0 件は弱い証拠です。

### R8 の info の見直し（#16 からの引き渡し）

R8 の info「同じクレームが 2 つ以上の種別に載る」から、名前空間なしで `registered_ref` があり、ID トークン（OpenID Connect Core 1.0 §2）か JWT の AT（RFC 9068 §2.2・§2.2.1）が定める名前（iss・sub・aud・exp・iat・auth_time・nonce・acr・amr・azp・client_id・jti）を除きました。シナリオ A の誤検出の候補 4 件（iss・sub・aud・azp）が消え、独自クレームが 2 つの種別に載れば今までどおり出ます。L26（ID トークンだけが読むクレームの置き場所、#18 の full）との分担は、L26 を作るときに決めます。

### 未実装の規則

- **未実装（full）**：対応表で提案した lint のうち、**#6・#18 が担当する要件では** tier が full の要件にしか結びつかないもの。v1.0.0 の後に需要を見て進める（#11）
  - full の要件にしか結びつかない：L26・L28・L29・L30・L32・L33・L35・L38・L39・L40・L42・L44・L47・L48・L49・L50・L51・L52・L53・L54・L57・L58・L59
  - ほかの issue の core の要件にも結びつくが、その要件はほかの成果物（観点書・25 問の様式・台帳の README）でも解決する：L36（p04-design-checklist.R6）、L55（p12-antipatterns-2.R7。ホップの呼び出し元がエージェントかを表す列が台帳に無く、文を読まないと判定できない）。担当は #3・#4・#5。L24（p04-design-checklist.R5・p11-pre-add-questions-1.R8）・L34（p04-design-checklist.R3・p11-pre-add-questions-1.R4）・L41・L45・L60・L61 は 2026-12-19 に作った（下の「締めくくりの規則」）
- **一部だけ実装**：L46（`validates.checks` の中身）、L56（`resource` での要求。aud が 2 つ以上で `resource_indicators` が無いことは R14 が見る）、L21（シーケンス図）、L37（`effect` の列が #3 にない）、L43（外部の AT を含める宣言）、L6（ログの出力設定）、L67（ヘッダー以外の写し先に何を求めるか）、L17（typ・alg_allowlist などの有無は R1 に任せる）、L5（失効の手段とクレームの結びつきは note の ID だけ）、L16（最初の発行で受け手ごとに絞ったかは見ない）。対応表のこれらの要件は未着手のまま
- **対応表で core だが、実装済みにしていない要件**：テンプレート（#4）・観点書（#5）・実行テスト（#8）・`render`・`calib` の成果物が要るもの、要件の文が規則より広いもの（例：p04-single-issuer.R1「書くのは組織の発行者 1 か所」は L4 の「段階ごとに 1 つ」より広い）。`python tools/trace_check.py` の #6 の行が数を示す

## 優先の規則（#68）

L46・L56 を足しました。採否の理由と、当てた結果の全体は `research/template-design/rules-68.md` にあります。どちらも新しい規則なので warn です。

| 規則 | 機会（記入例 A・B、パイロット B・C、対照 A〜D のホップの和。L56 は、運ぶホップの無い採用の種別（1 つ）も数える） | 指摘 | 誤検知 |
| --- | --- | --- | --- |
| L46 | 82 | 0 | 0 |
| L56 | 54 | 3（シナリオ B の H2、パイロット B の H2・H3） | 0（3 件とも、宛先が 2 つ以上あるのは事実。シナリオ B の H2 は理由が書いてある） |

- **L46 は、当たる実例がまだありません**（テストの書き換えだけで確かめた）。誤りを埋めた設計書 A〜D にも、L46 の対象のホップで、検証しないと宣言したものはありません（DB・ブローカーと、トークンの無いホップにはある）
- L56 は、誤りを埋めた設計書 A（`seeded-a`）の 8 つのホップに当たります
- **凍結した記録**（パイロット B・C）には、後から足した規則の指摘を出しません（`frozen_designs.yaml` の `rules_not_run`）。`catalog_answers.yaml` に加えて `hops.yaml`・`token_types.yaml` の sha256 も記録と合うときだけです。design.md が lint の結果を含むので、指摘が増えると変えられない記録が `render --check` で落ちるためです。外した指摘は FROZEN の info に名前を出します。error は外しません
- 逆に、**後から直した規則**で指摘が消えるときも、記録の design.md と食い違います。凍結した記録は、`frozen_designs.yaml` の `rules_as_recorded` に書いた規則を、記録した時の形で当てます（#59 の L15。パイロット C）。sha256 の条件は同じで、C は L15 が読む `claims.yaml` も固定しました。FROZEN の info に規則の名前を出します

## #6 の core の要件のために足した部分（core-6）

#6 の core の未着手の要件 34 件のために、既存の規則に 11 の部分を足しました（`semantic.py` の末尾の「core-6」の節と `diff.py` の `compare_weakening`）。要件ごとの判断、足した部分ごとの誤検知の表、未着手のまま残した 21 件の理由は `research/template-design/core-6-rules.md` にあります（LLM による判断で、人による検証ではない。#20）。

- **重大度はすべて warn** です。新しい部分なので warn から入り、**次の major 版で error にします**（#73 の前例）。既存の部分の重大度は変えていません
- 指摘は、足した先の規則の ID（L1a・L3・L4・L5・L6・L10・L15・L16・L27・L31）で出ます。中身は上の表のそれぞれの行の「core-6 の部分」にあります
- **宣言の列だけを読みます**。自由記述の文（`validates.checks`・`enforced_at.check`・ホップの `note`・カタログの回答）は読みません。反例が文にだけある要件は未着手のままにしました

| 部分 | 機会（正しい設計書 8 つ：記入例 A・B、パイロット B・C、対照 A〜D の和） | 正しい設計書での指摘（誤検知） | 誤りを埋めた設計書（seeded-a〜d）での指摘 |
| --- | --- | --- | --- |
| L1a 登録名の別名（act・authorization_details） | 155 行 | 0 | 0 |
| L3 外部の受け手への識別子 | 0 行（外部の受け手を書いた行が無い） | 0 | 0 |
| L4 組織の発行者でない exchanger | 38 ホップ | 0 | 0 |
| L5 リフレッシュで計算し直さない値 | 1 | 0 | 0 |
| L6・L31 名前空間の中身 | 25 行 | 0 | 1（seeded-a の C-customer-contact＝A15） |
| L10 必須の確認を外す（diff） | git の履歴の 65 の比較 | 0 | — |
| L15 公開クライアントの RT のログアウト | 0（公開クライアントの RT が無い） | 0 | 0 |
| L16 宛先ごとの絞り込み | 2 | 0 | 3（seeded-a の H4・H12・H13＝A14・A09） |
| L16 ホップの寿命の隠れ | 94 ホップ | 0 | 4（seeded-b の H3・H5・H21＝B14、seeded-d の H30＝D15） |
| L16 upstream の無いホップ | 5 ホップ | 0 | 2（seeded-b の H10＝B11、seeded-d の H19＝D12） |
| L27 内部のトークンの required_claims | 11 種別 | 0 | 0 |

- 測った日は 2026-12-19。機会が 0〜5 の部分（L3・L5・L15・L16 の宛先ごと・upstream の無いホップ）は、誤検知 0 件の証拠が弱い。テスト（`tools/tests/test_claim_lint_core6.py`）の書き換えの fixture で、出ることと出ないことを確かめた
- 最初に当てた形では、正しい設計書・テストに誤検知が出たので直した：L16 の寿命の隠れ（交換で種別の上限より短く出すホップ：`test_claim_lint_semantic.py` の `test_l16_narrowing_exchange_pass`。作り直し・交換のホップは、後のホップとの比べだけにした）、L5（交換・作り直しで計算する値と、別の発行者の RT を比べていた：記入例 B・対照 A・C）、L16 の宛先ごと（交換の subject_token として STS に渡すトークン：パイロット C の H1、Txn-Token：対照 D）、L16 の upstream の無いホップ（入口が TTS・IdP の API を呼ぶホップ：記入例 B の H9、パイロット B の H9）
- 較正の記録（`tools/calibration_check.py`）では、seeded-a・b・d の warn の増分を `LINT_LATER` と `RENDER_DRIFT` に記録した（PR #96・#115 と同じ扱い）。対照 A〜D の件数は変わらない
- 凍結した記録（パイロット B・C）には指摘が出ないので、`frozen_designs.yaml` は変えていない

<a id="issue-59"></a>
## #59 で決めた書き方（パイロットの誤検知の候補）

パイロット（#9）で書き手が「規則と文書が食い違う」「誤検知の候補」と挙げた規則を、1 件ずつ確かめました。候補ごとの判断・理由・テストと、パイロットの設計書の前後の件数は `research/template-design/rules-59.md` にあります。**LLM による判断と道具での確かめで、人による検証ではありません（#20）**。直した規則は L15 だけです（上の表の L15。不透明な RT に cnf の行を求めない）。L27 は #58 で直っていました（`audience_claim`）。ほかは規則どおりで、その設計での書き方と理由を下に書きます。error の規則の抑止と、error からの引き下げはしていません。

1. **直さずに残す warn の理由**：`catalog_answers.yaml` の `accepted_warnings` に書きます（上の表の ACCEPT）。理由の置き場所はここ 1 つで、設計書の節や台帳の行には書きません。warn は消えず、理由が付いて出ます。規則が直るなどで当たる warn が無くなった行は、ACCEPT の warn になるので消します

   ```yaml
   accepted_warnings:
     - {rule: L69, target: C-groups, reason: "Entra・Okta のグループは IdP が配列で出す。入口で読み、内部トークンには載せない"}
   ```

2. **監査ログに残す利用者（L6。P4 の 8. の「誰の権限で」）**：L6 に従います。利用者の識別子（`usage: identifier` で個人情報の行。`sub` など）は `log_policy: ハッシュ化して記録` にし、監査ログには **`iss` と `sub` の組を鍵つきのハッシュ（HMAC など）で仮名化した値**を残します（`iss` を入れるのは、別の発行者の同じ `sub` を別の利用者として数えるため）。特定の利用者の記録を引くときは、調べる側が**同じ鍵**で、その利用者の `iss`＋`sub` のハッシュを計算して探します（ハッシュから元の値に戻す対応表はログの側に置きません）。鍵の持ち主・保管・入れ替えは `template:modules/M_privacy_minimization#audit-log-protection` の「主体のハッシュの方式と鍵の持ち主」に書きます。鍵を入れ替えると古い記録は新しい鍵では引けないので、記録に鍵の版を残し、古い鍵を監査の保存期間だけ残します。理由：値のままの記録は、ログを読める者すべてに利用者の識別子を渡す（slide:p09-logs-traces）。鍵の無いハッシュは、識別子の候補を総当たりすれば戻せる。P4 の 8. は、ここを指します
3. **同じ登録名の行を IdP ごとに分ける（L1b と L3。Okta の `sub`）**：`sub` のような登録名の行を IdP ごとに分けるときも、`description` は登録の意味（`sub` なら「発行者の中で主体を表す識別子」、RFC 7519 §4.1.2）の同じ文にします。IdP ごとの違い（Okta のカスタムの認可サーバーの AT の `sub` はログイン名で、再利用されうる）は、`identifier_properties`（`stable: false`・`reassignable: true`・`id_scheme: email`）と `not_meaning`・`rationale` に書きます。その行で利用者を決めないなら `usage: protocol` にし（L3 は identifier・authz の行だけを見る）、利用者は変わらない ID（Okta の `uid` を `idp_defined: {idp: okta}` の行で）で決めます。理由：受け手は名前で意味を決めるので、同じ名前の意味は 1 つにする（意味が違うなら別の名前。L1b）。再利用されうる値で利用者を決めると、前の持ち主のデータを新しい持ち主が引く（L3、OpenID Connect Core 1.0 §5.7）
4. **IdP の AT に組織のクレームが載る構成（L62 の E-phantom.1。Auth0）**：`at_format: phantom` は、クライアントが持つ AT が参照（不透明）で、クレームを持たない構成です。IdP の AT が JWT で組織のクレーム（Auth0 の名前空間つきの `roles` など）を載せるなら、それを読むのが入口だけでも、組織のクレームはクライアントの手元に届くので phantom ではありません。`at_format: jwt` と書き、入口での作り直しはホップ（`kind: reissue` と `exchanger`）と目録の内部トークン（`kind: internal_token`）で表します（パイロット B の書き方。L16 がホップを見る）。phantom にしたいなら、IdP の AT に組織のクレームを載せず、入口が作り直すときに台帳から引きます。理由：phantom を選ぶ意味は、外に出るトークンから組織のクレームを読めなくすることで、IdP の AT に載せたままではそれが成り立たない（slide:p06-edge-exchange）。限界：`at_format` の IdP ごとの例外（`exceptions`）で一部の IdP だけを phantom にしても、E-phantom.1 は設計書のすべての AT を見ます（試していない。rules-59.md）
5. **IdP のテナントを固定する（L9。Entra の `tid`）**：`tenant_binding` は、組織のデータをテナントで分ける設計（マルチテナント）の宣言です。1 つの種別にでも書くと、L9 は設計書をマルチテナントとして読み、JWT の AT・内部トークン・Txn-Token のすべてに束縛とデータ層の照合を求めます。単一テナントの設計が、マルチテナント型の Entra のアプリ登録から自社のテナントのトークンだけを受け入れるのは、発行者の照合です。種別の `issuers` に、自社の `tid` を含む `iss`（`https://login.microsoftonline.com/<tid>/v2.0`）を完全一致で書き、`iss` の行の `enforced_at` にその照合を書きます。`tid` を読むなら `idp_defined: {idp: entra}` の行にし、`enforced_at` の `against` に `iss` を書きます。パイロット B の写しで ENTRA_AT に `tenant_binding: {by: [iss]}` を足すと、ほかの 6 種別に L9 の error が出ました（書き手は試していなかった）。`lite_criteria.multitenant` が No なのに `tenant_binding` がある設計では、L9 のメッセージにこの書き方を添えます（重大度は変えない）

## 複数の IdP と作り直しのホップ（#58）

パイロット（#9）のシナリオ B（Full、IdP が 5 つ、入口が内部トークンに作り直す）で、台帳に書けないものがあり、書き手が回避策を取った箇所で機械の検査が走りませんでした（`research/template-design/pilot.md` の 6.・7.。**LLM による記入とレビューの結果で、人による検証ではない**）。#58 で、台帳に任意の列を足し（`templates/registry/README.md` の 3.5）、上の表の規則を広げました。

### 足した部分と重大度

決め方は今までと同じです（新しい検査は warn で入れ、error にするのは測って誤検知が 0 件のものだけ）。#58 で error になるのは 2 種類だけです。(1) もとから error の規則が、新しい書き方（`idp_defined`、`added_claims`、`audience_claim`、`kind_discriminator`）の条件を欠いたときに、**もとの error のまま残る**場合（新しい列を書かなければ、同じ行は今までも error）。(2) 新しい書き方そのものの形の誤り（配列の `idp` の形、どの IdP にも属さない種別、`kind: self_built`、REF、全 IdP に書いた `exceptions`）。どちらも新しい列・書き方を使った設計書にしか起きません。**新しい列を書くことで、もとの error・warn が消えたり下がったりする経路は、条件を満たした場合だけ**です（PR #70 の独立点検で見つかった 5 つの抜け道を塞いだ）。新しい列・新しい書き方を使わない設計書の指摘は変わりません。

| 規則の部分 | 何を見るか | 重大度 | 理由 |
| --- | --- | --- | --- |
| R3（IdP ごと） | 配列の `idp` の要素ごとに、今までの R3 | error（今までどおり） | 同じ規則を IdP の数だけ当てる。1 つの対応で書いた設計書の結果は変わらない |
| R2（Lite の引き継ぎ） | IdP が複数の設計書で `inherit: idp-default` を書いた | warn（Lite。Full ではもとから error） | 配列で書いたときだけ。止める設定が IdP ごとに違うので、どの IdP の既定を引き継ぐかが決まらない |
| R3（配列の形） | name が無い・重複・`token_types` の形と実在・`kind` の値。`token_types` の無い要素（IdP が 2 つ以上のとき）。採用した AT・ID トークンの種別がどの IdP にも属さない | error | 配列で書いたときだけ。形が崩れていると、IdP ごとの検査の対象が決まらない。種別を IdP から外すと、その種別の R3b・L2・L27・L74・drift が黙って消える |
| R3（AT の種別が 2 つ以上の IdP に属する、self_built の名前が製品の名前を含む、種別の `issuers` が IdP の要素と合わない） | — | **warn** | 新しい検査 |
| REF（配列の `upstream`・`added_claims`・`aud_mapping`） | 参照するホップ・台帳の行の実在、循環 | error（REF のほかの参照と同じ） | 新しい列を書いたときだけ |
| R3（`kind: self_built`） | `trigger_list` と、文書（`document`）か URL、日付 | error（R3 のほかの分岐と同じ） | `kind: self_built` を書いたときだけ。今まで `enumerable: true` と URL で書いていた設計書（パイロットのシナリオ C）は、そのまま通る |
| R3b（IdP ごと） | その IdP の種別に載る独自クレームと、その IdP の `hook_invoked` | error（no）・warn（unknown・conditional）。今までどおり | 照合の相手を、クレームを実際に出す IdP に直しただけ |
| L1b（`idp_defined`） | 5 つの条件を満たせば info、欠けば error | error（もとの error が残る）／info | 草案の名前（`draft_claims.yaml`）と同じ考え方：一覧に固定した名前だけを通す |
| L2（IdP ごと） | その IdP の種別に載るクレームだけ | warn（今までどおり） | — |
| L7（`idp_defined` の行の逆向き） | ホップが届ける受け手で、`on_missing: 拒否` なのに `required_claims` に無い | **warn** | 新しい検査 |
| L16（`added_claims`） | 条件を満たせば「上流に無い」から除く。欠けば error | error（もとの error が残る）／info | — |
| L16（`upstream_claims` の `from` を運ばない上流、`aud_mapping` の誤り、権限のクレームをトークン以外から足す） | — | **warn** | 新しい検査 |
| L16（複数の上流の aud・scope・寿命） | 上流の 1 つずつと比べる | warn（今までどおり。`SEV_WIDEN`） | — |
| L17（`kind_discriminator`） | 種類の違う組のすべてが排他と言えれば info。言えない組がある・列が無い種別がある・`absent` が種別と矛盾する、は error | error（もとの error が残る）／info。排他は言えたが使えない要素が残るときだけ **warn** | 列を書いただけでは error は下がらない（PR #70 の独立点検 B2・B3） |
| L27（`audience_claim`） | 条件を満たせば info、欠けば error | error（もとの error が残る）／info | 一覧に固定した IdP と名前だけを通す |
| L62（`exceptions`） | 例外の値でも条件（`when`）を評価し、発行方式を見る `check` は全部の値が満たすことを求める。`idp` が未宣言・値が同じ・重複は warn。全 IdP に例外があるのは error | warn（今までどおり）。全 IdP の例外は error | 全 IdP の例外は、`value` に要件を満たす値を書いて検査を外す書き方になる（PR #70 の独立点検 B4）。`exceptions` を書いたときだけ |
| L74 | 検証の文が名指しする IdP 固有のクレームに行が無い | **warn** | 新しい規則 |

### 測った値（2026-11-25）

| 設計書 | 直す前（#58 の前） | 直した後 | 差 |
| --- | --- | --- | --- |
| `templates/examples/scenario-a`（Full／Lite） | error 0・warn 3・info 6／error 0・warn 4・info 6 | 同じ | 指摘の差 0。L74 の機会 1（指摘 0） |
| `templates/examples/scenario-b` | error 0・warn 6・info 31 | 同じ | 指摘の差 0。L74 の機会 4（指摘 0） |
| `research/pilot/scenario-b`（書き換えていない） | error 0・warn 2・info 16 | 同じ | 指摘の差 0。L74 の機会 6（指摘 0：IdP を Keycloak 1 つと宣言しているので、Entra・Okta・Cognito の名前を引けない） |
| `research/pilot/scenario-c`（Lite。書き換えていない） | error 0・warn 3・info 9 | 同じ | 指摘の差 0 |
| `tools/tests/fixtures/claim_lint/pilot-b-migrated`（パイロットのシナリオ B を新しい列で写したもの） | — | error 0・warn 3・info 41 | 下 |

写した fixture での機会（`checked`）と指摘：

| 規則の部分 | 機会 | 指摘 | 誤検知 |
| --- | --- | --- | --- |
| R3（5 つの IdP） | 5 | info 4（Keycloak・Auth0 は差集合 0、Entra・Okta は文書で未確認。Cognito は `trigger_list` の 6 項目が通って指摘なし） | 0 |
| R3b（Auth0 の種別に載る `C-auth0-roles`） | 該当の発行 | warn 1（I26：Auth0 の Actions が呼ばれるかはカタログで unknown。書き手の `hook_checked` は Keycloak についての文） | 0（正しい指摘。パイロットでは Keycloak のマッパーと照合していて、info 3 件になっていた） |
| L1b（`idp_defined` の 10 行） | 10 | info 10 | 0 |
| L2（IdP ごと） | 9 | info 4（一覧のない IdP）。Cognito の一覧と照合した行に指摘なし | 0 |
| L7（`idp_defined` の行の逆向き） | 拒否の 8 行 | 0 | 0 |
| L16（H7・H8 × 上流 5 つ） | 10（独自クレーム）・10（広げる部分） | info 10（`added_claims` 2、`aud_mapping` の対応づけ 8） | 0 |
| L17（typ が JWT の 5 種別） | 1 組 | info 1 | 0 |
| L27（`audience_claim`） | 1 | info 1 | 0 |
| L62（`exceptions`） | 1 | 0 | 0 |
| L74 | 6（IdP の AT を運ぶ入口のホップ。H9 の Graph 宛ては検証の文に名前が無い） | 0 | 0 |

パイロットの設計書そのものの `idp` だけを配列に替えると（台帳は変えない）、L74 が H3 の `tid`・`oid`・`scp`、H4 の `uid`・`cid`・`scp`、H5 の `token_use` の 7 件を warn にします（`test_l74_on_the_pilot_once_its_idps_are_declared`）。パイロットの独立した 2 回のレビューの Major の指摘（B-R1 F01・B-R2 R2-03：照合に使う IdP のクレームに欠落時の扱いが無い）に当たる欠けです。

**誤検知 0 件は弱い証拠です。** 写した fixture は、規則を作った同じ PR で、規則に合うように書いた 1 件だけです。warn の部分を error に上げるのは、別の書き手の設計書で機会ができ、誤検知が 0 件だったときに、別の PR で行います。

### 検出しないこと（#58 の範囲で）

宣言の整合しか見ないことは、ほかの規則と同じです。PR #70 の独立点検（別の LLM のセッション）が fixture を 1 か所ずつ変えて見つけたもののうち、機械で決められないので残したものを書きます。どれもレビューで確かめます。

| # | 検出しないこと | なぜ決められないか | 手がかりとして出すもの |
| --- | --- | --- | --- |
| 1 | `aud_mapping` の `via: scope` で、入口が本当に経路ごとにその scope を確かめているか | 見るのは「上流の scope にその値がある」ことと、aud がホップの行き先であること。検証の文（`validates.checks`）は自由記述 | 対応づけた aud と上流の値を、ホップと上流ごとに info に出す。行き先でない aud は対応づけられず warn のまま |
| 2 | 製品の IdP を、製品の名前を含まない別名で `kind: self_built` と書くこと | 名前から製品かどうかを決められない | 名前が製品の名前（keycloak・auth0・cognito・entra・okta・azure など）を含めば warn。self_built の info に「R3b と L2 は照合しない」と出す |
| 3 | `idp_defined` の名前に、組織の意味を載せること（Cognito の `version` に契約プランの版を書く、など） | 一覧にあるのは名前だけで、値の意味は台帳の `description` の文 | L1b の info に「組織の意味を載せていないかはレビューで確かめる」と出す |
| 4 | `added_claims` の理由（`reason`）と出どころが妥当か | 理由は文。10 字以上であることしか見ない | 足すクレームと出どころを info に出す。権限のクレーム（roles・groups・scope など）をトークン以外から足すと warn。認可のクレームの `system` が台帳の `source_system` と合わなければ warn |
| 5 | Cognito のリソースの束縛を使う設計で、`audience_claim` を書いていること | 束縛を求めたかどうかは台帳に列が無い | その種別に aud の台帳の行か、ホップの aud があれば、`audience_claim` を通さない（error のまま）。どちらも書いていなければ分からない |
| 6 | `kind_discriminator` の `{claim: aud}` で、宛先の列の文字列が違うだけで同じ宛先を指していること（末尾の空白、別の表記） | 宛先の列は自由記述 | L17 の info に「文字列が違っても同じ宛先を指していないかはレビューで確かめる」と出す |
| 7 | 種別を、実際には出さない IdP の要素に付け替えること（R3b・L2・L27・L74 が別の製品の表と照合するか、その種別を見なくなる） | IdP の名前と `iss` を結ぶ列が無い。見られるのは目録の `issuers` の `iss` の重なりだけ | 上の R3 の warn（3 通り）。**warn が出ても、IdP ごとの検査は書かれた要素のまま動く**ので、R3b の指摘が消えることはある。`issuers` も一緒に書き換えた場合、1 つしか種別を持たない IdP どうしで付け替えた場合は、warn も出ない |
| 8 | `kind_discriminator` の `value` が、実際に発行者の載せる値か | 見るのは、台帳の行がその値を宣言していること（`allowed_values.enum`・`value_vocabulary.values`、`iss` は `issuers`）まで。台帳の宣言そのものが正しいかは、発行されたトークンで確かめる（#8 の実行テスト、`render` の発行側の Schema） | 宣言に無い値・時刻や乱数のクレームは証明に使わず、error のまま |
| 9 | 複数の IdP の ID トークンを 1 つの種別にまとめた設計で、クライアントが IdP 固有の名前を読む行 | `idp_defined` の行の発行者はその IdP だけなので、ほかの IdP の `iss` も受け入れる種別に載せると、L1b の「種別の `iss` がクレームの `issuers` に無い」が error になる（#58 の前からの検査） | IdP ごとに ID トークンの種別を分ければ書ける（`test_l1b_the_client_may_read_an_idp_name_from_the_id_token`） |
| 10 | 下流のサービスへのホップを `kind: entry` と書いて、そのサービスを ID トークンのクライアントに見せること | ホップの種類は書き手の宣言で、入口かどうかを機械は確かめられない | ホップの表と範囲の図で、入口のホップが入口のサービスに向いているかをレビューで確かめる（PR #70 の再点検 4 の W4） |

ほかに見ていないこと：

- L74 が拾えるのは、名前が検証の文にそのまま書いてある場合だけです（上の表の L74 の「限界」）。`upstream_issuer.source_attribute` の文は見ません（どの種別の話かを文から決められないため。パイロットの設計書では `realm_access` を名指ししている）。一覧にある名前のうち、検証の文でふつうの語として出る idp・ver・version・username は探しません（独立点検で、「idp ごとの JWKS」「ver が 2.0」「username と version は使わない」が誤検知になった）。その 4 つを入口が読むのに行が無い場合は拾えません。
- `(absent)`（ヘッダーに typ が無い）の種別と、typ のある別の種類の種別の取り違えは、typ のある側の検証（typ の一致）が防ぐものとして、L17 は見ません。
- 同じ名前の行と L1b・L3（パイロットの B の迷い 8：Okta の再利用されうる `sub`）は、IANA の登録名の行の話なので #58 では変えていません（#59 の候補 5）。`tenant_binding` と L9（B の迷い 17：Entra の `tid` の固定）は、`tid` を `idp_defined` の行にして `enforced_at`（`against: [api_config, iss]`）に書けるようになったので、`tenant_binding` を使わずに表せます。L9 そのものは変えていません（#59 の候補 6）。
- L27 と Cognito（#59 の候補 1）は、ここで `audience_claim` として直しました。L62 の E-phantom.1（#59 の候補 4）は変えていません。
- 入口の無い設計（IdP のトークンを API が直接受け取る）で、API が AT から IdP 固有の名前を読む行は、`idp_defined` では書けません（L1b の error のまま。#58 の前と同じ）。ID トークンから読むクライアント（BFF）の行は書けます。

## 目的と仕組みの規則（#18。`tools/claim_lint/purpose.py`）

**L11〜L14 は宣言の整合の検査です。** 設計者が書いた宣言（答える問い・答えない問い・照合する場所・草案への依存）が互いに矛盾していないかだけを見ます。受け手が実際に照合しているか、入れ子の act を本当に拒否しているかは、静的には判定できません。実際の照合は #8 の実行テスト（拒否されるべきトークン。`templates/runtime/negative_tests.md`、`python tools/runtime_tests/run.py`）で確かめます。**error にしたからといって「機械で保証した」とは言えません。**

| ID | 内容（宣言の整合の検査） | 重大度 | 根拠（版付き） | 対応する #8 の実行テスト | シナリオ A（機会／足した直後／誤検知／後） |
| --- | --- | --- | --- | --- | --- |
| L11 | `usage` が authz・identifier のクレームを読む受け手（`consumers`）のそれぞれに `enforced_at` がない。`tctx` に照合の規則がない、`tctx` の項目（`value_vocabulary.values`）を照合する規則がない。AT に最上位の sub・scope・authorization_details を載せるのに `enforced_at` がない（warn。載せるなら判断に使う。act の下の行〔act.sub・act.act.sub〕は見ない）（req:p05-coarse-fine-layers.R5 req:p06-validation-split.R4 req:p10-human-approval-evidence.R3 req:p06-transaction-tokens.R9） | error（ASVS の部分は warn） | author-proposal（tracking #18）：本文と `tctx` の照合は仕様では MAY（draft-ietf-oauth-transaction-tokens-11 §12.2）。OWASP ASVS 5.0.0 10.3.2 | `test:negative_tests#tctx-mismatch`、`test:negative_tests#approval-mismatch` | 9（authz・identifier の受け手 7、ASVS の部分 2。tctx の部分は 0）／3（C-iss・C-sub の saas-web の照合が無い 2 件、C-scope の warn 1 件）／0／1（C-scope の warn。正しい指摘で、設計が逸脱を選んだ：Keycloak が外せない scope=openid を判断に使わない。design.md の 6.） |
| L12 | 同じ問いが `answers` と `does_not_answer` の両方にある。questions.yaml の `not_this` で取り違えやすいとした 2 つの問いに、同じクレームで答えている（`act` と Txn-Token、`sub` と `act` の取り違え）。入れ子の act の下の行（`path` に act が 2 つ以上。名前は問わない：`act.act`・`act.act.sub`）を「誰が代理して実行しているか」（q-actor）の答えにしている。`not_this` は片方向だけに書かれていても対として見る。入れ子の act の下の採用の行に、認可の判断に使う宣言（`usage` が authz・identifier、または `enforced_at`）がある（入れ子の act は監査の記録としてだけ扱う）。**見るのは、入れ子の act を別の行（path に act が 2 つ以上）にした書き方だけ**で、その書き方は L1b（同じ名前の行）にも当たる。実際に起きやすい、`enforced_at` の check やホップの `validates.checks` の文に入れ子の act を書く形は、下の「締めくくりの規則」の L12（文の部分、warn）が見る（`templates/review/triage.yaml` の案 N24。#12 の正解 A01）（req:p02-delegation-client.R1 req:p05-confused-deputy.R2 req:p06-audit-trail.R2 req:p10-four-questions.R6 req:p10-delegation-chain-depth.R4） | error | RFC 8693 §4.1（最も外側の act だけが今の代理者）、slide:p05-one-request-carries | `test:negative_tests#nested-act` | 5（同じ問いの両方・not_this の部分。入れ子の act の部分は該当の行がなく 0）／0／0／0 |
| L13 | `catalog_answers.yaml` の `questions` に、問いの一覧（`templates/registry/questions.yaml` の questions、11 問）のそれぞれが要るか（`needed`）の回答がない。不要とした問いに理由がない。要るとした問いに、答える仕組み（その問いを `answers` に持つ採用のクレームか、クレームでない仕組みの `channel`）が 1 つもない。利用者（q-sub）と呼び出し元（q-agent）の両方が要るのに、片方に答える採用のクレームのどれにも `enforced_at` がない（下の「締めくくりの規則」、warn）（req:p05-one-request-carries.R4） | error | slide:p05-one-request-carries、#11 の「問い × 仕組み」 | —（設計の網羅。実行テストはない） | 11／1（`questions` の節が無い）／0／0 |
| L14 | 草案に依存する行（`refs` が draft-…-NN・preview を指す、草案が定めるクレーム txn・tctx・req_wl・purp・azd・status など、草案のトークン Txn-Token・ID-JAG・状態リストに載る）に `spec_version` か `revisit_trigger` がない。草案の purp・azd に依存している。草案の種別を採用したのに、版付きの草案の参照か `revisit_trigger` がない（req:p06-transaction-tokens.R8 req:p08-revocation-propagation.R6 req:p10-vendor-features.R2 req:p03-keycloak-aud-lightweight.R6） | warn | slide:p10-guidance-standards（草案を必須と書かない）、slide:p03-keycloak-aud-lightweight（preview の機能） | — | 0（草案に依存する行がない）／0／—／0 <!-- req:p03-recent-changes.R2 --> |

重大度は意味の規則と同じ決め方です（シナリオ A で機会が 1 以上、error の部分で誤検知 0 のものだけ error）。L14 は #18 の本文が warn です。L11 の ASVS の部分（warn）は、シナリオ A の 1 件が正しい指摘で、設計が逸脱を選んだものです。逸脱を記録する欄（L27 の却下の行に当たるもの）がまだないので、error に上げず warn に留めます（欄は別の PR で作る）。L11 の tctx の部分と L12 の入れ子の act の部分は、シナリオ A に該当の行がなく機会 0 です（落ちる例のテストだけ）。

カタログそのものの検査（列、種になる一覧との差集合、主体の状態の行列、`sources.md` の件数）は、設計書ではなくカタログの検査なので `tools/catalog_check.py` に分けました（#2）。R3 はその `closure()` を、R2・R4 は `_weak_reason()` を、R4 は `seed_items()`・`STATES`・`LAYERS`・`RESULTS` を使います。

## 締めくくりの規則（2026-12-19。`tools/claim_lint/closeout.py`）

対応表の core の要件を閉じるために足した規則です（`research/template-design/core-misc.md`）。ほかの規則のファイル（`semantic.py`・`purpose.py`）には手を入れず、規則ごとに別の関数にしました。**すべて warn で入れました**（新しい規則は warn から。#73 の先例。error に上げるのは次のメジャー版）。採否は人に尋ねず、誤検知を測って決めました：記入例 A・B、パイロット B・C（凍結の記録。`frozen_designs.yaml`）、較正の 8 つの設計書（`tools/calibration_check.py`）の計 12 件に流し、正しい設計（記入例・パイロット・対照）で出たら直すか捨てる。ほかの規則と同じく宣言だけを見ます。受け手が実際にそうしているかは #8 の実行テストで確かめます。

| ID | 内容 | 重大度 | 根拠（版付き） | 12 件での機会／指摘／誤検知 | 限界 |
| --- | --- | --- | --- | --- | --- |
| L12（文の部分） | 受け手の照合の文（`enforced_at[].check`、ホップの `validates.checks`）が入れ子の act（`act.act`・「内側の act」・「入れ子の act」・「その内側が／の」）を書き、同じ文（「。」か改行まで）に、拒否する・判断に使わない語（拒否・使わない・照合しない・記録だけ・監査だけ など）が無い（triage.yaml の案 N24）（req:p02-delegation-client.R1 req:p05-confused-deputy.R2 req:p06-audit-trail.R2 req:p10-four-questions.R6 req:p10-delegation-chain-depth.R4） | warn | RFC 8693 §4.1（入れ子の act は情報で、アクセス制御には最も外側の act だけを使う） | 1085（照合の文のある行とホップ）／3（記入例 B の H15〔直した〕、較正の seeded-a の C-act と H11〔正解 A01〕）／0 | 文を読む規則で、言い換え（「2 段目の代理者」など）はすり抜ける。拒否の語が同じ文にあれば、入れ子の act を判断に使っていても黙る |
| L13（両方の ID の部分） | `questions` で q-sub と q-agent の両方を要ると答えたのに、片方に答える採用のクレームのどれにも `enforced_at` がない（req:p05-one-request-carries.R4） | warn | NIST SP 800-228 REC-API-12（呼び出し元のサービスと利用者のそれぞれの ID で認可する）、slide:p05-one-request-carries | 12（両方を要るとした設計書）／0／0 | 呼び出し元を mTLS（クレームでない仕組み）で確かめる設計は見ない（`channel` の中身を読まない）。`enforced_at` の check の中身も読まない |
| L24 | 識別子（`usage: identifier`、または `identifier_properties` がある）か、金額・口座（`data_category` が user.financial の下）の採用のクレームの `type` が number・integer（req:p11-pre-add-questions-1.R8） | warn | RFC 8259 §6（2^53 を超える整数は実装の間で正確に扱えない）、slide:p11-pre-add-questions-1（問 8） | 48／0／0 | オブジェクトの中の項目（`properties` の下の金額）は見ない（較正の A07 は見逃す）。時刻・真偽・複数値の型（計画の題の残り）は R1 と L1 に任せる |
| L34 | 設計が定めるクレーム（`idp_defined` でも `registered_ref` でもなく、`decision` が既定どおりでもない）で、その IdP が出す種別に載るものの名前が、IdP の予約の名前・接頭辞か予約の名前空間と衝突する（`tools/claim_lint/idp_reserved.yaml` の `idps` と `l34_only`。出典と確認日つき）（req:p11-pre-add-questions-1.R4） | warn | Amazon Cognito Developer Guide の pre token generation（2026-11-23 に確認）、Auth0 Docs「Create Custom Claims」の General restrictions・Namespaced guidelines（2026-12-19 に確認） | 4（Auth0 の設計書 2 件の行）／0／0 | 一覧を一次資料で読めた IdP だけ（Cognito・Auth0）。Keycloak・Entra・Okta は一覧が無く、見ない。受け手の基盤（API ゲートウェイなど）の予約名も見ない |
| L41 | `kind` が service・entry のホップが、上流のホップと同じ種別（Txn-Token を除く）を運び、そのホップから交換・作り直しが始まらず、受け手が交換・作り直しの担い手（`exchanger`）でもない（req:p12-antipatterns-2.R6 req:p12-review-viewpoints.R8） | warn | RFC 9700 §2.3（AT の権限を宛先ごとに絞る）、RFC 8693 §2.1（交換の要求で宛先を audience・resource で指定する）、slide:p12-antipatterns-2 | 21（上流と同じ種別を運ぶホップ）／4（seeded-a の H12・H13〔A09〕、seeded-b の H5・H21〔B02〕）／0（最初の版は対照 B の H4・H5〔STS へ subject_token として渡す〕で出たので、受け手が交換の担い手なら黙るように直した） | 同じ種別でも、aud が変わらない同じ受け手の中の転送か、宛先の違う転送かは区別しない（ホップの `aud` を比べない）。上流のないホップ（`upstream` が空）は見ない |
| L45 | 採用のトークン種別の `log_policy` が「記録する」（トークン全体をログに残す）（req:p12-antipatterns-2.R8 req:p12-review-viewpoints.R17） | warn | NIST IR 8587 §5.3.1.7、slide:p12-antipatterns-2 | 144／0／0 | 宣言だけを見る。ログの出力設定（実際に Authorization ヘッダーを出していないか）は読まない（L6 と同じ限界） |
| L60 | 制限のクレーム（`restrictive: true`。知らない受け手が無視すると権限が広がる）に、読む受け手がいない、受け手に `enforced_at` がない、または `on_missing` が拒否でない（req:p11-pre-add-questions-2.R7） | warn | RFC 7519 §4（知らないクレームは無視してよい。だから制限のクレームは無視されると危ない）、slide:p11-pre-add-questions-2（問 19） | 0（`restrictive` は 2026-12-19 に足した列で、まだどの設計書も使っていない）／0／— | 機会 0 なので誤検知は測れていない。落ちる例と通る例のテストだけ（`tools/tests/test_claim_lint_closeout.py`） |
| L61 | 発行の設定（Keycloak のマッパー）が出すクレームが、台帳でその種別に載せると宣言していない、または却下したクレーム。**`python tools/claim_lint drift` の D1 が実装**（`tools/claim_lint/DRIFT.md` の 3.）（req:p12-review-viewpoints.R3） | error（任意のスコープは warn。D1 のまま） | `DRIFT.md`、slide:p12-review-viewpoints（定義：台帳に登録したか） | シナリオ A の取り込み（`DRIFT.md` の 5.）で 0。マッパーを足すと出る（`test_claim_lint_drift.py` の `test_added_mapper_is_detected`） | Keycloak だけ。読めないマッパー（スクリプト・拡張）は D12 の warn で、中身は見ない。ほかの IdP のフックは見ない |

正しい設計（記入例 A・B、パイロット B・C、対照 A〜D）での誤検知は 0 件でした。記入例 B の H15 の 1 件は正しい指摘で、記入例を直しました（「内側の act は監査の記録だけで、認可に使わない」。レビューの記録の H15 の印は「前回の確認から変更あり」になる）。較正の seeded の 6 件は種にした誤り（A01・A09・B02）に当たり、`calibration_check.py` の `LINT_LATER` に足しました。パイロット B・C には新しい指摘が無く、`frozen_designs.yaml` は変えていません。

## core-6 の 2 回目（2026-12-19。`tools/claim_lint/pass2.py`・drift の D15）

#6 の core の要件のうち、1 回目（`research/template-design/core-6-rules.md`）で未着手に残った 22 件を閉じるために足した部分です（決め方と測った値は `research/template-design/core-6-pass2.md`）。反例が自由記述にしか書けなかった要件は、台帳・目録・ホップに**任意の列**を足して判定できる形にし、その列を読む部分を足しました。**すべて warn**（新しい部分は warn から。#73 の先例）。足した列は任意で、列が要る行に無ければ書くよう求めます（#73・#104 の先例。そのときの文の末尾は「core-6 の 2 回目で足した任意の列。書けばこの指摘は消える」）。各部分は上の表の規則の行に属し、指摘の `part` に部分の名前が入ります。

| 部分 | 読む列 | 内容 | 根拠（版付き） | 12 件での機会／列が無い／設計への指摘／誤検知 | 限界 |
| --- | --- | --- | --- | --- | --- |
| `L37.absent_effect` | `claims[].absent_effect` | 無いときに拒否しない認可のクレームの、無いときに許すことが grants_default・grants_all（fail-open）。列が無ければ求める | slide:p04-absent-null-false-empty、slide:p03-custom-claim-injection | 22／19／0／0 | 宣言だけを見る。受け手が実際に fail-closed かは #8 の負のテスト（test:negative_tests#missing-required-claim） |
| `L37.db_only` | `enforced_at` | テナントのクレームを照合するのがデータ層（DB）だけ | slide:p07-data-layer-checklist（項目 10） | 46／—／0／0 | DDM・RLS の中身は読まない |
| `L9.tenant_filter` | `hops[].tenant_filter` | DB の接続で行を絞るテナントが、要求の引数・BYPASSRLS のロール・テナントの束縛でないクレーム・受け取らないトークン・（Txn-Token を受けるのに）AT から来る | PostgreSQL 19 の CREATE ROLE（BYPASSRLS は「すべての RLS のポリシーをすり抜ける」）・§5.10、slide:p03-entra-oid-tid、slide:p06-flow-browser-to-db | 9／8／0／0 | SQL・ポリシーの中身は読まない。宣言と実装の一致は #8 |
| `L3.match_key` | `enforced_at[].key`、`added_claims[].from`、`tenant_binding.claim` | 保存データを引くキー・テナントを決める値が、変わりうる値か台帳に無い | slide:p04-immutable-identifiers、slide:p06-flow-multitenant-saas | 43／—／0／0 | `key` を書かない設計は、照合の文（`check`）の語から推すだけ |
| `L4.writer_ref` | `authoritative_writer[].writer_ref`・`modifiers[].writer_ref` | 組織のクレームを、組織の発行者（catalog_answers の idp、交換の担い手、入口）でないサービスが書く。列が無ければ求める | slide:p04-single-issuer、slide:p06-flow-multitenant-saas | 38／23／0／0 | 発行者の名前は設計書の宣言から集める。実際の書き込み権限（IdP の管理 API の権限）は見ない |
| `L43.hop_transport` | `hops[].transport` | Txn-Token を運ぶホップの運搬が txn_token_header でない | draft-ietf-oauth-transaction-tokens-11 §12（Authorization ヘッダーを使ってはならない）・§12.1 | 0／—／—／— | 機会 0（列を使う設計書がまだ無い）。テストの fail・pass の例だけ |
| `L43.embedded` | `claims[].embedded_token` | Txn-Token に載るクレームの値がアクセストークン | draft-ietf-oauth-transaction-tokens-11 §13.4 | 0／—／—／— | 同上 |
| `L17.accepts` | `hops[].validates.accepts` | 1 つの検証が種類（kind）の違うトークンを受ける。種類の違うトークンを受けるサービスのホップに列が無ければ求める | RFC 9068 §4（typ が at+jwt でなければ拒否）、RFC 9701 §5・§8.1、draft-ietf-oauth-transaction-tokens-11 §13.13 | 18／13／0／0 | 検証の部品の実装（typ を見るか）は #8（test:negative_tests#typ-wrong） |
| `L8.issuer_down` | `token_types[].on_issuer_unavailable` | 内部で作るトークンの発行者が止まったときの経路が無い。縮退の経路が利用者を署名の無いヘッダーで運ぶ | slide:p06-header-forwarding、slide:p06-flow-checklist（項目 8） | 16／11／0／0 | 宣言だけ。障害時に実際にどう動くかは見ない |
| `L6.trace` | `integrity_until[].place: trace` | 利用者に関わるクレームをトレースの文脈に写す | W3C Trace Context（2021-11-23 勧告）§6・§6.2（tracestate に個人を識別できる情報を入れてはならない） | 0／—／—／— | `place: trace` を書かない設計は見ない（写していることを宣言しない限り分からない） |
| `L16.ad_receivers` | `value_vocabulary.consumers_by_value` | authorization_details の type が 2 つ以上なのに type ごとの受け手が無い。ホップで受け手が読まない type を渡す | RFC 9396 §9.1（宛先に絞って入れることを推奨）・§13 | 8／2／0／0 | 交換の前のホップ（交換で絞る）は見ない。受け手をサービスの名前に解決できないホップは見ない |
| `L18.by_consumer`（info） | `consumers` | 受け手ごとの、読む廃止予定・廃止のクレームの数 | slide:p11-audit-metrics | 2／—／2（記入例 B の gateway・payroll）／0 | 台帳の宣言から数える。宣言が実際と合うことは test:consumer_contract#declared-reads |
| drift の D15 | Keycloak のユーザープロファイル | 本人が編集できる属性を、マッパーが authz・identifier のクレームに写す（`tools/claim_lint/DRIFT.md`） | Keycloak 26.8 Server Administration Guide（User Profile：permissions の edit、Unmanaged Attributes） | シナリオ A の取り込みで 0 | Keycloak だけ。エクスポートにユーザープロファイルが無い（Keycloak の既定）ときは判定しない |

12 件（記入例 A・B、パイロット B・C、較正の 8 つ）での「列が無い」は、すべて正しい設計の不足ではなく、後から足した列が書かれていないことの指摘です（#104・#118 と同じ扱い）。記入例 A・B は列を書いて 0 件にしました。パイロット B は凍結の記録なので、`frozen_designs.yaml` の `rules_not_run` に部分の名前（`L37.absent_effect`・`L4.writer_ref`・`L8.issuer_down`）を書きました（`rules_not_run` は規則の ID のほかに部分の名前も受け付けるようにした）。較正の 8 つは `calibration_check.py` の `PASS2` に記録しました。**設計そのものへの指摘は 0 件で、誤検知も 0 件**です。裏返すと、較正の種の誤りを新しい部分で拾えたものもありません（列を書いていない設計では、列が無いことしか言えない）。

## 網羅の規則の入力（`catalog_answers.yaml` の節）

キーの名前と値の型は `templates/registry/catalog_answers.schema.json`（#104）で決めていて、claim_lint の SCHEMA とエディターが検査します（キーと型だけ。回答の有無・値・理由の長さは下の規則が、規則の ID と重大度つきで出す）。

```yaml
idp: {name: keycloak, version: "26.8"}       # R3・R3b・R2（Lite の引き継ぎ）。カタログにない IdP は enumerable・trigger_list
# IdP が複数なら配列（#58）。要素に、その IdP が出すトークン種別を書く。R3・R3b・L2・L27・L74 が IdP ごとに見る：
# idp:
#   - {name: keycloak, version: "26.8", token_types: [KC_AT, ID_TOKEN]}
#   - {name: entra, version: "v2.0", token_types: [ENTRA_AT, ID_TOKEN]}
#   - {name: org-sts, kind: self_built, token_types: [INT_AT], trigger_list: [...], trigger_list_source: {document: "…", verified_on: "…"}}
answers:
  - {event: I04, answer: 対象外, inherit: idp-default, setting_checked: "…"}   # Lite だけ（下）
  - {event: I25, answer: 該当, token_types: [AT], note: "…", hook_checked: "…"} # hook_checked は R3b の unknown を info にする
                                                # IdP が複数なら hook_checked: {auth0: "…"}（IdP ごと）か、IdP の名前を含む文
subject_states:                               # R4
  unused_layers: {Logout Token: "使わない理由"}
  states:
    subject-states/suspended:
      AT: {result: 失効, basis: "この設計の対策（台帳・目録の ID）。対策が無く行列と同じ結果なら、許す遅れ"}   # 対策の後の結果
pairwise:                                     # R6
  subject_kinds: {利用者: {answer: 該当}, ワークロード: {answer: 対象外, reason: "…"}, システム: {answer: 対象外, reason: "…"}}
  combinations:
    - {subject: 利用者, event: I01, stage: ①, note: "検討したこと"}
outside_enumeration:                          # R9
  answer: "何を探して、何が無かったか（見つかったか）"
  respondent: "…"
  date: "2026-11-22"
  searched: ["見た資料・図", "…"]
  found: [{name: "…", handled_as: "…"}]
accepted_warnings:                            # ACCEPT（#59）。直さずに残す warn と理由。error は書けない
  - {rule: L69, target: C-groups, reason: "この設計で受け入れる根拠（10 字以上）"}
```

記入例は `templates/examples/scenario-a/catalog_answers.yaml` です。

## Lite の既定の回答の引き継ぎ

#4 の改訂（縮小 Lite。`research/template-design/gate1.md` の 10.）に合わせました。`--profile lite` のときだけ、「対象外」の回答に `inherit: idp-default` と `setting_checked` を書けば、`assumption`・`breaks_when` を省けます。`setting_checked` には、どの設定を、どこで、いつ確かめたかを書きます。

- **引き継げるイベント**：カタログの行の `idp.<IdP>.lite_inherit: true` の印があるものだけです。Keycloak の I03・I04・I05・I07 に付けました。gate1.md の 10. の「引き継ぐ」4 件で、どれもクライアントの設定のスイッチ 1 つで止めていて、指摘が出ていません。I03 はクライアントポリシーの executor で、`stop_setting` の `scope` は realm です。それでも gate1.md の分類に合わせました。
- **手で書くイベント**：印のないイベントは手で書きます。
  - 指摘が出た行（I06・I09・U07・U10 など）
  - レルム・クライアントの既定に依存する行（I08）
  - 利用イベント（U05・U08 など）
  - Auth0 の行（gate1.md の分類がない）
  - カタログの IdP でない IdP
- **`setting_checked` の検査**：カタログの `stop_setting.setting` の英字の語（6 字以上）のどれかを含むことを求めます。例：I04 なら Direct か Grants。
- **Full では**：`inherit` を書くと R2 の error です。

PR #33 の独立点検より前は、`stop_setting.scope == client` で判定していました。そのため I08 が引き継げ、I03 が引き継げない、という #4 と逆の結果になっていました。印は `catalog_check` が確かめます（`true` だけ、`stop_setting` のある発行イベントだけ）。新しく「指摘が出た行」が見つかったら、印を外します。「指摘が出たか」は機械では判定できません。

## R6 の証拠の状況

R6 の目標（2 因子の組をすべて一度は検討する）は、組み合わせテストの知見を設計の検討に当てはめた筆者の提案です（tracking #17）。根拠は NIST の組み合わせテストの研究だけで、それもソフトウェアの障害についてのものです。NIST が示す 10 種類のアプリケーションのデータでは、2 因子までの組み合わせで起きた障害の割合はおおよそ 47%〜97% と幅があります（グラフからの読み取り。[NIST ACTS](https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software/combinatorial-methods-in-testing/interactions-involved-in-software-failures)。`research/template-design/report.md` の訂正）。設計の想定漏れを pairwise でどれだけ拾えるかは、測っていません。そのため R6 は warn にとどめ、昇格もしません。対象は設計書が「該当」と答えた主体と発行イベントだけなので、答えなかった主体・イベントの漏れは R2 と R9 で拾います。

## 重大度の決め方と、シナリオ A での誤検知の数

新しい規則は warn から始め、#17 の表が error としていて、シナリオ A（`templates/examples/scenario-a`）で誤検知が 0 件のものだけを error にしました（2026-11-22 に測定）。測り方：規則を足した直後に、記入例に手を入れずに実行し、出た指摘を 1 件ずつ「正しい指摘（記入例に欄が無い・値を確かめていない）」か「誤検知」かに分けました。その後、記入例に欄を足して再び実行しました。

| 規則 | 足した直後の指摘 | 誤検知 | 欄を足した後 | 重大度 | 理由 |
| --- | --- | --- | --- | --- | --- |
| R2（中身の検査を足した） | 0 | 0 | 0 | error（既存。下げない） | 対象外 49 件のすべてが新しい検査を通った（I34 を足した後は 50 件） |
| R3 | error 1（`idp` がない） | 0 | info 1 | error | 正しい指摘。シナリオ A で動いたのは Keycloak の分岐だけ。測ったときは一覧なしの分岐で、独立点検の後は一覧ありの分岐（`keycloak-grant-types`）。**Auth0・Cognito・文書で未確認・一覧が存在しないの分岐は、どの設計書でも測っていない**（テストの例だけ） |
| R3b | warn 1（`idp` がない） | 0 | warn 2（I25・I26 が unknown） | error（no）・warn（unknown） | unknown の 2 件は正しい指摘（カタログで確かめていない）。**`no` の分岐はシナリオ A で一度も動いていないので、誤検知は測っていない**（機会が 0 回）。また、最初の実装は Keycloak の `typ`（IdP 自身が書く protocol のクレーム）を独自クレームに数え、2 件の指摘に並ぶクレームの一覧を誤らせた。指摘そのものは正しかったので誤検知には数えず、「指摘の中身の誤り 1 件」として記録する。定義は直した |
| R4 | error 1（`subject_states` がない） | 0 | 0 | error | 正しい指摘。欄を足した後の 35 セル＋使わない層 2 つで誤検知 0 |
| R6 | warn 1（`pairwise` がない） | 0 | info 1 | warn | 上の「R6 の証拠の状況」により上げない |
| R9 | error 1（`outside_enumeration` がない） | 0 | 0 | error | 正しい指摘。独立点検の後に足した検査（日付、仮の値、具体的な出どころ）でも、シナリオ A の回答は通った |
| R10 | 0 | — | 0 | warn | **測っていない**。測った日は、どの期限（2027-02-20）より前だった。期限切れは出どころの見直しの合図で、設計書の誤りではない |

シナリオ A は 1 件だけなので、誤検知 0 件は弱い証拠です。ほかの設計書で誤検知が出たら、規則を直す PR を出します（error の抑止はしない）。

## R1 の必須の列

| 行の種類 | 必須の列 |
| --- | --- |
| すべてのクレーム | `id`・`name`・`decision`・`rationale`（R1 は、空白だけの文字列と、空白だけの要素しかない配列を空とみなす） |
| `採用`・`既定どおり`（トークンに載せる行） | 上に加えて `namespace`（最上位は `null`）・`type`・`shape`・`description`・`not_meaning`・`usage`・`issuers`・`authoritative_writer`・`issue_events`・`consumers`（読む受け手がいなければ `[]`）・`carried_in`・`on_missing`・`max_bytes`（配列は `max_items` も）・`overflow_strategy`・`pii_category`・`log_policy`・`owner`・`source_system`・`volatility`・`propagation_delay`・`status`・`data_category`・`confidential_from`（改ざん防止だけで足りるなら `[]`。v1 で足した） |
| `採用`・`却下` | `refs`・`assumption`・`revisit_trigger` のうち 2 つ以上（#3 の「判断」の区分） |
| トークン種別 | `id`・`kind`・`decision`・`rationale`・`format`。`採用`・`既定どおり` は `purpose`・`issuer`・`holder`・`max_lifetime`・`stored_at`・`transport`・`revocation`・`visible_to`（RT とセッションは `idle_timeout` も）。JWT はさらに `typ`・`alg_allowlist`・`issuers`・`key_rotation`・`jwe`（使わないなら `{used: false}`。v1 で `visible_to`・`jwe` を足した）。ヘッダー（Authorization・Cookie）で運ぶ JWT は `size`（R8 の入力） |

`--profile lite`（縮小 Lite。`research/template-design/gate1.md` の 10.、#4）では、上の表から次を減らします（`core.py` の `LITE_GENERATED`・`LITE_UNREAD_KEEP`）。台帳の README の 2.「縮小 Lite の印」と同じ規則です。**列を減らす規則は、縮小 Lite（`claim_lint --profile lite`）だけのものです。Full（`--profile` を付けない）では、既定どおりで `consumers: []` の行にも、トークンに載せる行の必須の列をすべて書きます。**

| 行の種類 | Lite で必須にしない列 |
| --- | --- |
| `採用`・`既定どおり`で、`consumers` が空でない行 | 生成する列：`issue_events`・`propagation_delay`・`status`・`issuers`（IdP モジュール・カタログ・`token_types`・既定の状態から生成する）。単一値（`shape` が `array` でない）の `overflow_strategy`（既定は上限で固定） |
| `既定どおり`で `consumers: []` の行（IdP が出すが誰も読まない行） | `namespace`・`type`・`shape`・`max_bytes`（配列は `max_items` も）・`pii_category`・`carried_in`・`data_category`・`confidential_from` だけを必須にし、ほかの載せる行の列は求めない（R8 の計算と判断に要るものだけ） |
| トークン種別の `却下` の行 | 変えない（`kind`・`decision`・`rationale` に加えて、スキーマが `format` を求める） |

スライド 134（slide:p11-registry-fields）の 12 の項目は、載せる行の必須の列に入っています。項目と列の対応は `templates/registry/README.md` の「スライド 134 の 12 項目と台帳の列」にあります。12 番目の「変更履歴」は列ではなく Git の履歴で持ちます。

## R8 の計算

JWS（コンパクト形式）のエンコード後の長さを、宣言の値から計算します（`tools/claim_lint/r8.py`）。

```
最悪のサイズ = ceil(4/3 × ヘッダー) + ceil(4/3 × ペイロード) + ceil(4/3 × 署名) + 2（ドット 2 つ）
              Authorization の Bearer で運ぶなら + 7（"Bearer "）
```

- `ceil(4n/3)` は、n バイトを base64url（パディングなし）にした長さです（RFC 7515 §2、RFC 4648 §5）。
- ペイロードは、載る全クレームの JSON（空白なし）の UTF-8 のバイト数です。文字列は `max_bytes`＋引用符 2、数値は `max_bytes`（桁数）、配列は `2 ＋ max_items × 要素 ＋（max_items − 1）`、メンバーは `キー（引用符つき）＋ コロン ＋ 値`、オブジェクトは `2 ＋ メンバー ＋（メンバー − 1）`。`namespace` の付いたクレームは、名前空間の名前をキーにした 1 つのオブジェクトにまとめます。
- ヘッダーは、`size.header.params` から同じ規則で計算し、`serializer_extra_bytes`（発行者の JSON の書き出しが足す空白）を足します。Keycloak 26.8.0 では 4 バイトでした（見本トークンの実測。`research/template-design/gate1.md`）。
- 署名の長さは、HMAC は RFC 7518 §3.2、ECDSA は RFC 7518 §3.4、RSA（RS・PS）は鍵の長さ（RFC 8017 §8.1.1・§8.2.1）、Ed25519 は 64 バイト（RFC 8032 §5.1.6）です。
- 経路の上限は `tools/claim_lint/path_limits.yaml`（一次資料で確かめた値だけ）か、根拠つきでその場に宣言した値です。確かめていない値は既定に入れません（`research/template-design/unverified.md` の V01〜V04）。
  - `header_field` の上限（nginx・Apache httpd・HTTP.sys の MaxFieldLength）とは、`Authorization: Bearer <トークン>` の行（ヘッダー名を含む）を比べます。ヘッダー名を数えるのは保守側に倒した読み方で、各サーバーが数えるかは確かめていません（筆者の提案。tracking #16）。
  - `all_headers` の上限（Tomcat・Node.js・HTTP.sys の MaxRequestBytes）とは、上の行に `size.other_headers_bytes`（要求行とほかのヘッダーの見積もり）を足して比べます。宣言がなければ error です。
  - HTTP/2・HTTP/3 の圧縮による割り引きはしません（V03）。

| 判定 | 条件 |
| --- | --- |
| error | 最も厳しい上限を超える。配列に `max_items` がない（値域が無制限）。配列に `overflow_strategy` がない。載る行に `max_bytes` がない。`carried_in` のトークン種別が目録にない。経路の上限が既定の一覧にも宣言にもない。署名の長さが決まらない |
| warn | 最も厳しい上限の 75% を超える（report Q9 は 50〜75% としている。上の端を使った。筆者の提案、tracking #16） |
| info | 計算の結果。同じクレーム（`usage` が protocol でないもの）が 2 つ以上のトークン種別に載る（重複の候補）。ID トークンと AT の両方の仕様が定める登録名は数えない（#6。下の「R8 の info の見直し」） |

`overflow_strategy` に切り詰め（truncate）は書けません（スキーマの列挙にない）。error のメッセージは「載せるか、問い合わせるか」（slide:p04-carry-or-query）へ誘導します。軽量アクセストークン（Keycloak）は、解決策として誘導しません。

### 限界

R8 は宣言の値を信じます。宣言と実際の発行のずれは、見本トークンとの照合（`tools/tests/test_claim_lint.py` の golden）と、発行されたトークンの計測で補います。配列は `max_items × max_bytes` で数えるので、要素の長さがばらつく配列では実際より大きく出ます（安全側）。

## 台帳 v1 の値の規則（#3。`tools/claim_lint/registry_rules.py`）

台帳 v1 の任意の列は、書かなくてもどの規則も出さないものがありました（`research/template-design/trace-3.md` と、その点検 `research/reviews/trace-3-2026-12-19.md`：任意の列だけでは書き手が決めない、スキーマの説明は検査ではない）。core の要件のうち、宣言の値で決められるものを、次の 4 つの規則にしました。**どれも warn で入れます**（台帳の版 0.3.0 のマイナーの追加。#73 の前例どおり、error にするのは次のメジャーの版で、誤検知の記録を見て決める）。測った誤検知と、測って落とした検査は `research/template-design/core-3-registry.md`。仕様の文は一次資料で確かめ、節を書きました。

| ID | 内容 | 重大度（Full／Lite） | 根拠 |
| --- | --- | --- | --- |
| R11 | 鍵の切り替え（`token_types` の `key_rotation`・`unknown_kid`）の値。(1) `retire_after_seconds` が、その種別の受け入れの上限（`max_lifetime`＋`max_clock_skew`）より短い（古い鍵で署名した有効なトークンを拒否する）。(2) `publish_before_use_seconds` が、受け手の取り直しの間隔（`jwks_cache_ttl` と `unknown_kid.refetch_min_interval_seconds` の小さいほう）より短い（新しい鍵を受け手が知る前に署名する）。(3) `publish_before_use_seconds` も `retire_after_seconds` も 0（ただし、鍵を IdP の製品が切り替える種別は見ない：その種別のどの発行者も `idp` の要素で `kind: self_built` でない）。(4) `unknown_kid.refetch_min_interval_seconds` が 0（知らない kid で毎回取り直す。間隔の下限が無い）。クライアントが作る JWT（`dpop_proof`・`client_assertion`・`jar_request_object`）は見ない。**見ないこと**：鍵を共有する別の種別の上限（行ごとに見る。`jwks_uri` でまとめると対照の設計で誤検知が出た）、`on_fetch_failure` の値（対照の設計で 19 件の誤検知が出たので落とした） | warn／warn | OpenID Connect Core 1.0 §10.1.1（知らない kid で jwks_uri を取り直す、鍵は足してから使う、外した鍵も一定期間残す）、slide:p01-key-rotation-jwks <!-- req:p01-key-rotation-jwks.R4 --> |
| R12 | 種別ごとの必須の形。**JWT の AT**（`kind: access_token`）：`typ` が `at+jwt` でない（RFC 9068 §2.1・§4）、`required_claims` が無い、§2.2 の REQUIRED（iss・exp・aud・sub・client_id・iat・jti）のどれかが `required_claims` にも台帳の却下の行（逸脱の記録）にも無い（client_id は「azp で代えない」を添える。`audience_claim` を宣言した種別は aud の代わりにそれを数える）。`typ` が `at+jwt` の種別の必須は L27 が見るので、ここでは typ だけを見る。発行するどの IdP も typ を選べない（`idp_claims.yaml` の `at_typ_selectable: false`：Entra・Cognito）なら typ は info、逸脱を却下の行に記録した必須も info。**Txn-Token**（`kind: txn_token`）：§9.2 の REQUIRED（iat・aud・exp・txn・sub・scope・req_wl）が `required_claims` に無い。**JARM**（`kind: jarm_response`）：iss・aud・exp が無い、`max_lifetime` が 600 秒を超える。**SET**（`kind: security_event_token`）：`required_claims` に exp がある、か台帳の exp の行が SET に載る（RFC 8417 §2.2 は exp を NOT RECOMMENDED。残すなら `accepted_warnings` に理由を書く） | warn（固定の IdP と記録した逸脱は info）／同じ | RFC 9068 §2.1・§2.2・§4、draft-ietf-oauth-transaction-tokens-11 §9.1・§9.2、JARM（Final）§2.1、RFC 8417 §2.2、slide:p01-id-token-vs-access-token、slide:p02-registered-claims、slide:p02-delegation-client、slide:p06-return-results、slide:p02-keys-events-identity-assurance <!-- req:p01-id-token-vs-access-token.R3 req:p02-registered-claims.R6 req:p02-delegation-client.R6 req:p02-keys-events-identity-assurance.R7 req:p06-return-results.R3 --> |
| R13 | スライド 61（slide:p04-design-checklist）の答えを、採用した**組織の名前空間のクレーム**で求める（`templates/registry/README.md` の「スライド 61 の 13 項目と台帳の列」）。「既存」`prior_art_search`、「ツール」`consumer_access_path`（`consumers` の全員を覆う。全員が同じなら `consumer: "*"`）。`usage` が authz・identifier のときは、さらに「書き手」`provenance`、「比較」`value_normalization`（文字列のとき）、「欠落」`absent_semantics` の absent と null（配列なら empty_array、真偽値なら false も）。**値の語彙**：roles・groups・entitlements を `usage: authz` で使う行（名前空間の有無を問わない）と最上位の acr には `value_vocabulary` を求め、acr には値ごとの水準（`value_vocabulary.levels`）も求める。**決める列**：マルチテナント（L9 と同じ判定）の AT・内部トークン・Txn-Token に `signing_key_scope`、配列・オブジェクトのクレームをヘッダーに写す `forwarded_headers` に `encoding`、リフレッシュ（I02）に「該当」と答えた設計で、その発行の種別に載る独自クレーム（R3b と同じ定義）に `recompute_trigger`、失効を `ssf_caep` で受ける行に `correlate_by`（txn で同じ原因を相関するか） | warn／warn | slide:p04-design-checklist、slide:p02-check-before-creating、slide:p02-auth-strength-session、slide:p05-coarse-fine-layers、slide:p05-multitenancy、slide:p06-header-forwarding、slide:p06-issuance-hook、slide:p08-refresh-reevaluation、slide:p06-flow-partner-events。RFC 8417 §2.2（txn は関連する SET を相関する。OPTIONAL） <!-- req:p02-check-before-creating.R4 req:p04-design-checklist.R2 req:p04-design-checklist.R4 req:p04-design-checklist.R7 req:p04-design-checklist.R8 req:p04-design-checklist.R10 req:p02-auth-strength-session.R1 req:p05-coarse-fine-layers.R4 req:p05-multitenancy.R5 req:p06-header-forwarding.R6 req:p06-flow-partner-events.R7 req:p06-issuance-hook.R7 req:p08-refresh-reevaluation.R1 --> |
| R14 | 宣言の組み合わせから見える設計の誤り。(1) 配列の `typical_items` が `max_items` の 8 割以上（`max_items` が 10 以上のとき。集約の兆候。8 割と 10 は筆者の提案）。(2) `email_verified` を `usage` authz・identifier で使う（本人確認の意味で使わない。OpenID Connect Core 1.0 §5.1 の email_verified は、メールの持ち主の確認だけ）。(3) 名前空間の下に IANA の登録名と同じ名前を作り、`prior_art_search.nearest` にその名前が無い。(4) `usage: identifier` の型が number・integer（ID は文字列。2^53 を超える値は JSON の数値で桁を落とす）。(5) `overflow_strategy: 問い合わせに切り替える` のクレームで、`on_missing` が無視か `absent_semantics.absent` が無い（上限で消えたのを「所属なし」と読む）。(6) 製品の IdP が 2 つ以上で、受け手のいる `sub` を識別子に使い、組織の名前空間の変わらない ID（`identifier_properties.stable`）が無い。(7) AT の `aud` が 2 つ以上で、`issuance_profile.request_protection` に `resource_indicators` が無い（RFC 8707 §2：AS は示された resource に宛先を限るべき） | warn／warn | slide:p05-role-explosion、slide:p02-keys-events-identity-assurance、slide:p02-name-categories、slide:p04-design-checklist、slide:p03-entra-scp-roles-groups、slide:p02-user-identifier、slide:p06-flow-browser-to-db、RFC 8707 §2 <!-- req:p05-role-explosion.R4 req:p02-keys-events-identity-assurance.R5 req:p02-name-categories.R3 req:p04-design-checklist.R5 req:p03-entra-scp-roles-groups.R1 req:p02-user-identifier.R5 req:p06-flow-browser-to-db.R3 --> |

### 台帳 v1 の値の規則の限界

- どれも宣言を信じます。`key_rotation` の値と実際の鍵の切り替え、`typ` の宣言と発行されたヘッダーのずれは、見本トークンとの照合（drift・golden）で見ます。
- R13 は「答えがあること」を見ます。答えの中身が正しいか（`prior_art_search` で本当に探したか、`provenance` が本当か）は、レビュアーが観点書で見ます（`review:perspectives#design-checklist`）。
- R12 の JWT の AT の検査は、外部の IdP の AT を受けて作り直す設計（記入例 B の EXT_AT）でも出ます。受け手の契約を作り直した後の種別に置くなら、`accepted_warnings` に理由を書きます。
- R14 の (6) は、受け手が `sub` を IdP をまたぐ照合に使うかを読みません（受け手のいる識別子の `sub` があるかだけ）。(7) は宛先ごとの `authorization_details` の絞り込み（RFC 9396 §9.1）を見ません（ホップの `to` と受け手が結びつかない。案 N7）。
