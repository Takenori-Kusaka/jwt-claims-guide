<!-- template_version: 0.6.0 -->
# JWT クレームの設計書テンプレート一式

ガイド（JWT クレーム設計ガイド）に沿って、JWT のクレームの設計書を一通り書くためのテンプレートです。設計書は、ユースケースで答えるべき問いと信頼の境界から書き始め、発行方式とトークンを決めてから、その上に載せるクレームを書きます。分割の主軸は「主体 × フロー」（プロファイル）で、認可方式などは部品（モジュール）の判断表にしました（調査レポート Q3。`research/template-design/report.md`）。

**まだ最初の公開版ではありません。** 最初の公開版は `templates-v1.0.0` のタグで出します（#11）。それまでは列や形が変わることがあります。

- 初めての人は [GETTING_STARTED.md](GETTING_STARTED.md)（空の設計書を作り、判定・プロファイルの選択・最初の 3 欄の下書き・claim-lint の実行まで）
- 用語は [glossary.md](glossary.md)（ガイドと同じ訳語）

## 2 つの始め方

どちらも同じファイル（YAML と Markdown）を作ります。途中で行き来できます。

| 始め方 | 最初にすること | 向いている場合 |
| --- | --- | --- |
| **エディターで書く** | 設計書のエディター（https://takenori-kusaka.github.io/jwt-claims-guide/claims/ ）を開き、「空の雛形から始める」を押す。記入例は「サンプルを開く」で読める | まず試したい。Python を入れずに始めたい。書きながら検査の結果を見たい |
| **CLI で書く** | このリポジトリを clone し、`python tools/new_design.py designs/my-service` を実行する。手順は [GETTING_STARTED.md](GETTING_STARTED.md) | 自分のリポジトリで、PR と CI に載せて書きたい |

- エディターは、ブラウザの中だけで動きます。開いたファイルを外部に送信しません。書き終えたら、ファイルか zip で書き出します
- エディターで書いた設計書も、書き出した後は CLI で検査できます。CLI で作った設計書は、エディターの「フォルダを開く」で開けます
- 選んだプロファイルとモジュールの記入欄を足す操作（`new_design.py --use`）と、生成の節を埋める操作（`claim_lint render --write`）は、CLI で行います

## 約束の範囲

このテンプレートは「想定漏れが一切生じない」ことを約束しません（#11 の「約束の範囲」）。約束するのは次のことです。

- ガイドの全スライド（対応表 `trace/`）、発行・利用イベントのカタログ（`catalog/`）、主体の状態 × トークン・セッションの 3 つの軸の内側で、判断の未記入・理由の欠落・データ源の不明を claim-lint が機械で検出すること
- 軸の外の漏れは、カタログの外を問う欄（`outside_enumeration`）とレビュー（#5）で探すこと

## 一式の中身

