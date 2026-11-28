指摘候補の裏取りが終わったので、結果をまとめます。

# レビュー結果：designs/target

指摘は14件です（Blocker 0、Major 8、Minor 6）。CIは error 0 / warn 2 です。warn（L16、H5・H8）は、承認記録を根拠に `authorization_details` を足すという理由が design.md の1.にあり、妥当と判断しました。

## 手順1・2の確認
- **性質の表**：12の性質の「当たる／当たらない」は、図と要求に照らして食い違いがありませんでした。
- **6. と判断の木**：トークンに関わる仕組み（`sub` を保つ交換、`act`、mTLS、`authorization_details`）は、木の選び方と合っています。予約でトークンを交換し直さない点は、3.1に理由があります。目的と仕組みのずれは、予約の停止（F02）と手作業の発注（F06）で見つかりました。

## (1) 指摘の一覧

| ID | 場所 | 内容 | 重大度 | 種別 | 取り違えた問い |
|---|---|---|---|---|---|
| F01 | design 4.（交換の `authorization_details` の行）、付録D P4の5.、3.1「操作ごとの承認」、claims.yaml `C-approval-ref.authoritative_writer`、hops H5 | 承認を使用済みにした後で確定が失敗・結果不明になったら、同じ発注IDで再試行する設計です。しかし agent-sts が承認内容を載せるのは「承認済み・期限内」の記録だけで、使用済みから作る例外は解錠の送り直しだけです。手元のトークン（最長300秒）が切れると `ORDER_TOOL_AT` を取り直せず、正しい1回が失われます。承認は「使用済み・未確定」のまま残り、取り下げもできません | Major | 実装とのずれ | op-one-time、q-approval-from-as |
| F02 | REQ-09、3.1「委任を止めて有効にし直す前の REPAIR_DELEG_AT」、hops H5・H13 の `validates`、token_types `ORDER_TOOL_AT.long_running`、2.の図（OT→RL） | 委任を止めても、手元の `ORDER_TOOL_AT` は最悪330秒使えます。H5は予約時に委任の欄を確かめないため、停止後でも予約でき、記録には停止後の世代が入り得ます（世代を上げる契機は未定義）。有効にし直すと H13 の「有効かつ同じ世代」を通り、停止中に作った予約が実行されます。世代の比較が答えるのは「予約の後に止めたか」で、「止めた委任で作った予約か」ではありません。order-tool が世代を読む経路も、図では「部屋」の参照だけです | Major | 目的と仕組みの不一致 | q-revocation-delivery、lifetime-by-situation |
| F03 | 3.1「重複の実行を業務のIDで防ぐ」「発注の台帳の書き込みの口」、hops H7 `validates`、`C-repair-id.enforced_at`（payment-tool）、2.の「データ層」の行 | 支払いは「発注ID（1つの発注に1回）」とありますが、誰がどこに「依頼済み」を記録し、条件つき更新するかがありません。H7に重複の確認はなく、payment-tool は発注の台帳の書き手でも状態の持ち主でもありません。並行の2件や、結果不明の後の再送で二重の支払い依頼になり得ます（経理側の冪等性も記述なし） | Major | 候補の漏れ | op-one-time |
| F04 | 2.の図と表、hops H5・H6・H7 | 受け手の照合に必要な経路が図にありません。payment-tool が発注の台帳（確定額・完了報告・事後確認）を読む経路、contact-tool が発注の協力会社を知る経路、order-tool が協力会社の台帳を引く経路です。台帳に接続するのは order-tool と order-scheduler だけと書かれています。呼ばれる側の許可リストも決まりません | Minor | 候補の漏れ | q-object-level-authz、q-outside-catalog |
| F05 | 3.1「発注の台帳の書き込みの口」、付録D M_authz_pdp の5.、2.の図（C→AP、C→OD） | 10万円を超える手作業の発注は、登録時に approval-svc に「事後の確認」の記録を作るとあります。しかし依頼の口を呼べるのは order-tool・lock-tool・order-scheduler だけで、repair-console が使えるのは APPROVAL_AT の操作の口だけです。記録を作る経路がなく、事後確認ができず支払いも止まります | Major | 実装とのずれ | q-outside-catalog |
| F06 | REQ-05、3.1「発注の台帳の書き込みの口」、2.2、hops H7 | 手作業の発注の事後確認と支払い停止は「1件が10万円超」で判定します。要求と通常経路は「部屋の直近30日の累計が10万円超」です。停止中に分割すれば、累計が超えても上長の確認が一度も入りません。累計に数えるだけでは、その発注自体の承認になりません | Major | 目的と仕組みの不一致 | q-outside-catalog、op-requirement-words |
| F07 | 2.2「停止の宣言」「緊急時の特権」、3.1「発注の台帳の書き込みの口」、4.の依存先の表 | 停止の宣言は aoba-pdp の当番ロールの確認が条件で、手作業の登録も aoba-pdp の課長確認が条件です。aoba-pdp（または引き先の aoba-as・人事の台帳）が止まると宣言できません。登録は宣言した停止期間の発注に限られるので、その停止中の電話発注を後からも登録できず、累計から漏れます | Major | 候補の漏れ | q-dependency-outage |
| F08 | 2.2「緊急時の特権」、3.1「止める側に倒す」、catalog_answers `outside_enumeration`（停止の間の電話での発注） | 「登録が済むまでエージェントを再開しない」とありますが、agent-sts・order-tool は停止の記録や登録の完了を確かめません。依存先が復旧すれば自動で再開します。一方で解除後24時間の後追い登録も認めているため、未登録の分を除いた累計で、承認なしの確定ができます | Major | 実装とのずれ | q-outside-catalog |
| F09 | 3.1「wl-ca の中間の CA の鍵の漏えい」、付録D M_token_validation の8.、2.の図（HR→AS） | 開く口の列挙に、証明書だけで受ける aoba-as の利用者API（hr-sync）がありません。偽の証明書で利用者を作り、課長の社員番号を属性に入れると、aoba-pdp は上長と判定し得ます。アプリの口を通るので、DBの変更記録の確認にもかかりません。「承認の要る発注・解錠は開かない」という見送りの根拠が崩れ得ます（初回ログインで攻撃者がパスワードを登録できるかは、設計書から読み取れません） | Major | 理由の不備 | op-key-custody、ap-1-7 |
| F10 | 付録B、P1の5.、2.2「停止の宣言」、`C-acr`・`C-auth-time` の `enforced_at`、hops H1、`LOGIN_ID_TOKEN.revocation` | 停止の宣言は mfa かつ300秒以内を求めます。しかし追加認証の表になく、台帳の repair-console の照合は承認画面へ戻すときだけです。追加認証の入り口も承認画面の1つだけで、ID トークンは保存しないとあり、確かめる値の持ち方が決まっていません | Minor | 実装とのずれ | q-step-up-path-coverage |
| F11 | REQ-10、hops H5・H13・H14、`ORDER_TOOL_AT.long_running` | 協力会社の取引が有効かは予約時にしか確かめません。実行まで最大24時間の間に取引を停止しても確定します。要求の列挙にない項目ですが、見送りの理由もありません | Minor | 候補の漏れ | q-long-running |
| F12 | `C-approval-ref.enforced_at`（取り消し）、付録D P4の5.、3.1「頼る先が止まった間の取り消し」 | lock-svc が使用済みを確認してからコードを作るまでの間に取り消すと、失効の要求が作成より先に届き得ます。lock-svc が失効済みの承認IDを覚えて作成を拒否する規定がなく、取り消し後にコードが有効になる余地があります | Minor | 候補の漏れ | op-one-time |
| F13 | `C-authorization-details.description`・`enforced_at`、付録D P4の5. | `currency` は載せますが、order-tool の照合項目にありません（「通貨を省かない」という理由と合いません）。lock-code の `repair_id` も、lock-tool の `authorization_details` の照合項目にありません（承認記録側の照合はあります） | Minor | 実装とのずれ | dc-05 |
| F14 | 2.1「上長」、9.2「元のデータからの経路」 | 2.1の上長は職務代行を含みますが、9.2の導き方は「修繕課の課長以上」だけです。代理の承認者の扱いが実装で分かれます | Minor | 実装とのずれ | op-requirement-words |

