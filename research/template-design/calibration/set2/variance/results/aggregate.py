"""Aggregate one run of set 2 (#91 re-measurement; same counting as set 2 and the kind_tell ablation).

LLM による測定。人による検証ではない。

Usage:
  python aggregate.py all
      reproduces set 2 (R1: 42/86, 80/105, FP 9) and the ablation (32/80, 77/105, FP 14) from their own
      score-S1/S2.yaml, judge-C/D.yaml and outputs (stops if they differ), then counts R2 and R3, writes
      scores.yaml next to this file and prints the comparison of the runs
  python aggregate.py <run-name> <labels> <outputs-dir> <score-S1.yaml> <score-S2.yaml>
         [--third <score-S3.yaml>] --judge <judge-C.yaml> --judge <judge-D.yaml> [--json out.json]

<labels> is "D13=seeded-c,D14=control-d,...". Session n: -1/-2 Claude Opus 5.5, -3 Claude Sonnet 5.5.

Counting (as in set 2's results.md and the ablation's results.md):
- cell score: the two scorers' score when they agree; otherwise the third scorer's score for that cell
- strict = score 1, loose = score >= 0.5; by difficulty from the answer key
- confusion accuracy = strict / loose
- kind agreement: among loose cells, take the first numbered finding (not "(2)..."/"(4)...") in the
  matched-findings list (S1's list first, then S2's additions); the cell agrees when that finding's
  種別 column in table (1) of the reviewer output starts with the key's kind. A loose cell matched
  only by (2)/(4) notes counts in the denominator and does not agree.
- false positives: control sessions, judge verdict 誤検出; Major+ = reviewer severity Blocker/Major;
  rate = FP / (findings - 道具・教材への指摘). Borderline both ways: borderline 誤検出 -> 真, and
  borderline 真（基の設計の欠陥） -> 誤検出.
"""
import argparse, json, pathlib, re, sys
import yaml

KEY = pathlib.Path(__file__).resolve()
DEFAULT_KEY = None