| ファイル | 中身 |
| --- | --- |
| [00_core.md](00_core.md) | 設計書の本体（共通部分）。節の順と、Lite・Full の扱い |
| [claim_request.md](claim_request.md) | 共有クレームを足す前の 25 問（Lite でも必須） |
| [profiles/P1_human_web.md](profiles/P1_human_web.md) | 人がブラウザで使う Web（BFF とトークンを持つ SPA の判断表） |
| [profiles/P4_ai_agent_delegation.md](profiles/P4_ai_agent_delegation.md) | AI エージェントの委任（MCP の認可の必須チェック表） |
| [profiles/P5_internal_propagation.md](profiles/P5_internal_propagation.md) | 内部の伝搬（入口での変換・Txn-Token・サービス間） |
| [modules/M_token_validation.md](modules/M_token_validation.md) | トークンの検証（発行者・alg・typ・時刻・鍵のローテーション・JWKS のキャッシュ・共通の検証部品） |
| [modules/M_authz_pdp.md](modules/M_authz_pdp.md) | 認可の方式（RBAC・ABAC・ReBAC・併用、載せるか問い合わせるか） |
| [modules/M_sender_constraint.md](modules/M_sender_constraint.md) | 送信者制約（DPoP と mTLS、TLS の終端、nonce と jti、RT のローテーション） |
| [modules/M_multitenancy.md](modules/M_multitenancy.md) | マルチテナント（テナントの判定手段とデータ層の絞り込み） |
| [modules/M_privacy_minimization.md](modules/M_privacy_minimization.md) | 個人情報と最小化（個人情報保護法の判断表、監査ログ、保護の要件表） |
| [modules/M_data_layer.md](modules/M_data_layer.md) | データ層（DB の文脈を設定する主体、接続プール、誰として接続するか、RLS をすり抜ける主体） |
| [modules/M_idp_keycloak.md](modules/M_idp_keycloak.md) | Keycloak 26.8（契機・上限・書き換えられないクレーム・カタログの既定の回答） |
| [registry/](registry/) | 台帳のスキーマ（`claims`・`token_types`・`hops`）、問いの一覧、発行方式の効果（#3） |
| [catalog/](catalog/) | 発行・利用イベントのカタログ（#2） |
| [examples/](examples/) | 記入例。シナリオ A（Lite）、シナリオ B（Full。#4 の 2 つ目の PR）。エディターの「サンプルを開く」で読める：https://takenori-kusaka.github.io/jwt-claims-guide/claims/ |
| [review/](review/) | レビュー教材（#5）：観点書・判断の木・対比表・専門家に回す基準・手順・理由の採点基準・レポートの様式・レビュー後の欠陥の記録・指標 |
| [trace/](trace/) | ガイドのスライドとの対応表（#22） |
| [runtime/](runtime/) | 実行での照合の確認（#8）：拒否のテスト、交換で絞られているか、寿命と失効、受け手の契約テスト、見本のトークン。コードは `tools/runtime_tests/` |

P2・P3・P6 のプロファイルと、Keycloak 以外の IdP のモジュールは #21（後回し）です。

<a id="lite-criteria"></a>
## Lite と Full の判定

項目 ID：`template:README#lite-criteria`

次の 5 問に Yes／No で答えます。**1 つでも Yes なら Full** にします。答えは `catalog_answers.yaml` の `lite_criteria` に書き（#6 の L73 が `--profile lite` のときに確かめる）、設計書の冒頭にも写します。

| # | 問い（キー） | Yes の例 | No の例 | 根拠 |
| --- | --- | --- | --- | --- |
| 1 | トークンが信頼の境界を越えるか（`crosses_boundary`） | ① 取引先・別の組織のサービスにトークンが渡る ② 外部の IdP が発行したトークンを受け入れる ③ **組織の中でも、信頼しない部品にトークンが渡る**（第三者が作ったツールサーバー・プラグインなど、乗っ取りや悪意を前提に設計する部品） | ① 同じ組織が運用する BFF・入口・API だけがトークンを受け取る ② 別のチームのサービスに渡るが、同じ組織の検証の基準と運用の下にあり、信頼しない部品が経路にいない | slide:p07-trust-boundary、slide:p06-edge-exchange |
| 2 | マルチテナントか（`multitenant`） | ① 1 つの発行者・API が複数の顧客のテナントを扱う ② テナントごとに発行者（レルム）を分けるが、API は共通 | ① 1 つの組織の社員だけが使う社内システム ② 部署ごとに見える範囲を変えるが、顧客ごとにデータを分けるテナントは無い | slide:p05-multitenancy |
| 3 | 委任・トークン交換があるか（`delegation_or_exchange`） | ① エージェント・サービスが利用者の代理で API を呼ぶ（`act`） ② RFC 8693 のトークン交換 ③ 入口での内部トークンへの作り直し | ① BFF が、利用者のログインで得たトークンをそのまま API に渡す（交換も作り直しもしない） ② サービスやエージェントが自分の権限（client credentials）だけで呼び、利用者の代理をしない | slide:p10-agent-identity、RFC 8693 §2.1 |
| 4 | 新しい発行者か（`new_issuer`） | ① 組織で初めて使う IdP ② この設計のために作るトークン発行サービス（STS・TTS） ③ **発行者が既存か新設かを確かめられない**（要求に書かれていない。確かめるまで Yes とし、既存と分かったら見直す） | ① すでに別のシステムが本番で使っている IdP に、クライアントを足すだけ ② 既存の発行者の `iss` と署名鍵をそのまま使い、発行の種類（grant）も増やさない | slide:p04-single-issuer |
| 5 | 規制の対象か（`regulated`） | ① FAPI への適合が要る金融の API ② 医療の情報・要配慮個人情報を、クレームか承認の内容として運ぶ ③ **規制に当たるかを確かめられない情報を運ぶ**（例：振込先の口座番号。確かめるまで Yes とし、当たらないと分かったら見直す） | ① 適合を求められる規格・業界の基準が無い社内の業務システム ② 個人情報は社員の ID だけで、要配慮個人情報を運ばない | FAPI 2.0 Security Profile（Final）§5.3.2.1、slide:p09-checklist |