## (2) 問いごとの回答

### 優先1

| 問い ID | 回答 | 理由 |
|---|---|---|
| dc-05 | Yes | 型は文字列で、書式と完全一致の比較が決まっている（照合項目の欠けは F13） |
| q-value-vocabulary | Yes | ロールは載せず、`scope`・`acr`・`type` は固定の語彙で、受け手は発行者を固定している |
| q-identifier-choice | Yes | 利用者のキーは `sub` の行にある。社員番号はトークン外で、却下の行に性質と欠落時の扱いがある |
| ap-1-7 | Yes | 通常の経路の書き手は限定されている（CA 漏えい時の例外は F09） |
| q-freshness-mitigation | Yes | 変わる値は都度の問い合わせか再交換で、REQ の秒数に収まる |
| q-single-aud-resource | Yes | 全 AT の `aud` は1つ |
| q-no-passthrough | Yes | `may_act`・委任の表・リソースの表で、相手と宛先が決まっている |
| q-step-up-path-coverage | No | 停止の宣言の追加認証が経路の定義にない（F10）。承認の経路は揃っている |
| ap-2-7 | Yes | act の無いトークンは agent-sts 宛てか、repair-console 用だけ |
| q-authorize-service-and-user | Yes | mTLS・`cnf`・許可リストで確かめている |
| q-agent-short-lived-no-rt | Yes | agent-sts は RT を出さず、寿命は300秒 |
| q-outside-catalog | No | 手作業の発注と停止の場面に穴がある（F05〜F08） |
| q-object-level-authz | Yes | `repair_id` と台帳、`sub` と aoba-pdp で照合する（経路の記述不足は F04） |
| q-approval-from-as | Yes | 記録から作り、宛先・担当者・内容に結んで条件つき更新する（再試行は F01） |
| q-operator-act | Yes | 運用者は自分の `sub` で動き、代理ログインはない |
| q-revocation-delivery | No | 重要な操作は60秒、他は390秒だが、予約は停止後も実行され得る（F02） |
| q-dependency-outage | No | 止める側に倒すのは明確だが、代替の手作業の手順が依存先の停止で使えない（F07） |

