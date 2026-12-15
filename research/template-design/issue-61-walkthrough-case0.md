# 案 0 のテンプレートで、別のセッションがシナリオ C を辿り直した記録（#61）

- 作成方法：本資料は生成AI（Claude）を使って作成しました。**LLM のセッション 1 つによる 1 回の試行で、人による確かめではありません**（人による確かめは #20）
- 目的：#61 の完了基準「別の LLM のセッションが、シナリオ C の要求で Lite／Full の判定から記入欄の置き場所までを辿り、迷った点を記録している」を、案 0（P4 は Full だけ）のテンプレートで満たすこと。案 1 のときの記録は [`issue-61-walkthrough.md`](issue-61-walkthrough.md)
- 辿ったセッションには、案 1 の記録・パイロットの結果・この issue を渡していません。最後の 6 問は、前の記録と同じ問いです
- 以下は、セッションが書いた記録のままです（見出しの 1 行目だけを差し替えた）


## 1. やり方

- 開始：2026-12-16T02:17:09+09:00。終了：2026-12-16T02:18:39+09:00（`date -Iseconds` の値。端末の時計の値をそのまま書く。実際の作業は数十分かかった感覚があり、時計の値は疑わしい）
- 対象のコミット：`git rev-parse origin/main` = `d3aa98c7f6c9a3b47e1b85d33d8ebdd76ff91072`
- 作業の場所：`git archive origin/main` を scratch の `walk61/repo/` に展開した。リポジトリには何も書いていない。設計書は `walk61/repo/designs/scen-c/`
- 読んだもの：
  - `research/pilot/brief-C.md`
  - `templates/GETTING_STARTED.md`
  - `templates/README.md` の「Lite と Full の判定」〜「記入の順序」
  - `templates/profiles/P4_ai_agent_delegation.md` の全体
  - `templates/00_core.md` の冒頭と付録 D
  - `templates/registry/README.md` の 3.2 の一部（寿命〜注記の行）と 3.4
  - `templates/registry/token_types.schema.json` の `max_delegation_depth` 付近
  - `tools/new_design.py --help`、`tools/claim_lint/RULES.md` の grep の結果の行
  - 生成した `designs/scen-c/` のファイル、lint の出力
- 禁止のファイルの申告：
  - 開いていない：`templates/examples/**`、`templates/casestudy-*`、`templates/CHANGELOG.md`、`research/**`（brief-C を除く）、`docs/**`、`tools/tests/**`、issue・PR、git の履歴
  - ただし正直に書く点が 2 つある
  - (a) lint を動かすため、origin/main の全体（examples・research・docs を含む）を scratch に展開した。中身は読んでいない
  - (b) `grep -rn max_delegation_depth templates ...` を実行した。examples などの行は出力から除いたが、許可の範囲の `templates/runtime/negative_tests.md` の 1 行が出た。そこに「TASK_AT の max_delegation_depth 3」「記入例の H15」とあった。記入例の値の手がかりを見たことになる。自分の答え（2）はこれと違う値で、これに従っていない

## 2. 6 つの問いへの答え

### 2.1 crosses_boundary は組織の境界か、信頼の境界か

- 信頼の境界。答えは Yes
- 決め手：`templates/README.md`「問い 1 の「境界」は、組織の境界ではなく**信頼の境界**です。組織が 1 つでも、信頼しない部品にトークンが渡るなら Yes です」
- brief 側：`brief-C.md`「MCP サーバーは複数ありうる（例：A と B）。そのうち 1 つが悪意を持つことを想定する」

### 2.2 new_issuer：発行サービスは既存か新設か

- brief からは分からない。brief は「組織の内部のトークン発行サービスが発行する（時刻を進めて試すための模擬）」とだけ書く。答えは Yes
- 決め手：`templates/README.md`「問い 4 は、答えが分からないときは Yes にします。No と書くのは、既存の発行者だと確かめたときだけです」と、表の Yes の例 ③「**発行者が既存か新設かを確かめられない**（要求に書かれていない。確かめるまで Yes とし、既存と分かったら見直す）」

### 2.3 Lite か Full か

- Full。5 問のうち 3 問が Yes（crosses_boundary・delegation_or_exchange・new_issuer）
- 決め手：`templates/README.md`「**1 つでも Yes なら Full** にします」と「**P4（AI エージェントの委任）を使う設計は Full です。P4 に Lite はありません**」
- brief の題の「Lite で記入」とは食い違う。README「パイロットのシナリオ C（`research/pilot/scenario-c/`）は、Full に当たるケースを Lite の欄で書いています。どちらも測定の記録で、設計書の手本にはしません」で、Full とした