読み方の決まり（パイロットで書き手が迷った点。`research/template-design/pilot.md` の 6.）：

- 問い 1 の「境界」は、組織の境界ではなく**信頼の境界**です。組織が 1 つでも、信頼しない部品にトークンが渡るなら Yes です
- 問い 4 は、答えが分からないときは Yes にします。No と書くのは、既存の発行者だと確かめたときだけです
- 問い 5 も同じです。規制に当たるかを確かめられない情報を運ぶときは Yes にし、No と書くのは、当たらないと確かめたときだけです（#100）
- 例に無い場合は、どちらに倒したかと理由を `lite_criteria` の `reason` に書きます。迷ったら Yes（Full）にします
- **P4（AI エージェントの委任）を使う設計は Full です。P4 に Lite はありません**（#61。作成者が 2026-11-26 に決定）。AI エージェントの設計は、たいてい問い 1（信頼の境界）か問い 3（委任・交換）が Yes になります。信頼の境界を越えず、委任も交換も無いエージェントの設計（問い 3 の No の例 ②）は、P4 を使わず P5 で書きます。その設計は、5 問がすべて No なら Lite です。5 問そのものは変えていません

**判定と、書く欄と、検査の profile をそろえます**（#61）。扱いは次の 1 つだけです。

1. 5 問に 1 つでも Yes があれば Full です。Full の欄で書き、`--profile` を付けない claim_lint を error 0 にします
2. Yes があるのに Lite の欄で書いた設計書は、`--profile lite` の claim_lint が L73（warn）で知らせ、レビューの受け付け（`review/procedure.md` の段 0）で、Full に書き直すよう返します。L73 を残したままレビューに進む道はありません
3. Full の節のうち書かないものがあるとき（例：マルチテナントだが、付録を書かない）は、Full にしたうえで、書かない節と理由を 00_core の 12.（書き手が自信のない点）に書きます。台帳の列（YAML）は Full の必須の列を書きます

例外は、欄の量を測るための記録だけです。シナリオ A の記入例（`examples/scenario-a/design.md` の冒頭）と、パイロットのシナリオ C（`research/pilot/scenario-c/`）は、Full に当たるケースを Lite の欄で書いています。どちらも測定の記録で、設計書の手本にはしません。L73 を error にしていないのは、この 2 つの記録を CI で検査し続けるためと、error の規則を足すと版がメジャーになるためです（`CONTRIBUTING.md` の「版の管理」）。

根拠：research/template-design/gate1.md の 5.（A17）、research/template-design/pilot.md の 6. と 8.、筆者の提案：5 問の判定と「1 つでも Yes なら Full」の規則（追跡 #4）、筆者の提案：問い 1 を信頼の境界で読み、分からない発行者を Yes に倒す（追跡 #61）、筆者の提案：規制に当たるか確かめられない情報を Yes に倒す（追跡 #100）

<a id="reduced-lite"></a>
## Lite で書くもの（縮小 Lite）

項目 ID：`template:README#reduced-lite`

関門 1（2026-11-22、判定「絞る」）の縮小案（`research/template-design/gate1.md` の 10.）を、Lite の定義とします。

