# #64 の案内だけで欄を埋めた記録（別の LLM のセッション）

- **LLM（Claude）の 1 つのセッションによる記入の記録です。人による確かめではありません**（人による確かめは #20）
- 読んだもの：`research/pilot/brief-B.md`・`brief-C.md` と、#64 で直した案内（`templates/registry/README.md`、`templates/00_core.md`、`templates/catalog/` の行列とイベント、スキーマの値の一覧）。記入例（`templates/examples/`）、`research/` のほかのファイル、テスト、issue・PR、Git の履歴は読んでいない。開いたファイルは下の「開いたファイル」のとおり
- 読んだ版：ブランチ `issue-64-guidance` のコミット 6c40bb0（この記録を受けて直す前）
- 記入したもの（シナリオ B・C の YAML）は、作業用のフォルダに置き、リポジトリには入れていない。下の表は、そのセッションが書いた表をそのまま写したもの
- 最初の記入のセッションは、迷いの記録を頼む書き方のところで止まった（安全機構の判定）ので、別の新しいセッションに、欄ごとに「どの文で決まったか」を表にする書き方で頼み直した

## 結果

下の表の 44 欄のうち、案内で決まった（はい）17、一部 25、いいえ 2（表の「案内で決まったか」の列を数えた）。主な欠けは、`client_auth` の選ぶ基準、9.2 の寿命の決め方の循環、作り直しの構成の反映の遅れ、行列に無い状態（ログアウト・委任の取り消し）、`pairwise` の数える単位、`catalog_answers.yaml` の形の見つけにくさ。

## そのセッションの記録

### 開いたファイル

- research/pilot/brief-B.md、research/pilot/brief-C.md
- templates/registry/README.md（3.1 の定義〜伝搬と照合、3.2、3.3、6.、7.、7.1、13.）
- templates/00_core.md（4.、9.2、11.。見出しの一覧だけ全体を見た）
- templates/registry/token_types.schema.json（issuance_profile と choice）、claims.schema.json（pairwise の語を grep した箇所だけ）
- templates/catalog/use_events.yaml（冒頭、U02、U11、名前の一覧）、issue_events.yaml（冒頭、I06、I26、名前の一覧）、subject_state_matrix.md（読み方、停止、権限変更、資格情報変更）、token_kinds.yaml（internal_token）

