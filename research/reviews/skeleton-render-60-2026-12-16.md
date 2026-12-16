# 点検の記録：new_design.py の骨組みと render の表の誤りを直す（#60、PR #69）

- 点検：作成とは別の LLM のセッション（Claude）が、PR #69 を 2 回点検した（独立点検・再点検。2026-11-25）。その指摘と反映を、ここに写す。PR #69 は #61 と同じ PR なので、#61 の分も並べる。あわせて、別の LLM のセッション（Claude）が、origin/main（d3aa98c）の手順の記述と道具の動きを、読むだけで点検した（2026-12-16）。骨組みは一時フォルダーに作り、リポジトリは変えていない
- 人による点検は未実施（#20）。作成者が 1 日以上空けた見直しも未実施
- 区分は 誤り／過大／不一致／曖昧（`templates/CONTRIBUTING.md` の 2.）
- 元の点検：[独立点検](https://github.com/Takenori-Kusaka/jwt-claims-guide/pull/69#issuecomment-7163664749)（要修正 3 件）→ [対応](https://github.com/Takenori-Kusaka/jwt-claims-guide/pull/69#issuecomment-7164490486)（13 件すべて反映）→ [再点検](https://github.com/Takenori-Kusaka/jwt-claims-guide/pull/69#issuecomment-7165930713)（マージ可）

## 点検した件数

| 対象 | 件数 |
| --- | --- |
| #60 の完了基準（完了の定義を除く） | 8/8 を満たす |
| TODO と SCHEMA の分かれ方（PR の独立点検） | 値を 29 通りに変えて、形の違う値はすべて SCHEMA、空の値はすべて TODO（error のまま） |
| 根拠の抜き取り（PR の独立点検。変えた文から） | 12 件。合わないのは下の表の誤り・過大の 2 件 |
| `GETTING_STARTED.md` の手順 1 の記述（2026-12-16） | 9/9 が、main で作った骨組み（Lite・Full・Lite＋`--with-hops`・`hops.yaml` を消した Full）の実行と合う（目録 17 種類、網羅の節 5 つ、SCHEMA 0、空欄は TODO の error、R2 は Lite で warn・Full で error、L73 は `--profile lite` だけ、LOAD は Lite で info・Full で warn） |
| `templates/CHANGELOG.md` の #60 の項目（2026-12-16） | 7/7 が main のコードと合う（`render` の 3 つは `test_claim_lint_render.py` で確かめ、84 件合格） |
| パイロットの 2 つの設計書の `render --check`（2026-12-16） | 2/2 が OK |

仕様の節・IdP の値・「対象外」の行は、この PR に無い。

## 指摘と反映

| 対象 | 区分 | 指摘 | 直し方 |
| --- | --- | --- | --- |
| `docs/claims/editor.js` | 不一致 | claim_lint が古い間、同じ欄が SCHEMA（ブラウザ）と TODO（古い claim_lint）の 2 件で出る（53 欄が重複） | 古い間は TODO も隠す。テスト `test_a_blank_field_is_shown_once_while_claim_lint_is_stale`（684c0bd） |
| `templates/GETTING_STARTED.md` の手順 1 | 誤り | 「Lite の 5 問の空欄は error」。L73 の warn | `--profile lite` のときだけ warn と書いた（684c0bd） |
| `templates/00_core.md`、`tools/claim_lint/core.py` | 曖昧 | Full でも `hops.yaml` を消すと、ホップを読む 7 つの規則が黙って何も見なくなる | Full では LOAD を warn に。「置かない」を Lite に限った（684c0bd） |
| `tools/claim_lint/core.py` | 曖昧 | 中身が空の `hops.yaml` が何も出ずに通る | 無いときと同じ LOAD を出す（684c0bd） |
| `templates/README.md`、`new_design.py --profile lite` | 曖昧 | Lite でホップを書く設計（DB の接続）の始め方が無い | `--with-hops` を足し、手順 1 に書いた（684c0bd） |
| PR の「ほかの作業との重なり」 | 不一致 | #58・#56・#67 と重なるファイルが漏れている。再点検で `test_claims_editor_ui.py` も | PR の本文を直した |
| `tools/new_design.py`（付録 D の 1 行） | 曖昧 | 再点検：「答えを書く欄はテンプレートにある」が、テンプレートに書き込むように読める | 「テンプレートのファイルには書き込まない」と書いた（575022c） |
| `p4-lite-options.md`・PR の戻し方（#61 の分） | 過大 | `git revert 2af0afa` で案 1 だけが外れる、は言い過ぎ | 置き場所の 2 行を別のコミットにし、戻す対象を 1e32b33 にした（1b1cd67・684c0bd・1e32b33） |
| `new_design.py --use`（#61 の分） | 不一致 | `M_data_layer` の 5. などで、書く場所が 2 つになる | 付録 D には参照の 1 行だけを書く（684c0bd） |
| `p4-lite-options.md`（#61 の分） | 曖昧 | 「P4 は Full だけ」が案に無い。2 つの決定の掛け合わせが無い | 案 0 と 6. の 5 点目を足した（684c0bd） |
| `templates/README.md` の P4 の行（#61 の分） | 不一致 | 「自分の権限で」が無い | 足した（684c0bd） |
| `research/template-design/pilot.md`（#61 の分） | 不一致 | 「P4 を使う Lite の設計は定義上ありえない」が残る | 委任・交換がある場合に限る、と書いた（684c0bd） |
| `p4-lite-options.md`（#61 の分） | 過大 | 「Full は Lite の欄の 1.9 倍」は題材の違う 2 つの設計書の数 | 題材が違うと書いた（684c0bd） |

この点検（2026-12-16）で新しく見つけた指摘は無い。

## 反映しなかった指摘

- `docs/claims/editor.js`：claim_lint が古い間、空の欄はブラウザの SCHEMA として出る（空の雛形で 78 件。fresh になると TODO）。PR #72（#67）に引き継ぐとされたが、main の `editor.js:909`〜`:914` でも同じ。重複は出ない
- 配列の所に文字列を書く（`claims: "x"`・`hops: none`）と、SCHEMA の前に `AttributeError` で落ちる：main も同じで、この PR の範囲の外
- L72 の穴（`status` を書かないと 25 問の必須が外れる）：#73 にした

## 残ること

- 骨組みの error の数は、main で Lite 103（TODO 53）・Full 266（TODO 54）・Lite＋`--with-hops` 104（TODO 54）。PR の本文の Full 264 は、後のカタログの追加で変わった。リポジトリの文書には件数を書いていない
- ホップの無い Full の設計は、LOAD の warn だけで CI を通る。error にするかは作成者の決定に残っている（`p4-lite-options.md` の 6. の 6）

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による整理で、人による検証ではありません
