# 点検の記録：攻撃のテストを Keycloak 26.8.0 で実行し、シナリオ B のトークンを CI の発行側 Schema で検証する（#8・#19、PR #128）

- 点検：作成とは別の LLM のセッション（Claude）が点検し、小さな指摘は直した（2026-12-21）。Keycloak の live の実行はしていない（記録を読んだ）。offline の実行と CI の検査は手元で流した
- 人による点検は未実施（#20）。作成者が 1 日以上空けた見直しも未実施
- 区分は 誤り／過大／不一致／曖昧（`templates/CONTRIBUTING.md` の 2.）

## 点検した件数

| 対象 | 件数 |
| --- | --- |
| live の攻撃の変種（alg-none・aud-wrong・expired・nested-act・req-wl-changed・tctx-mismatch） | 6/6 が、述べた 1 か所だけを変え、その変更に対応する理由（alg-not-allowed・aud-mismatch・expired・lifetime-too-long・actor-not-allowed ほか）で拒否を確かめている |
| 署名し直す変種の対照（変えずに署名し直しただけのものの受理） | aud-wrong で毎回確かめている。expired の exp を文字列にした変種と alg-none の最後の変種は同じ受け手・同じ署名し直しを使う |
| 参照の発行者のトークン（nested-act・req-wl-changed・tctx-mismatch）の表示 | 3/3 が、Keycloak の発行でないこと（iss に example、試験用の鍵 sts-es256・tts-es256、sub だけが Keycloak 由来）をテストの確認・negative_tests.md・観測の記録に書いている |
| 「規則なし」の理由 | 4 件のうち 3 件は成り立つ。1 件（case-variant）は規則がある（下の指摘） |
| C-jti の上限 43 バイト | `onrtac:`（7 バイト）＋UUID（36 バイト）＝43。base64url ではなく接頭辞つきの UUID。fixture の実測と一致。シナリオ A の C-jti はもとから 43 で、A の台帳・Schema は変わっていない |
| シナリオ B の ID トークン | `render --validate` で再現：at_hash・jti・typ が宣言外、aud が文字列 |
| 凍結の記録（`research/runtime/*-2026-11-23.*`、review.yaml） | 変更なし。`review-report-2026-11-23.md` は生成部分（C-jti が「前回の確認から変更あり」）だけが変わり、手で書く節は変わっていない |
| 記録の形 | `run-live-`・`run-offline-`・`keycloak-observations-` の日付つきの組で、2026-11-23 の形と同じ。環境・image id・後始末の確認つき |

参照の発行者を #8 の完了基準「ケーススタディの環境の 1 つで実行する」に数えるか：**数える**。シナリオ B の設計では Txn-Token と TASK_AT の発行者は Keycloak ではなく TTS・STS で、Keycloak 26.8.0 はそれらを出さない（観測で確かめた）。受け手・Keycloak・Postgres は live の環境で動き、主体は Keycloak が出した実物である。ただし TTS・STS は参照の実装で製品ではないので、この 3 件は「製品の TTS・STS の振る舞い」の証拠にはならない。

## 指摘と反映

| 対象 | 区分 | 指摘 | 直し方 |
| --- | --- | --- | --- |
| `negative_tests.md` の case-variant | 誤り | 「台帳には比べ方の欄が無い」は事実でない。台帳に `value_normalization`（`case`・`compare`）があり、R13 が authz・identifier の文字列のクレームにその宣言を求める（記入例 A の C-tenant-id・C-user-id・C-roles は `case: as_is`・`compare: exact`） | `lint:R13` を付け、規則は宣言まで、実際の比べ方はこのテストが見ると書いた。`cases_offline.py` に `lint=['R13']` を足し、`run-offline-2026-12-21` を取り直した（35/35、210） |
| `docs/claims/`（エディタのデータ） | 不一致 | C-jti を 43 にした後の作り直しが反映されておらず、`build_claims_viewer.py --check` が落ちた（sample-b の DPOP の最悪のサイズが 841 バイトのまま。今は 850 バイト）。PR の browser の CI の失敗もこれと同じ時期 | 作り直し、`--check` が通ることを確かめた |
| `templates/CHANGELOG.md` | 不一致 | `templates/` を変えたのに、変更の記録が無い | 未リリースの「追加」に足した |
| PR の本文の (b) の表 | 不一致 | 規則を付けたのは 6 件でなく 7 件（case-variant に R13） | この記録で正す（本文は変えていない） |

反映しなかった指摘は無い。

## 残ること

- シナリオ B の ID トークンは CI で検証していない（#19 に残る）。直すには C-jti・C-typ-claim の `carried_in` に IDT を足し、at_hash の行を新しく作り、C-aud の形（IDT では文字列）を種別ごとに書き分ける必要がある。レビュー済みの行を複数変え、行を 1 つ足すので、小さな直しとは判断しなかった
- C-jti は DPoP の proof・LOGOUT の jti も同じ行なので、上限 43 はそれらにも効く（緩む向き。今の値域では影響なし）
- live の実行は作成者の手元の 1 回だけで、点検では流していない
- nested-act の TASK_AT は、sub・jti 以外の値が見本（`golden.task_payload`）から来る

- 作成方法：本資料は生成AI（Claude）を使って作成しました。LLM による整理で、人による検証ではありません