| 区分 | 00_core の節 |
| --- | --- |
| **手で書く節（5 つ）** | 2. 範囲と信頼の境界（2.1 主体の種類を含む）、3. 既定から外れた点（3.1 重点と見送り、3.2 共通の基準は満たさないものがあるときだけ）、6. 問い × 仕組み、9. ライフサイクル表（9.1。9.2 は寿命が許容を超える行の対策だけ、9.3 は廃止予定の行があるときだけ）、12. 書き手が自信のない点。括弧の中の小節は、gate1.md の 10. の 5 節より書く量を増やすので、ここに明記する |
| 生成する節（`claim_lint render --write`） | 1. CI の結果、4. 発行方式の選択（既定から外れた点だけ 3. に手で書く）、5. トークン目録、8. ホップの表（`hops.yaml` に書いたホップ。Lite でホップを書かない設計は `hops.yaml` を置かない。DB・ブローカーの接続などのホップを書くなら置く。交換・作り直しのホップがある設計は Full）、10. 判断の行、11. カタログへの回答の集計 |
| Full だけの節 | 7. シーケンス図、9.3 クレームの定義の寿命（廃止予定の行があれば Lite でも書く）、付録 A〜C |
| **Lite でも必須の様式** | 追加前の 25 問（[claim_request.md](claim_request.md)）。共有クレームを足す・変えるたびに 1 ファイル |
| **Lite でも書く、プロファイル・モジュールの記入欄** | 見出しが〔Lite・Full：記入〕で始まる項目だけ（P4 には無い。P4 は Full だけ）。`design.md` の付録 D に書く（`python tools/new_design.py <設計書> --profile lite --use <選んだもの>` が表を足す） |

台帳の欄（YAML）は、`templates/registry/README.md` の 2.「縮小 Lite の印」に列ごとの扱い（手で書く・生成・Full のみ）があります。**列を減らす規則は、縮小 Lite（`claim_lint --profile lite`）だけのものです。Full（`--profile` を付けない）では、既定どおりで `consumers: []` の行にも、トークンに載せる行の必須の列をすべて書きます。**`python tools/claim_lint <設計書> --profile lite` は、R1 の必須の列をこの印に合わせて減らします（`tools/claim_lint/RULES.md` の「R1 の必須の列」）。

カタログの「対象外」：IdP モジュールの既定の回答を引き継げるのは、クライアントの設定のスイッチ 1 つで止めていて、指摘が出ていないイベントだけです（カタログの行の `lite_inherit: true`。Keycloak の I03・I04・I05・I07）。引き継ぐ行にも「設定を確かめた」の欄（`setting_checked`）を 1 つ書きます。指摘が出た行、レルム・クライアントの既定に依存する行（I08 など）、利用イベントは手で書きます。

根拠：research/template-design/gate1.md の 9. と 10.、templates/registry/README.md の 2.、tools/claim_lint/RULES.md の「Lite の既定の回答の引き継ぎ」

<a id="profile-combination"></a>
## プロファイルとモジュールの組み合わせ方

項目 ID：`template:README#profile-combination`

プロファイルは「主体 × フロー」の型で、**信頼の境界ごとに 1 つ**選びます（00_core の 2. の図に、境界ごとに書く）。1 つの設計書で複数のプロファイルを組み合わせてかまいません（例：社員のブラウザの境界は P1、組織の網の中は P5、エージェントが利用者の代わりに呼ぶ経路は P4）。判断そのものは台帳に 1 回だけ書き、プロファイル・モジュールからは台帳の ID で参照します（#4 の方針）。

**記入欄を書く場所**：プロファイル・モジュールの「記入欄」の表は、設計書（`design.md`）の付録 D「プロファイルとモジュールの記入欄」（`template:00_core#profile-fill-ins`）に書きます。`python tools/new_design.py <設計書のディレクトリ> --profile full --use P1,P4,M_token_validation`（Lite なら `--profile lite --use P1,M_token_validation` のように P4 を除く）が、選んだものの表を付録 D に足します（すでにある項目は書き換えません）。Full は記入欄のあるすべての項目、Lite は見出しが〔Lite・Full：記入〕で始まる項目だけです。P4 は Full だけなので、`--profile lite --use P4` は何も書かずに、`--profile full` を使うよう知らせて終わります。当てはまらない記入欄は消さずに、「無い」と理由を書きます（00_core の冒頭）。

| 境界・フロー | プロファイル | 当てはまるか判定できないとき |
| --- | --- | --- |
| 人がブラウザでログインし、Web アプリ・API を使う | P1_human_web | 足す（例：利用者のクライアントがブラウザか、要求から分からない） |
| AI エージェントが利用者の代わりに、または自分の権限で、ツール（MCP）・API を呼ぶ | P4_ai_agent_delegation（**Full だけ**。信頼の境界を越えず、委任も交換も無いエージェントの設計は、P4 を使わず P5 で書く） | 足す |
| 入口の内側で、サービスからサービスへ利用者の文脈を運ぶ | P5_internal_propagation | 足す |
| モバイル・ネイティブ（P2）、M2M だけの API 公開（P3）、取引先との API（P6） | #21（後回し） | — |