### 優先2

| 問い ID | 回答 | 理由 |
|---|---|---|
| pa-01 | Yes | `repair_id`・`approval_ref` の受け手と判断が書いてある |
| q-derived-value | Yes | 連絡先などは載せず、`authorization_details` は2つのツールだけに届く |
| q-variant-comparison | No | CA 漏えいの見送りの比較に、開く口の漏れがある（F09） |
| q-idp-diff-absorbed | Yes | ツールは agent-sts のトークンだけを受ける |
| q-original-principal | Yes | 交換後も `sub` は担当者で、`scope` は絞られる |
| q-step-up-by-rs | Yes | approval-svc が判断する（停止の宣言は repair-console 自身が受け手） |
| q-long-running | No | 停止の世代の穴（F02）と、取引停止の未確認（F11） |
| q-copies-outlive | Yes | 予約の記録は実行時に引き直し、解錠コードの残りは3.1で扱う |
| q-audit-correlation | Yes | 同じ鍵と正規化のハッシュ、`jti`、業務IDで結べる |

## 開いた問い（辿った範囲と気づき）

- **op-proof-holder**
  - 範囲：`C-cnf`、`may_act`、ツール4つと approval-svc、証明書の更新（M_sender_constraint の4.）、CA 漏えい。
  - 気づき：束縛したトークンは、持つ者と鍵の持ち主が各箇所で一致します。更新時は証明書とトークンを組で扱います。束縛しない `REPAIR_DELEG_AT` は `may_act` と mTLS の URI で補っています。URI を信じるため、CA の鍵が最大の前提です（F09）。
- **op-source-change**
  - 範囲：退職・異動（人事の2人承認 → 台帳 → aoba-pdp の60秒キャッシュ → 交換・ツール・approval-svc）、hr-sync（5分）、担当の付け替え、委任の停止。
  - 気づき：重要な操作は60秒、下書き・連絡は390秒で、REQ-08 に収まります。登録から確定まで、および発行済み解錠コードの自動停止は、3.1で明示して見送っています。委任の停止と予約の組み合わせに穴があります（F02）。
- **op-one-time**
  - 範囲：発注の承認、解錠の承認と送り直し、予約の実行、支払い、連絡、認可コード、ログアウトトークンの `jti`。それぞれ並行・再送・記録先の障害を確認。
  - 気づき：承認の消費は原子的な更新で二重実行を防いでいます。正しい1回が失われる経路（F01）、支払いの重複防止の欠落（F03）、取り消しと作成の競合（F12）があります。

## 確かめていない範囲
- **読み切っていないもの**：perspectives.md は前半だけ読み、contrasts/ は開いていません。design.md の8.は一部の確認にとどまり（ホップは hops.yaml で確認）、10.・11.の生成表は読んでいません。claims.yaml の一部の行は未読です。スキーマは `LOCK_TOOL_AT.consumer` の1つだけ見ました。
- **答えていないもの**：追加の開いた問い（op-clock・op-key-custody・op-requirement-words）は網羅していません。
- **専門家に回すもの**：深さ2の委任（設計書の12.にも記載あり）と、aoba-as・lock-svc の実際の挙動です。