開かなかったもの：templates/examples/**、research/** のうち 2 つの要約以外、tools/**（tests を含む）、GitHub の issue・PR、git の履歴。00_core の 2.1・5.1・8. も開いていない（9.2 と 11. が参照するが、入力の範囲外とした）。

### 欄ごとの表

| シナリオ | 欄 | 選んだ値 | 決めた文（引用・ファイル・節） | 案内で決まったか | 一部・いいえのとき、案内に要ること |
| --- | --- | --- | --- | --- | --- |
| B・C | issuance_profile の単位 | 設計書に 1 つ。IdP の違いは exceptions | 「`issuance_profile` は設計書に 1 つです」README 7.1 | はい | 種別ごとに書く欄が無いことは決まる。ただし入口が出す内部トークン（B の INT）の発行が、どの項目にも関係しないことを一言書くとよい |
| B | client_type | confidential | 「トークンをサーバー側（BFF・サービス）で持つ → confidential」README 7.1 | 一部 | 規則は明確。要求にポータルの形が無いので仮定した。案内ではなく要求の不足 |
| B | client_auth | private_key_jwt、Cognito は client_secret_basic（exceptions） | 「機密のクライアントがトークン端点で使う方式を 1 つ書く」「ある IdP だけ方式が違うときは…`exceptions`」README 7.1 | いいえ | 方式の見分け方はあるが、どれを選ぶべきかの基準が無い。IdP ごとに使える方式の一覧（Cognito など）も無い。値は案内の外の知識で埋めた |
| B | grants | authorization_code_pkce、refresh_token | 「利用者がブラウザでログインする → authorization_code_pkce。RT を出す → refresh_token も」README 7.1 | はい | — |
| B | sender_constraint | none（見直しの条件つき） | 「漏れた AT をそのまま使われては困る → dpop…どちらも使わない → none」README 7.1 | 一部 | B23 は「防ぐ」対象なので dpop にも読める。一部の IdP しか DPoP を使えないとき（exceptions にするか、none にするか）の扱いが要る |
| B | tls_termination | not_applicable | 「mtls でない → not_applicable」README 7.1 | はい | — |
| B | at_format | jwt | 「入口で作り直す（パイロットのシナリオ B）…jwt」README 7.1 の 2 つめの表 | はい | — |
| B | rt_strategy | rotation_reuse_detection | 「機密のクライアントの RT は…none も選べる（その理由を書く）」README 7.1 | 一部 | 選択肢は分かるが、送信者制約を見送ったときにどちらを選ぶかの目安が無い |
| B | request_protection | 空の配列 | 「AT の宛先を要求で絞る → resource_indicators。どれも使わないなら空の配列」README 7.1 | 一部 | aud の照合で足りるときに resource_indicators を使うべきかの基準が無い |
| B | conformance_profile | none | 「どちらも無い → none」README 7.1 | はい | — |
| B | C-dept の volatility | 0（台帳の受け手が毎回問い合わせ） | 「取り消せない・お金が動く・他人のデータに届くなら、遅れを許さない（`0`…）」00_core 9.2 順 2 | 一部 | 要求の「重要な操作」（経理台帳の閲覧）が 3 条件のどれに当たるかが読めない。「要求が重要と書いた操作」も条件に入れるかを書く |
| B | C-dept の propagation_delay | null（未定） | 「出どころから IdP に届くまでの経路（人事の連携・SCIM）の遅れを足す」00_core 9.2 順 4 | 一部 | 足し算の方法は分かる。問い合わせで 0 にしても、元のデータの経路の遅れが残るとき、値をどう書くか（null か、上限なしか）の形が無い |
| B | C-roles の volatility | 330 | 「組織の AT の寿命の上限（5.1。指針は 1 時間以内）を超えない秒数にする」00_core 9.2 順 2 | 一部 | 0〜3600 のどれでもよく、値を選ぶ規則が無い。実際は寿命（順 3）から逆に決めた。順 2 と順 3 が循環する |
| B | C-roles の propagation_delay | 420（AT-KC 330＋INT 90） | 「exp まで待つなら受け入れの上限」00_core 9.2 順 4 | 一部 | 入口で作り直す構成で、外部の AT と内部トークンの上限を足すのかが無い（行列は「外部の AT が exp まで通る間は作られ続ける」と書くので、足すのが正しそう）。IdP ごとに寿命が違うとき、どの IdP で数えるかも無い |
| B | C-uid の volatility | never | 「`never` は…不変の `sub`…だけに書きます」00_core 9.2 | はい | — |
| B | AT-KC の max_lifetime | 300（ずれ 30） | 「載るクレームの `volatility` のうち最も短いものから…それ以下になるように寿命を決める。そうできないとき…問い合わせの手段を足す」00_core 9.2 順 3 | 一部 | 最短が 0 で問い合わせを足した後、寿命をいくつにするかが決まらない。「問い合わせを足した後は、2 番目に短い volatility で決める」などが要る |
| B | AT-ENTRA の max_lifetime | 3600（IdP の既定と仮定） | 同上 | いいえ | 外部の IdP の寿命を設計で変えられないときの扱い（L5 の対策を書けば足りるか）が無い |
| B | INT の max_lifetime | 60 | token_kinds.yaml の internal_token「外部のトークンの寿命を超えない」 | 一部 | 上限だけ。値を選ぶ規則は無い |
| B | U11 | 該当 | 「U11…該当。`note` に『転記しない。外から来る同名のヘッダーは入口で消す』」README 13.1 の表 | はい | — |
| B | U02 | 対象外 | 「U02…対象外。`assumption` に『DB の文脈を設定しない（照会の条件で絞る）』」README 13.1 の表 | 一部 | 例どおりに書けた。ただし要求に DB の記述が無く、その前提を自分で置いた。「要求に部品の記述が無いときは、前提を assumption と 12. に書く」とあるとよい |
| B | I26 | 該当 | 「利用者が IdP でパスワードや MFA を変えられるなら、イベントは起きる」README 13.1 | はい | 続けるか取り消すかの判断の目安は無い（書く場所だけ決まる） |
| B | subject_states role-change | AT 再計算、内部トークン 再計算 | 「この設計で実際に起きる結果を書きます」「対策が無いセルは…`basis` に…許す遅れ」README 13.2 | 一部 | 対策（台帳の操作だけ部署を問い合わせる）が一部の操作にしか効かないとき、層ごとの 4 値（発行・再計算・失効・影響なし）で表せない。「操作ごとに違うときは、最も弱い結果を書き basis に操作を書く」などが要る |
| B | subject_states credential-change | AT 影響なし、RT 影響なし | 同上 README 13.2、subject_state_matrix.md の資格情報変更 | はい | — |
| B | subject_states（状態の選び方） | 異動を role-change に当てた | subject_state_matrix.md 権限変更「人事の異動のように IdP の手前のデータで始まる変更は…9.2 で数えます」 | 一部 | B12 のログアウトに当たる状態の行が 7 つに無い。ログアウトをどこに書くかが要る |
| B | pairwise | ワークロード 0 | 「入口…利用者を主体とする内部トークンを作り直すだけ（入口は発行者で、主体ではない）」「ポータル…認可コードでトークンを得て持つだけ」README 13.3 | 一部 | 数え方は決まった。だが `pairwise` の欄の形（キー名・値が数か一覧か）が、開いてよいファイルのどこにも無い。catalog_answers.yaml のスキーマか列の表が要る |
| C | client_type | confidential | README 7.1 の client_type の行 | 一部 | 要求にポータルの形が無い（要求の不足） |
| C | client_auth | tls_client_auth | 「PKI の証明書で mTLS → tls_client_auth。登録した自己署名の証明書で mTLS → self_signed_tls_client_auth」README 7.1 | 一部 | 要求の「ワークロードの ID（mTLS など）」からは PKI か自己署名かが決まらない。迷ったときの既定が要る |
| C | grants | authorization_code_pkce、token_exchange | 「エージェントに利用者のトークンを渡さない方針（借用の元を作らない）なら後者になる」README 7.1 | はい | C12 を方針の根拠として当てはめられた |
| C | sender_constraint | mtls | 「漏れた AT をそのまま使われては困る → …mtls（証明書を持てるサーバー）」README 7.1 | 一部 | C13 は宛先の絞り込みだけでも防げる。宛先の照合で足りるときに送信者制約まで要るかの基準が無い |
| C | tls_termination | end_to_end | 「受け手まで TLS が届く → end_to_end」README 7.1 | 一部 | 要求に入口の有無が無い（要求の不足） |
| C | at_format | jwt | 「クライアントの AT が JWT で、受け手（入口を含む）が手元で検証する → jwt」README 7.1 | 一部 | 委任の取り消しを即時にしたい（volatility 0）とき、opaque_introspection を選ぶべきかが 7.1 と 9.2 で結びついていない |
| C | rt_strategy | none | 「RT を出さないときも none」README 7.1 | はい | — |
| C | request_protection | rar、resource_indicators | 「細かい権限（支払いの承認など）を要求で運ぶ → rar。AT の宛先を要求で絞る → resource_indicators」README 7.1 | はい | — |
| C | conformance_profile | none | README 7.1 | はい | — |
| C | C-act の volatility | 0 | 「`scope`・`authorization_details`・`act` のように…秒数を書きます」00_core 9.2、「お金が動く…`0`」同 順 2 | はい | — |
| C | C-authorization_details の volatility | 0、enforced_at data_layer | 00_core 9.2 順 2、README 3.1 の enforced_at「data_layer（保存データ）」 | はい | — |
| C | C-scope の volatility | 330 | 00_core 9.2 順 2（1 時間以内） | 一部 | B の roles と同じく値を選ぶ規則が無い |
| C | AT-AGENT・AT-TOOL の max_lifetime | 300・120 | 00_core 9.2 順 3 | 一部 | 最短が 0 のときの寿命の決め方が無い（B と同じ）。AT-TOOL は「下流は上流を超えない」以外の規則が無い |
| C | U02（データ層の照合・SET LOCAL） | 対象外 | README 13.1 の U02 の行 | はい | — |
| C | I26（資格情報の変更） | 該当、委任を一括で取り消す | 「扱い方の選択は該当・対象外を変えない」README 13.1、「資格情報の変更の後に委任を続けるか…も、起きるなら該当」00_core 11. | 一部 | 該当は決まった。発行者が組織の発行サービス（IdP ではない）でも I26 に当たるかが、カタログの issuer: idp と食い違う。続けるか取り消すかの判断の目安も無い |
| C | I06（委任・トークン交換） | 該当 | 13.1 の「起こりうるか」の問い | はい | 「委任」の語で探すと I06 のほかに 13.1 の I26 の例（「I26…と委任」）が出て、どのイベントか迷った |
| C | subject_states credential-change | AT 失効、RT 影響なし | README 13.2 | 一部 | RT を出さない設計で RT の層に何を書くかが無い（「影響なし」か「該当なし」か） |
| C | subject_states suspended | AT 失効、IdP のセッション 失効 | README 13.2、行列の停止 | 一部 | C9 の「委任の取り消し」に当たる状態の行が無い。シナリオ C の中心の状態を行列で書けない |
| C | pairwise | ワークロード 3 種類 | 「AI エージェント…委任のトークンの `act` に現れる」README 13.3 | 一部 | 表に MCP ツールと管理コンソールの行が無い。「種類」を数えるのか行為者の数（agent:expense と agent:viewer を 2 と数えるか）かが無い。欄の形も不明（上の B と同じ） |

### そのほかの問題

1. `catalog_answers.yaml` の形（`events`・`subject_states`・`pairwise` のキーと値の型）を書いた表もスキーマも、registry/ に無い。claims・token_types・hops にはスキーマがあるので、ここだけ抜けている。
2. 依頼の「トークン種別ごとの issuance_profile」は、README 7.1 の「設計書に 1 つ」と合わない。種別ごとに違う発行方式（B の INT、C の AT-TOOL の交換）を書く場所が無い。
3. 00_core 9.2 の順 2 と順 3 が循環する。volatility を「寿命の上限を超えない秒数」で決め、寿命を「volatility から」決める。どちらを先に固定するかを書くとよい。
4. 「重要な操作」（brief-B）と 9.2 の 3 条件（取り消せない・お金が動く・他人のデータ）の対応が無い。
5. 行列の主体の状態は 7 つで、ログアウト（B12）と委任の取り消し（C9）が無い。どちらもパイロットの中心の脅威。
6. 13.1 の表の 3 行目「I26（資格情報の変更の後の発行）と委任」は、I26 と委任（I06）を 1 つの型にまとめていて、委任のイベント ID が読み取りにくい。
7. 13.3 は「主体の種類」と書き、00_core 11. は「ワークロードに数えます」と書く。数える単位（種類か行為者か）がそろっていない。
8. issue_events.yaml の I26 は `issuer: idp` だが、C の発行者は組織の発行サービス。13.1 の対象外の理由 (1)「担い手がこの設計に無い」に当たるかが迷う。
9. 9.2 は 5.1（寿命の上限）を参照するが、Lite の設計書では 5.1 が「Full だけ」。Lite（シナリオ C）で「組織の上限」をどこから取るかが無い。
10. README 7.1 の client_auth で、IdP ごとに使える方式の一覧が無い（audience_claim には tools/claim_lint/idp_claims.yaml があるのに、client_auth には無い）。

## この記録を受けて直したこと

| # | 記録の指摘 | 対応 |
| --- | --- | --- |
| 1 | `client_auth` に選ぶ基準と、IdP ごとに使える方式の一覧が無い（表の B・C の client_auth、そのほか 10） | 直した：`registry/README.md` の 7.1 に選ぶ基準（非対称の鍵の方式を先に選び、共有の秘密は IdP がそれしか受けないときだけ `exceptions` に。FAPI 2.0 なら mTLS か private_key_jwt。PKI があれば tls_client_auth、無ければ self_signed、決まらなければ前提を 12. に）。根拠は RFC 9700 §2.5、FAPI 2.0 Security Profile（Final）§5.3.2.1。**IdP ごとの一覧は残す**（各社の文書で確かめていないので書かない。IdP の文書を確かめて `refs` に URL と日付を書くよう案内した） |
| 2 | 9.2 の順 2 と順 3 が循環する。最短の `volatility` が 0 のときの寿命。変えられない外部の IdP の寿命。「重要な操作」と 3 条件の対応。roles の秒数を選ぶ規則（表の C-roles・AT-KC・AT-ENTRA・C-scope・AT-AGENT、そのほか 3・4） | 直した：`00_core.md` の 9.2 を、許す遅れを先に決める順に書き直した。順 2 は 3 区分（A：取り消せない・お金・他人のデータ・要求が「重要」と呼ぶ → 0 と問い合わせ、B：組織の AT の上限と同じ秒数を既定に、C：表示だけ）。順 3 は区分 A を除いた最短の `volatility` で決め、A と `never` だけなら組織の上限。外部の IdP の寿命は IdP の値と文書を書き、超えれば入口の `iat` の確認か問い合わせ（L5）。区分と既定の秒数は筆者の提案（追跡 #64） |
| 3 | 作り直しの入口で、`propagation_delay` に外部の AT と内部トークンの上限を足すか（表の C-roles の propagation_delay）。経路の遅れの書き方（C-dept） | 直した：9.2 の順 4 に、外部の AT と内部トークンの受け入れの上限を足す（IdP が複数なら最も長いもの）、入口が作り直すたびに問い合わせるなら内部だけ、と書いた（`catalog/subject_state_matrix.md` の内部トークンの行と同じ見方）。人手の経路は約束した最悪の秒数を書き、約束が無いことを 12. に。「上限なし」を表す値は台帳のスキーマに無いので、値を足すのは**残す**（スキーマの変更） |
| 4 | 行列にログアウトと委任の取り消しの行が無い。一部の操作にだけ効く対策を書けない。RT を出さない設計の RT の層（表の subject_states の行、そのほか 5） | 直した：`registry/README.md` の 13.2 に、一部の操作にだけ効く対策は弱いほうの結果を書き `basis` に操作ごとの止め方を書くこと、使わない層は `unused_layers` に書くこと、ログアウトと委任の取り消しを今どこに書くか（00_core の 9.1・9.2、目録の `revocation`、`act` などの行）。**行列に状態の行を足すのは残す**（カタログの変更で、#64 の範囲を超える） |
| 5 | `pairwise` の数える単位がそろっていない。MCP のツールと管理コンソールの行が無い（表の pairwise、そのほか 7） | 直した：13.3 に、単位は 3 つの種類で、行為者の数は数えず `note` に名前で書くこと。MCP のツールと管理コンソールの行を足した。00_core の 11. の文も「種類ごとに答える」にそろえた |
| 6 | `catalog_answers.yaml` の形（キーと型）が案内から見つからない（そのほか 1） | 直した：13. の冒頭に、形の見本の場所（`tools/claim_lint/RULES.md` の「網羅の規則の入力」と `new_design.py` の骨組み）を書いた。**JSON Schema を作るのは残す**（新しいスキーマで、#64 の範囲を超える） |
| 7 | 「トークン種別ごとの issuance_profile」と 7.1 の「設計書に 1 つ」が合わない（表の issuance_profile の単位、そのほか 2） | 直した：7.1 の冒頭に、`issuance_profile` はクライアントが発行者からトークンを得るところの選択で、種別ごとには書かないこと、入口の作り直しはホップと内部トークンの行、ツールの交換は `grants` の token_exchange と交換のホップで表すことを書いた。目録の行ごとに書けるのは `sender_constraint` だけで（3.2。独立点検で、最初に「種別ごとの列は無い」と書いた誤りを直した）、ほかの項目を種別ごとに書く列を足すのは**残す**（スキーマの変更。必要かはパイロットの後の記入で見る） |
| 8 | 9.2 が Full だけの 5.1 を参照し、Lite に組織の上限の出どころが無い（そのほか 9） | 直した：9.2 に、Lite と 5.1 をまだ決めていない Full は `tools/claim_lint/lifetime_caps.yaml` の既定の上限（L23 の値。AT と ID トークンは 3600 秒）を使う、と書いた |
| — | 表のそのほかの「一部」：sender_constraint（宛先の絞り込みで足りるか、一部の IdP だけ DPoP）、rt_strategy（送信者制約を見送ったとき）、request_protection（resource_indicators の基準）、at_format と `volatility` 0 の結びつき、I26 と組織の発行者（そのほか 8）、I26 の例の書き方（そのほか 6）、要求に部品の記述が無いとき（U02） | 直した：7.1 の各行に基準を足した（resource_indicators は RFC 9700 §2.3 と RFC 8707。ほかは筆者の提案）。13.1 に、`issuer: idp` は組織の発行者を含む利用者を認証する発行者のすべてを指すこと、要求に記述が無いときは前提を `assumption`・`note` と 12. に書くことを足し、I26 の行の例から I06 を分けて書いた |
| — | 要求の不足（client_type・tls_termination で、ポータルや入口の形が要求に無い） | 残す：案内でなく要求（brief）の不足。案内には、置いた前提を 12. に書くことを足した |
| — | I26 で委任を続けるか取り消すかの目安が無い | 残す：設計の判断で、書く場所（`note` と `subject_states`）だけを案内する。目安を決める根拠が手元に無い |

直した後の案内を、もう一度ほかのセッションで読み直してはいない。