モジュールは、次の条件に当てはまるときに使います。

| モジュール | 使う条件 | 当てはまるか判定できないとき |
| --- | --- | --- |
| M_token_validation | いつも（受け手が JWT を検証するすべての設計） | —（いつも使う） |
| M_authz_pdp | 認可に使うクレーム（`usage: authz`）があるとき | 足す（台帳を書く前で、まだ決めていないときも） |
| M_sender_constraint | `issuance_profile.sender_constraint` が none 以外のとき、公開クライアントの RT があるとき | 足す（発行方式・目録を書く前で、まだ決めていないときも） |
| M_multitenancy | 5 問の 2 が Yes のとき | 5 問の 2 に従う（判定できないなら 5 問の決まりで Yes にし、足す） |
| M_privacy_minimization | 個人情報（`pii_category` が該当なし以外）のクレームか、`confidential_from` が空でないクレームがあるとき | 足す（台帳を書く前で、まだ決めていないときも） |
| M_data_layer | クレームを DB の文脈・行単位の制御に写すとき、DB・ブローカーにトークンで接続するとき | 足す |
| M_idp_keycloak | 発行者が Keycloak のとき（ほかの IdP は #21） | 足す（発行者をまだ決めていないときも） |

**当てはまるか判定できないときは、足します**（#100。5 問の「分からないときは Yes」と同じ向き）。台帳・発行方式を書く前は、モジュールの条件（`pii_category`・`sender_constraint` など）を判定できません。そのときは 2.（記入の順序）の時点で `--use` に入れておき、記入は台帳を書いた後の 10. の前に行います。後で当てはまらないと確かめたものは、記入欄を消さずに「無い」と理由を書きます（00_core の冒頭）。「後で足す」としないのは、今の claim_lint がモジュールの条件と付録 D の記入欄を突き合わせず、足し忘れを機械で見つけられないためです。足しすぎは「無い：理由」として設計書に残り、レビュアーは理由を読むだけで済みます。当てはまらないと確かめて入れなかったものが、後で当てはまると分かったときは、そのときに `--use` で足します（すでにある項目は書き換えない）

根拠：research/template-design/report.md の Q3、research/template-design/pilot.md の 6. と 7.（記入欄の置き場所に迷った記録）、筆者の提案：プロファイルとモジュールの記入欄を 00_core.md の付録 D の 1 か所にまとめる（追跡 #61）、筆者の提案：境界ごとに 1 つのプロファイルを選び、条件に当てはまるモジュールを足す（追跡 #4）、筆者の提案：判定できないプロファイル・モジュールは足す（追跡 #100）

<a id="writing-order"></a>
## 記入の順序

項目 ID：`template:README#writing-order`

