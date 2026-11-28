# 採点者・判定者に渡したもの（測り直し #91 の回 R2・R3）

> LLM による測定。人による検証ではない。

2 組目の [`../../../results/inputs/README.md`](../../../results/inputs/README.md) と切り分けの回の `../../../ablation-kind-tell/results/inputs/` と同じ作り方です。

| ファイル | 中身 |
| --- | --- |
| `scorer-R2-S1-instructions.txt`・`scorer-R2-S2-instructions.txt`・`scorer-R3-S1-instructions.txt`・`scorer-R3-S2-instructions.txt` | 採点者に Agent の prompt としてそのまま渡した指示の全文。切り分けの回の `scorer-S*-instructions.txt` から、作業フォルダ・ラベルの対応・測定の名前（「re-run of set 2 for #91, run R2／R3」）だけを替えた。採点者のフォルダには `rules/`（初回と 2 組目の `protocol.md` の写し）・`seeded_errors.yaml`・`designs/`（4 つの設計書を `materialize` したもの）・`outputs/`（その回の 12 件の出力。`D20-3-extra.md` は入れていない）だけを置いた |
| `scorer-R3-S3-instructions.txt` | 回 R3 で 2 人が食い違った 1 セル（D18-1 の D12）だけを決める 3 つ目の採点者への指示の全文。2 組目・切り分けの回には前例が無いので、S1 の文の頭と規則の説明をそのまま使い、課題だけを 1 セルに絞った。フォルダの中身は S1 と同じ（S1・S2 の出力は入れていない） |
| `judge-R2-C-instructions.txt`・`judge-R2-D-instructions.txt`・`judge-R3-C-instructions.txt`・`judge-R3-D-instructions.txt` | 判定者のフォルダに置いた指示の全文。切り分けの回の文から、フォルダ・ラベルの対応・測定の名前だけを替えた。Agent の prompt は 2 組目の README の 1 段落（フォルダの名前だけ違う） |
| `to_judge-R2-C.yaml`・`to_judge-R2-D.yaml`・`to_judge-R3-C.yaml`・`to_judge-R3-D.yaml` | 判定する指摘の一覧。seeded は、出力の表 (1) の指摘から、最終の得点で当てた指摘（2 人の和。食い違ったセルは 3 つ目の採点者のもの）を引いたものと、採点者が「当てていない」と挙げた開いた問いの気づき・指摘の後半。対照は表 (1) の全部 |

- 判定者のフォルダの `rules.md` は 2 組目の `../../../results/inputs/judge-rules.md` と同じ。ほかに `designs/`（その双子の 2 つの設計書）・`packet-extras/`（その 2 つの設計書の `sheet.md`・`ci-result.txt`。5be7cea を `git archive` でスクラッチに取り出して `packet` で作り、切り分けの回の判定者のものと同じことを確かめた）・`seeded_errors.yaml`（その双子の seeded の誤りだけ）・`findings/`（その双子の 6 件の出力）を置いた。採点者の出力・清掃の記録・ほかの回の結果は置いていない
- 指示の中のパス（取りまとめのセッションのスクラッチのフォルダ）は、渡したときのまま