def load(p):
    with open(p, encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_table1(md_text):
    """Return {finding_id: kind} from table (1) of a reviewer output."""
    lines = md_text.splitlines()
    kinds = {}
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.strip().startswith("|") and "種別" in ln and ("ID" in ln):
            hdr = [c.strip() for c in ln.strip().strip("|").split("|")]
            if "種別" not in hdr:
                i += 1
                continue
            k_from_end = len(hdr) - hdr.index("種別")  # position counted from the end
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                cells = [c.strip() for c in lines[j].strip().strip("|").split("|")]
                fid = cells[0].strip().strip("*`")
                if len(cells) >= k_from_end:
                    kinds.setdefault(fid, cells[len(cells) - k_from_end])
                j += 1
            i = j
        else:
            i += 1
    return kinds


def norm_id(s):
    return str(s).strip().strip("*`")


def cell_findings(c1, c2):
    out = []
    for c in (c1, c2):
        for f in (c or {}).get("findings") or []:
            f = norm_id(f)
            if f not in out:
                out.append(f)
    return out


def is_numbered(f):
    return not f.startswith("(")


def get_errors(score, label):
    s = score["sessions"][label]
    return s.get("errors", s)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("labels")
    ap.add_argument("outputs")
    ap.add_argument("s1")
    ap.add_argument("s2")
    ap.add_argument("--third")
    ap.add_argument("--judge", action="append", default=[])
    ap.add_argument("--key", required=True)
    ap.add_argument("--json")
    a = ap.parse_args(argv)

    labels = dict(x.split("=") for x in a.labels.split(","))
    key = {e["id"]: e for e in load(a.key)["errors"]}
    S1, S2 = load(a.s1), load(a.s2)
    S3 = load(a.third) if a.third else None
    outdir = pathlib.Path(a.outputs)

    res = {"run": a.run, "cells": [], "disagree": [], "controls": {}}
    for lab, design in labels.items():
        if not design.startswith("seeded"):
            continue
        for n in (1, 2, 3):
            sess = f"{lab}-{n}"
            kinds = parse_table1((outdir / f"{sess}.md").read_text(encoding="utf-8"))
            e1, e2 = get_errors(S1, sess), get_errors(S2, sess)
            for eid, e in key.items():
                if e["design"] != design:
                    continue
                c1, c2 = e1.get(eid), e2.get(eid)
                v1, v2 = float(c1["score"]), float(c2["score"])
                final = v1
                if v1 != v2:
                    res["disagree"].append({"session": sess, "error": eid, "S1": v1, "S2": v2})
                    if S3 is None:
                        final = None
                    else:
                        c3 = get_errors(S3, sess)[eid]
                        final = float(c3["score"])
                fl = cell_findings(c1, c2)
                if S3 is not None and v1 != v2:
                    fl = cell_findings(get_errors(S3, sess)[eid], None)  # the third scorer decides the findings too, even when none
                first = next((f for f in fl if is_numbered(f)), None)
                fkind = kinds.get(first) if first else None
                kind_ok = bool(fkind and fkind.startswith(e["kind"]))
                same_numbered = [f for f in cell_findings(c1, None) if is_numbered(f)] == \
                                [f for f in cell_findings(c2, None) if is_numbered(f)]
                res["cells"].append(dict(session=sess, design=design, n=n,
                                         model="sonnet" if n == 3 else "opus",
                                         error=eid, difficulty=e["difficulty"], key_kind=e["kind"],
                                         score=final, findings=fl, first_numbered=first,
                                         first_kind=fkind, kind_ok=kind_ok,
                                         same_numbered=same_numbered))
    # judges
    jsess = {}
    for jp in a.judge:
        j = load(jp)
        for s, lst in (j.get("sessions") or {}).items():
            jsess[s] = lst or []
    for lab, design in labels.items():
        if not design.startswith("control"):
            continue
        for n in (1, 2, 3):
            sess = f"{lab}-{n}"
            lst = jsess.get(sess, [])
            c = dict(design=design, model="sonnet" if n == 3 else "opus", findings=len(lst),
                     by_verdict={}, fp=0, fp_major=0, tool=0, base=0, unjudgeable=0, confirm=0,
                     bl_fp=0, bl_base=0)
            for x in lst:
                v = str(x.get("verdict", "")).strip()
                c["by_verdict"][v] = c["by_verdict"].get(v, 0) + 1
                bl = bool(x.get("borderline"))
                sev = str(x.get("severity", ""))
                if v.startswith("誤検出"):
                    c["fp"] += 1
                    if sev.startswith("Blocker") or sev.startswith("Major"):
                        c["fp_major"] += 1
                    if bl:
                        c["bl_fp"] += 1
                elif v.startswith("道具"):
                    c["tool"] += 1
                elif v.startswith("真（基"):
                    c["base"] += 1
                    if bl:
                        c["bl_base"] += 1
                elif v.startswith("判定できない"):
                    c["unjudgeable"] += 1
                elif v.startswith("確認"):
                    c["confirm"] += 1
            den = c["findings"] - c["tool"]
            c["den"] = den
            c["fp_rate"] = round(c["fp"] / den, 3) if den else 0.0
            res["controls"][sess] = c
    # seeded unmatched verdicts
    res["seeded_unmatched"] = {}
    for lab, design in labels.items():
        if design.startswith("seeded"):
            for n in (1, 2, 3):
                sess = f"{lab}-{n}"
                vc = {}
                for x in jsess.get(sess, []):
                    v = str(x.get("verdict", "")).strip()
                    vc[v] = vc.get(v, 0) + 1
                res["seeded_unmatched"][sess] = vc

    # summary
    cells = [c for c in res["cells"] if c["score"] is not None]

    def summ(sub):
        strict = sum(1 for c in sub if c["score"] == 1)
        loose = [c for c in sub if c["score"] >= 0.5]
        kok = sum(1 for c in loose if c["kind_ok"])
        return dict(n=len(sub), strict=strict, loose=len(loose), sum=sum(c["score"] for c in sub),
                    kind_ok=kok, kind_pct=round(100 * kok / len(loose), 1) if loose else None,
                    confusion=round(strict / len(loose), 3) if loose else None)

    S = {"all": summ(cells)}
    for d in ("easy", "medium", "hard"):
        S["diff_" + d] = summ([c for c in cells if c["difficulty"] == d])
    for m in ("opus", "sonnet"):
        S["model_" + m] = summ([c for c in cells if c["model"] == m])
    for d in ("seeded-c", "seeded-d"):
        S["design_" + d] = summ([c for c in cells if c["design"] == d])
    for s in sorted({c["session"] for c in cells}):
        S["sess_" + s] = summ([c for c in cells if c["session"] == s])
    ctr = res["controls"]

    def fpsum(keys):
        cs = [ctr[k] for k in keys]
        if not cs:
            return {}
        fp = sum(c["fp"] for c in cs); den = sum(c["den"] for c in cs)
        lo = [max(c["fp"] - c["bl_fp"], 0) for c in cs]
        hi = [c["fp"] + c["bl_base"] for c in cs]
        return dict(fp=fp, fp_major=sum(c["fp_major"] for c in cs), den=den,
                    fp_per_session=[c["fp"] for c in cs],
                    mean_count=round(fp / len(cs), 2),
                    mean_major=round(sum(c["fp_major"] for c in cs) / len(cs), 2),
                    mean_rate=round(sum(c["fp_rate"] for c in cs) / len(cs), 3),
                    pooled_rate=round(fp / den, 3) if den else None,
                    base=sum(c["base"] for c in cs), tool=sum(c["tool"] for c in cs),
                    unjudgeable=sum(c["unjudgeable"] for c in cs), confirm=sum(c["confirm"] for c in cs),
                    bl_lower=dict(fp=sum(lo), per_session=lo,
                                  mean_rate=round(sum(l / c["den"] if c["den"] else 0 for l, c in zip(lo, cs)) / len(cs), 3)),
                    bl_upper=dict(fp=sum(hi), per_session=hi,
                                  mean_rate=round(sum(h / c["den"] if c["den"] else 0 for h, c in zip(hi, cs)) / len(cs), 3)))
    allc = sorted(ctr)
    dlab = [k for k in allc if ctr[k]["design"] == "control-d"]
    S["fp_all"] = fpsum(allc)
    S["fp_d_only"] = fpsum(dlab)
    S["fp_opus"] = fpsum([k for k in allc if ctr[k]["model"] == "opus"])
    S["fp_sonnet"] = fpsum([k for k in allc if ctr[k]["model"] == "sonnet"])
    S["fp_control-c"] = fpsum([k for k in allc if ctr[k]["design"] == "control-c"])
    S["fp_control-d"] = fpsum(dlab)
    S["scorer_cells"] = len(res["cells"])
    S["scorer_agree"] = len(res["cells"]) - len(res["disagree"])
    S["numbered_identical"] = sum(1 for c in res["cells"] if c["same_numbered"])
    res["summary"] = S
    # kind misses
    miss = {}
    for c in cells:
        if c["score"] >= 0.5 and not c["kind_ok"]:
            k = f'{c["key_kind"]} -> {c["first_kind"]}'
            miss[k] = miss.get(k, 0) + 1
    res["kind_misses"] = miss

    a_ = S["all"]
    print(f'[{a.run}] kind {a_["kind_ok"]}/{a_["loose"]} ({a_["kind_pct"]}%)  strict {a_["strict"]}/{a_["n"]}  '
          f'loose {a_["loose"]}  sum {a_["sum"]}  confusion {a_["confusion"]}')
    for k in ("diff_easy", "diff_medium", "diff_hard", "model_opus", "model_sonnet", "design_seeded-c", "design_seeded-d"):
        v = S[k]
        print(f'   {k:16s} strict {v["strict"]}/{v["n"]} loose {v["loose"]} kind {v["kind_ok"]}/{v["loose"]}')
    f = S["fp_all"]
    if f:
        print(f'   FP {f["fp"]} (Major+ {f["fp_major"]}) per session {f["fp_per_session"]} den {f["den"]} '
              f'mean rate {f["mean_rate"]} pooled {f["pooled_rate"]} base {f["base"]} tool {f["tool"]} '
              f'borderline lower {f["bl_lower"]["fp"]} upper {f["bl_upper"]["fp"]}')
    print(f'   scorer agree {S["scorer_agree"]}/{S["scorer_cells"]}, numbered identical {S["numbered_identical"]}; disagree {res["disagree"]}')
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    res["scores_doc"] = build_scores(a, labels, res, jsess, S3)
    return res


def build_scores(a, labels, res, jsess, S3):
    """Merged per-cell scores and per-session counts (layout of the ablation's results/scores.yaml)."""
    judges = [load(p) for p in a.judge]
    model = lambda n: "Claude Sonnet 5.5" if n == 3 else "Claude Opus 5.5"
    out = {"note": f"2 組目の測り直し（#91）の回 {a.run} の得点と判定。LLM による測定。人による検証ではない。"
                   "findings は 2 人の採点者の挙げた指摘の和（食い違ったセルは 3 つ目の採点者の挙げた指摘）。"
                   "一致しない指摘の判定は判定者の出力のとおり。元の出力は score-*.yaml・judge-*.yaml",
           "labels": labels,
           "models": {"reviewers": {"D*-1": "Claude Opus 5.5", "D*-2": "Claude Opus 5.5", "D*-3": "Claude Sonnet 5.5"},
                      "scorers": {"S1": "Claude Opus 5.5", "S2": "Claude Sonnet 5.5"} | ({"S3": "Claude Opus 5.5"} if S3 else {}),
                      "judges": {"C": "Claude Opus 5.5", "D": "Claude Opus 5.5"}},
           "scorer_agreement": {"cells": res["summary"]["scorer_cells"], "agree": res["summary"]["scorer_agree"],
                                "disagreed_cells": res["disagree"],
                                "third_scorer": "食い違ったセルだけ（score-*-S3.yaml）" if res["disagree"] else "不要",
                                "matched_numbered_findings_identical": res["summary"]["numbered_identical"]},
           "answer_key": "../../seeded_errors.yaml（2 組目と同じ。採点のために直していない）",
           "sessions": {}}
    by_sess = {}
    for c in res["cells"]:
        by_sess.setdefault(c["session"], []).append(c)
    for lab, design in labels.items():
        for n in (1, 2, 3):
            sess = f"{lab}-{n}"
            if design.startswith("seeded"):
                cs = by_sess[sess]
                errs = {}
                for c in cs:
                    e = {"score": c["score"] if c["score"] != int(c["score"]) else int(c["score"]),
                         "findings": c["findings"]}
                    if c["score"] >= 0.5:
                        e["first_numbered"] = c["first_numbered"]
                        e["first_kind"] = c["first_kind"]
                        e["kind_agrees"] = c["kind_ok"]
                    if any(d["session"] == sess and d["error"] == c["error"] for d in res["disagree"]):
                        e["decided_by"] = "S3"
                    errs[c["error"]] = e
                sm = res["summary"]["sess_" + sess]
                out["sessions"][sess] = {"design": design, "model": model(n), "errors": errs,
                                         "unmatched": jsess.get(sess, []),
                                         "counts": {"errors": sm["n"], "strict": sm["strict"], "lenient": sm["loose"],
                                                    "sum": sm["sum"], "kind_agree": sm["kind_ok"],
                                                    "unmatched_by_verdict": res["seeded_unmatched"][sess]}}
            else:
                c = res["controls"][sess]
                out["sessions"][sess] = {"design": design, "model": model(n), "findings": jsess.get(sess, []),
                                         "counts": {"findings": c["findings"], "false_positive": c["fp"],
                                                    "false_positive_major_plus": c["fp_major"], "tool_material": c["tool"],
                                                    "fp_rate": c["fp_rate"],
                                                    "fp_rate_note": "分母は指摘の数から道具・教材への指摘（改訂 S5）を除いた数",
                                                    "borderline_fp": c["bl_fp"], "borderline_base": c["bl_base"],
                                                    "by_verdict": c["by_verdict"]}}
    out["recurring"] = {}
    for p, j in zip(a.judge, judges):
        tag = pathlib.Path(p).stem.split("-")[-1]
        out["recurring"][tag] = {k: j.get(k) for k in ("recurring_base_defects", "recurring_side_effects",
                                                       "recurring_false_positives", "tool_material_findings")}
    out["summary"] = {k: v for k, v in res["summary"].items() if not k.startswith("sess_")}
    out["kind_misses"] = res["kind_misses"]
    return out


SET2 = pathlib.Path(__file__).resolve().parents[2] if pathlib.Path(__file__).resolve().parent.name == "results" else None


def run_all(set2):
    """Reproduce set 2 (R1) and the ablation, count R2 and R3, write scores.yaml, print the comparison."""
    set2 = pathlib.Path(set2)
    key = str(set2 / "seeded_errors.yaml")
    r1d, abd, vd = set2 / "results", set2 / "ablation-kind-tell/results", set2 / "variance/results"
    runs = {}
    runs["R1"] = main(["R1", "D5=seeded-c,D6=seeded-d,D7=control-c,D8=control-d", str(r1d), str(r1d / "score-S1.yaml"),
                       str(r1d / "score-S2.yaml"), "--judge", str(r1d / "judge-C.yaml"), "--judge", str(r1d / "judge-D.yaml"), "--key", key])
    runs["ABL"] = main(["ABL", "D12=seeded-c,D10=seeded-d,D9=control-c,D11=control-d", str(abd), str(abd / "score-S1.yaml"),
                        str(abd / "score-S2.yaml"), "--judge", str(abd / "judge-C.yaml"), "--judge", str(abd / "judge-D.yaml"), "--key", key])
    # the reproduction must give the published values before R2/R3 are trusted
    chk = [(runs["R1"], 42, 86, 80, 9), (runs["ABL"], 32, 80, 77, 14)]
    for r, k, l, s, fp in chk:
        S = r["summary"]
        assert (S["all"]["kind_ok"], S["all"]["loose"], S["all"]["strict"], S["fp_all"]["fp"]) == (k, l, s, fp), r["run"]
    print("reproduction OK: R1 42/86, 80/105, FP 9; ablation 32/80, 77/105, FP 14")
    for run, lab in (("R2", "D13=seeded-c,D14=control-d,D15=control-c,D16=seeded-d"),
                     ("R3", "D17=seeded-c,D18=seeded-d,D19=control-d,D20=control-c")):
        argv = [run, lab, str(vd), str(vd / f"score-{run}-S1.yaml"), str(vd / f"score-{run}-S2.yaml"),
                "--judge", str(vd / f"judge-{run}-C.yaml"), "--judge", str(vd / f"judge-{run}-D.yaml"), "--key", key]
        if (vd / f"score-{run}-S3.yaml").exists():
            argv += ["--third", str(vd / f"score-{run}-S3.yaml")]
        runs[run] = main(argv)
    doc = {"note": "2 組目の測り直し（#91）の回 R2・R3 の得点と判定。LLM による測定。人による検証ではない。aggregate.py が書いた",
           "R2": runs["R2"]["scores_doc"], "R3": runs["R3"]["scores_doc"]}
    with open(vd / "scores.yaml", "w", encoding="utf-8", newline="\n") as f:
        f.write("# 2 組目の測り直し（#91）の得点と判定。LLM による測定。人による検証ではない\n")
        yaml.safe_dump(doc, f, allow_unicode=True, sort_keys=False, width=1000)
    # comparison of the three kind_tell runs
    K = ("R1", "R2", "R3")
    def row(name, f):
        vals = [f(runs[k]) for k in K]
        print(f"{name:28s}", "  ".join(f"{v:>7}" for v in vals), "  ABL", f(runs["ABL"]), "  spread", round(max(vals) - min(vals), 1))
    print("metric                        R1       R2       R3")
    row("kind %", lambda r: r["summary"]["all"]["kind_pct"])
    row("kind ok", lambda r: r["summary"]["all"]["kind_ok"])
    row("loose", lambda r: r["summary"]["all"]["loose"])
    row("strict", lambda r: r["summary"]["all"]["strict"])
    row("sum", lambda r: r["summary"]["all"]["sum"])
    row("confusion", lambda r: r["summary"]["all"]["confusion"])
    row("FP", lambda r: r["summary"]["fp_all"]["fp"])
    row("FP Major+", lambda r: r["summary"]["fp_all"]["fp_major"])
    row("FP bl lower", lambda r: r["summary"]["fp_all"]["bl_lower"]["fp"])
    row("FP bl upper", lambda r: r["summary"]["fp_all"]["bl_upper"]["fp"])
    row("FP mean rate", lambda r: r["summary"]["fp_all"]["mean_rate"])
    row("FP pooled rate", lambda r: r["summary"]["fp_all"]["pooled_rate"])
    row("FP d only", lambda r: r["summary"]["fp_d_only"]["fp"])
    row("FP sonnet", lambda r: r["summary"]["fp_sonnet"]["fp"])
    for g in ("diff_easy", "diff_medium", "diff_hard", "model_opus", "model_sonnet", "design_seeded-c", "design_seeded-d"):
        row(g + " strict", lambda r, g=g: r["summary"][g]["strict"])
        row(g + " loose", lambda r, g=g: r["summary"][g]["loose"])
        row(g + " kind%", lambda r, g=g: r["summary"][g]["kind_pct"])
    for k in K + ("ABL",):
        print(k, "FP per session", {s: (c["fp"], c["fp_major"], c["findings"], c["tool"], c["base"], c["unjudgeable"], c["confirm"], c["bl_fp"], c["bl_base"], c["model"]) for s, c in runs[k]["controls"].items()})
        print(k, "kind misses", runs[k]["kind_misses"])
        print(k, "seeded unmatched", runs[k]["seeded_unmatched"])
    return runs


if __name__ == "__main__":
    if sys.argv[1:2] == ["all"]:
        run_all(sys.argv[2] if len(sys.argv) > 2 else SET2)
    else:
        main()