1. **判定**：上の 5 問で Lite か Full かを決める
2. **範囲と信頼の境界**（00_core の 2.）：境界を図にし、境界ごとにプロファイルを選ぶ。選んだプロファイルとモジュールの記入欄を、`new_design.py --use` で付録 D に足す（当てはまるか判定できないものも足す。書くのは、台帳を書いた後の 10. の前でよい）。あわせて **問い × 仕組みの下書き**（00_core の 6.）として、ユースケースごとにどの問いが要るかだけを決める（仕組みは 5. で決める）
3. **発行方式の選択**（`token_types.yaml` の `issuance_profile`。00_core の 4.）：既定の組み合わせから外れる点を決める。送信者制約などの選択で、台帳に要るものが変わる（`registry/issuance_effects.yaml`）
4. **トークン目録**（`token_types.yaml` の `token_types`。00_core の 5.）：17 種類のすべてに採否を付ける
5. **問い × 仕組み**（00_core の 6.）：ユースケースごとに 11 問へ答える仕組みを決める
6. **台帳**（`claims.yaml`）：クレームの行を書く。組織の名前空間に共有クレームを足すなら、先に追加前の 25 問（`claim_request_<名前>.md`）
7. **ホップ**（`hops.yaml`。00_core の 8.）：Full では経路のホップを書く（`hops.yaml` が無い・空だと claim_lint が warn で知らせる）。Lite でホップを書かない設計は `hops.yaml` を置かない。Lite でも DB・ブローカーの接続などのホップを書くなら、`new_design.py --with-hops` で足して書く
8. **ライフサイクル表**（00_core の 9.）：トークン・セッション・接続、クレームの鮮度、定義の寿命
9. **カタログへの回答**（`catalog_answers.yaml`）：全イベントに該当か対象外（前提と崩れる条件）
10. **検査と生成**：`python tools/claim_lint <設計書のディレクトリ> --profile lite`（Full なら `--profile` なし）を error 0 件まで直し、`python tools/claim_lint render <設計書のディレクトリ> --write` で生成の節を埋める。設計書のエディター（https://takenori-kusaka.github.io/jwt-claims-guide/claims/ 。「フォルダを開く」で設計書のディレクトリを開く）でも、書きながら JSON Schema と claim_lint で検査し、表として読める。ファイルはブラウザの中だけで読み、送信しない
11. **書き手が自信のない点**（00_core の 12.）と、**既定から外れた点**（00_core の 3.）の要約を最後に書く

根拠：research/template-design/gate1.md の 3.（迷った点 16 件）、templates/registry/README.md の 1.、筆者の提案：境界と発行方式を先に決めてから、その結果としてクレームを書く順序（追跡 #4）

<a id="effort"></a>
## 記入の目安（欄の数と時間）

項目 ID：`template:README#effort`

`python tools/count_lite_fields.py --current <記入例のディレクトリ> --profile lite|full` で、記入例の書き手が自分で書いた欄の数を数えました（数え方はスクリプトの冒頭。YAML の各行で、`id` を除き値が null でない欄を 1 と数え、生成の列と節は数えない）。

| 記入例 | 区分 | YAML の手で書く欄 | 設計書の手で書く節 | 追加前の 25 問の手書きの問い | 記入の時間 |
| --- | --- | --- | --- | --- | --- |
| シナリオ A（Keycloak、マルチテナント SaaS） | 縮小 Lite の規則で数えた | 1063（下の表の計から 25 問を除く） | 5 | 56 問（共有クレーム 4 つ × 14 問） | 人の記入時間は未測定 |
| 同じ記入例を Full の規則で数えた（比べるため） | Full | 1375 | 6 | 56 問 | — |
| シナリオ B＋C（社内業務システム＋AI エージェントの委任。P1＋P4＋P5） | Full | 2837（下の 2 つ目の表の計から 25 問を除く。同じ記入例を縮小 Lite の規則で数えると 2177） | 6 | 126 問（共有クレーム 9 つ × 14 問。9 ファイルで一字一句同じだった問 4・5・16・17・18・23・25 の回答は、PR #44 のレビュー B08 でクレームごとに書き直した） | 人の記入時間は未測定 |

<!-- effort:begin -->
| 対象（scenario-a、lite） | 手で書く欄 |
| --- | --- |
| 台帳：載せて誰かが読む行（15 行） | 410 |
| 台帳：既定どおりで誰も読まない行（5 行） | 61 |
| 台帳：却下の行（6 行） | 50 |
| 発行方式の選択（既定から外れた 0 項目） | 0 |
| トークン目録（18 行） | 166 |
| ホップ（0 行。交換・作り直しのホップだけ） | 0 |
| カタログへの回答（62 件。引き継ぎ 0 件は各 1 欄） | 248 |
| 網羅の節（idp・lite_criteria・questions・subject_states・pairwise・outside_enumeration） | 140 |
| 追加前の 25 問（4 ファイルの手書きの問い） | 56 |
| **YAML と 25 問の欄の計** | **1131** |
| 設計書の手で書く節（00_core の番号） | 5（2・3・6・9・12） |
<!-- effort:end -->