### 2.4 MCP の必須チェック表はどこに書くか

- `design.md` の付録 D。`new_design.py --profile full --use P4` で足された「P4_ai_agent_delegation：1. MCP の認可の必須チェック表」の表の「確かめ方」「確かめた結果」の列
- 決め手：`templates/profiles/P4_ai_agent_delegation.md` の 1.「記入欄（MCP を使う設計で書く。書く場所は `design.md` の付録 D）」
- 当てはまらない行（例：# 4 の固定のクライアント ID のプロキシ）は、行を残して「無い：理由」と書いた。決め手：`templates/00_core.md` 冒頭「その行の最初の記入の列に「無い：理由」と書きます」

### 2.5 P4 の 2〜9 を書くか、どこに

- 書く。1〜9 のすべてを付録 D に書く
- 決め手：`templates/profiles/P4_ai_agent_delegation.md`「P4 を使う設計では、1.〜9. のすべてを書きます（当てはまらない記入欄は、消さずに「無い」と理由を書く）」と「記入欄を書く場所：設計書（`design.md`）の付録 D」
- 判断そのものは台帳に書き、付録 D には要約と ID を書く。決め手：`templates/00_core.md` 付録 D「判断そのものは台帳に 1 回だけ書き、ここには決めたことの要約と、台帳・目録の ID を書きます」

### 2.6 max_delegation_depth をどこに、どう書くか

- 場所：`token_types.yaml` の `token_types[]` の行の列 `max_delegation_depth`（整数、0 以上）。あわせて付録 D の P4 の 7.「上限」の行に要約と ID
- 決め手：`templates/profiles/P4_ai_agent_delegation.md` の 7.「この項目と `token_types[].max_delegation_depth`（台帳の README の印は「Full のみ」）は、委任のある設計で必ず書きます」。`templates/registry/README.md` の 3.2「`max_delegation_depth` | 委任の連鎖の深さ | act の入れ子の上限（組織の規則）」
- どの行か：`ACCESS_TOKEN`（`kind: access_token`）を採用にして書いた。交換で作るトークンも AT で、MCP サーバーと請求書の API が受け取るため。**決め手なし**。「どの種別の行に書くか」を示す文は見つからなかった。`token_types.yaml` の先頭のコメント「採用する行は、ホップ・台帳の carried_in・カタログへの回答から参照する ID に直してよい」から、ID を変えてよいことだけ分かる。交換の前の AT と交換の後の AT を別の行に分けてよいかは書いていない
- 段の数え方：act の入れ子の数で数えた。エージェント→ツールの 2 段は act が 2 つ（外側の act がツール、内側の act がエージェント）で、値は 2。**決め手なし**。README の「act の入れ子の上限」は、act が 1 つで 1 と数えるのか、利用者を含めて数えるのか、brief の「段」と同じ単位なのかを決めていない
- 値：2。brief の 7. の 1 で 3・4 段は書き手が決める。P4 の 7.「上限は組織の規則として決めます」。正規の最大（C11 の 2 段）に合わせた

## 3. 迷った点

