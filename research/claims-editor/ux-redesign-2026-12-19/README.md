# エディターの作り直しのスクリーンショット（#67、2026-12-19 に撮り直し）

- 作成方法：本資料は生成AI（Claude）を使って作成し、筆者が確認して公開しています。人による点検は未実施（#20）
- 撮った版：main の a8afd85（#72・#78・#102 のマージの後）。前の [../ux-redesign/](../ux-redesign/) は #78 と #102 の前の版なので、残したまま、ここに撮り直した
- 撮り方：`CLAIMS_EDITOR_REDESIGN=research/claims-editor/ux-redesign-2026-12-19 python -m pytest -q tools/tests/test_claims_review_ui.py tools/tests/test_claims_detail_ui.py`（ヘッドレスの Chromium。28 件合格）。名前の先頭は窓の幅（px）
- ファイルと画面の対応は、[../ux-redesign/README.md の 1.](../ux-redesign/README.md) の表と同じ。`review-network-log.json` はレビューの流れの間の通信（このサイトへの GET だけ）
- テストは時計を固定して動くので、要確認の行の数（抜き取りの種が日付で決まる）は、手で開いたときと 1 行違うことがある