<!-- effort-full:begin -->
| 対象（scenario-b、full） | 手で書く欄 |
| --- | --- |
| 台帳：載せて誰かが読む行（37 行） | 1455 |
| 台帳：既定どおりで誰も読まない行（1 行） | 27 |
| 台帳：却下の行（8 行） | 76 |
| 発行方式の選択 | 23 |
| トークン目録（24 行） | 539 |
| ホップ（15 行） | 167 |
| カタログへの回答（62 件。引き継ぎ 0 件は各 1 欄） | 249 |
| 網羅の節（idp・lite_criteria・questions・subject_states・pairwise・outside_enumeration） | 301 |
| 追加前の 25 問（9 ファイルの手書きの問い） | 126 |
| **YAML と 25 問の欄の計** | **2963** |
| 設計書の手で書く節（00_core の番号） | 6（2・3・6・7・9・12） |
<!-- effort-full:end -->

関門 1 の見積もり（`research/template-design/gate1.md` の 10.：縮小 Lite で 700 欄）より多いのは、数える範囲が違うためです。関門 1 は台帳 v0 の列と、カタログの v0 の 19 件だけを数えました（同じ数え方は `python tools/count_lite_fields.py` で再現できる）。今の記入例は、台帳 v1 の列（#3）、カタログを全体に広げた 62 件への回答（#2）、網羅の規則の節（#17）を含みます。また、シナリオ A の記入例は Full の判定に当たり、カタログの既定の回答の引き継ぎ（`inherit`）を使っていません。同じ記入例を同じ数え方で数えると、縮小 Lite は 1131、Full は 1466 で、Lite は Full より 23% 少なくなります（#30 で既定どおりの行 `C-at-hash` を足した後）。縮小 Lite の数は、生成の列と、台帳の README の 3. で「Full のみ」とした列を除き、目録の却下の行は R1 とスキーマが求める 4 列（kind・decision・rationale・format）で数えています。

**時間について**：記入例の書き手は LLM（Claude）で、人の記入の手間の代わりになりません（`research/template-design/gate1.md` の 2.）。人の記入時間は測っていません。#4 の完了基準「縮小した Lite でシナリオ A を書き直し、人が記入時間を測る（4 時間以内に収まらなければ、もう一度絞るか判定基準を見直す）」は、人が測るまで未了です。

根拠：research/template-design/gate1.md の 2. と 10.、tools/count_lite_fields.py、筆者の提案：記入の手間の目安を欄の数で示す（追跡 #4）

## ライセンス

`templates/` のファイルは [CC0 1.0](LICENSE) です。表示の義務なしに、社内の設計書へそのままコピーできます。ガイド本体は CC BY 4.0、コードは MIT です（[LICENSE-CONTENT.md](../LICENSE-CONTENT.md)）。

## 作成方法

本資料は生成AI（Claude）を使って作成し、筆者が確認して公開しています。

## 点検状況

> 人による点検は未実施。作成とは別の LLM のセッションで点検した。作成者の 1 日以上空けた見直しは未実施（記録：`research/reviews/templates-conventions-2026-11-22.md`）。テンプレート一式（#4）は、別の LLM のセッションで点検した（記録：`research/reviews/templates-mvp-2026-11-23.md`。材料は `research/reviews/templates-mvp-facts.md`）。作成者の 1 日以上空けた見直しは未実施。レビュー教材（#5）は、作成とは別の LLM のセッションで点検する前の状態（材料は `research/reviews/review-materials-facts.md`）。

点検の手順と表示の決まりは [CONTRIBUTING.md](CONTRIBUTING.md) の「3. 点検者についての取り決め」にあります。人による点検は、協力者が見つかったときに #20 で行います。

## 検査

```
python tools/new_design.py designs/my-service   # 空の設計書を作る（#4。--profile lite、--use P1,M_token_validation で記入欄を付録 D に足す）
python tools/template_check.py                  # テンプレートの項目 ID・根拠の形と実在・記入欄が空か（#4）
python tools/check_slide_refs.py templates      # slide:<id> の実在
python tools/review_check.py                    # レビュー教材の問い ID・見る欄・根拠・リンクと、対応表の印（#5）
python tools/claim_lint templates/examples/scenario-a --profile lite
python tools/claim_lint render templates/examples/scenario-a --check
```

## 規約

根拠の書き方、完了の定義、版の管理、公開の決まり、題材は [CONTRIBUTING.md](CONTRIBUTING.md) にあります。変更の記録は [CHANGELOG.md](CHANGELOG.md) です。