1. **Lite で作るか Full で作るか（手順 1）**：brief の題は「Lite で記入」。GETTING_STARTED 手順 1「Full の骨組み（Lite か Full かをまだ決めていないときも、これで始める）」で、Full で作った
2. **crosses_boundary**：組織は 1 つなので No か、悪意の MCP サーバーで Yes か。決め手：README「組織が 1 つでも、信頼しない部品にトークンが渡るなら Yes です」
3. **new_issuer**：「組織の内部の」発行サービスは既存とも読める。決め手：README「問い 4 は、答えが分からないときは Yes にします」
4. **regulated**：支払いと振込先の口座を扱うので Yes に倒すか。README の例は「FAPI への適合が要る金融の API」「要配慮個人情報」で、どちらも brief に無い。No にした。ただし README「迷ったら Yes（Full）にします」もある。今回は Full が他の問いで決まっているので、結果は変わらない。**決め手なし**（口座番号が規制に当たるかを判断する文が無い）
5. **multitenant**：brief の 7. の 9「テナントを表す値を持つか」に引かれた。決め手：README の No の例 ①「1 つの組織の社員だけが使う社内システム」
6. **brief の題の「Lite で記入」と判定の食い違い**：決め手：README「Yes があるのに Lite の欄で書いた設計書は…Full に書き直すよう返します」と、パイロットのシナリオ C は測定の記録で手本にしない、という文
7. **P1 を使うか**：portal（利用者が自分で使うクライアント）があり、C12 は利用者のトークンの借用。brief はブラウザのログインを書いていない。P1 を足した。**決め手なし**（README の表は「人がブラウザでログインし」。portal がブラウザかどうかは brief に無い）
8. **P5 を使うか**：ツール→請求書の API は組織の内側なので P5 か。決め手：P4「エージェントの実行基盤・ツールサーバー・上流の API の境界に P4 を書く」。P5 は使わなかった
9. **M_sender_constraint を使うか**：発行方式の `sender_constraint` はまだ決めていない。README の条件「none 以外のとき」は、決めた後でないと判定できない。呼び出し元は mTLS で識別できる前提（brief 2.）なので足した。**決め手なし**（決める前に `--use` するかの順序の文が無い。README「書くのは、台帳を書いた後の 10. の前でよい」から、後で足してもよいとは読める）
10. **M_privacy_minimization を使うか**：利用者の ID と振込先の口座がクレームに載るかは未定。条件は `pii_category` で、台帳を書く前は判定できない。足した。**決め手なし**（9 と同じ理由）
11. **M_idp_keycloak を使うか**：brief は Keycloak を「使える」とだけ書く（7. の 8）。発行者を決めていないので足さなかった。決め手：README「M_idp_keycloak | 発行者が Keycloak のとき」
12. **M_authz_pdp を使うか**：承認の内容・scope を認可に使うので足した。決め手：README「認可に使うクレーム（`usage: authz`）があるとき」
13. **max_delegation_depth を書く行**：ACCESS_TOKEN か、別の種別（TXN_TOKEN・INTERNAL_TOKEN・ID_JAG）か、交換後の AT を別の行に分けるか。**決め手なし**
14. **段の数え方**：act の数か、利用者を含む主体の数か。**決め手なし**
15. **深さの値（2・3・4）**：決め手：P4 の 7.「上限は組織の規則として決めます」。値そのものは書き手の判断
16. **深さを拒む場所**：交換のときか、受け手か。P4 の 7. の候補「交換を担う部品／受け手／両方」から「両方」を選んだ。根拠の文は候補だけで、**決め手なし**（選ぶのは書き手）
17. **hops.yaml を残すか**：Full なので残す。決め手：GETTING_STARTED 手順 1「**Full では経路のホップを書きます**」。lint の TODO「ホップを書く。ホップの無い設計（Lite）は hops.yaml を置かない」も同じ
18. **当てはまらない記入欄の書き方**：表ごと消すか、行に書くか。決め手：`templates/00_core.md` 冒頭「節と表を消さずに、表の最初の列に「無い」と書き、同じ行にそう言える理由を 1 つ書きます」。P4 の 1. の # 4 に「無い：…」と書いた
19. **5 問の答えを書いても lint の件数が変わらない**：Full の lint は 5 問を見ないため。決め手：GETTING_STARTED「Lite の 5 問の空欄は、`--profile lite` のときだけ warn で出ます（L73。Full では 5 問を見ません）」。設計書の冒頭にも写す必要がある（README「設計書の冒頭にも写します」）。今回は冒頭には写していない
20. **lint が scratch で動かない**：`tools/` と `templates/` だけを展開したら、`catalog_check`・`check_slide_refs`・`deck/slide_ids.json` が無くて落ちた。全体を展開して動かした。手引きには「リポジトリの全体が要る」とは書いていない。**決め手なし**（`templates/` だけを写して使う人は同じところで止まる）

## 4. lint の出力（件数）

| 回 | 時点 | error | warn | info | 規則ごと |
| --- | --- | --- | --- | --- | --- |
| 1 | 空の Full の骨組みを作った直後 | 266 | 3 | 1 | TODO 54、R4 98、R2 64、R1 34、L13 11、R9 4、R3 1（error）。R6 3（warn）、R6 1（info） |
| 2 | 5 問・`--use`・P4 の 1.# 4 と 7. の上限・ACCESS_TOKEN の採用と深さを書いた後 | 274 | 4 | 1 | R1 が 34→42（ACCESS_TOKEN を採用にして必須の列が空）。L21 の warn が 1 件増えた（採用の ACCESS_TOKEN がどこからも参照されていない）。ほかは同じ |

- SCHEMA は 2 回とも 0 件
- 手引きの見込み（「Full で 260 件ほど」）と 1 回目の 266 件は合う
- error が増えたのは、採用にした行の必須の列がまだ空のため。手順 4 で埋める作業の一覧になる
