"""Step 8j: add the methods, and write the final table, data/articles.csv.

Every row of articles_without_methods.csv (one per article and prize) gets the methods of its article. The rows are matched on Key,
which is built from the DOI (see 08c), and the DOI is checked too.

    Method_1 ...     the methods, main one first when one is clearly the main one; a method listed twice is kept once
    Only_Theory      1 when the article reports no results of its own
    Method_Type      quantitative, qualitative, mixed, theory, or uncertain
    Method_Flags     things to look at, see 08f and 08i ("runs disagree": these codes are less certain)
    Method_Votes     with --run majority: how many of the runs list each method
    Method_Status    "model", or "held out" for the articles whose codes stay hidden until they are checked by hand
    Notes            the notes written by the earlier steps, moved to the end

Reads   data/05_institutions/articles_without_methods.csv (step 5e), data/08_methods/coding_samples.csv
        data/08_methods/llm/<promptbook>/<model>/run_<n>.csv    made by 08f, or by 08i for --run majority
Writes  data/articles.csv

Usage: python3 code/build/08j_merge_methods.py --prompt v6 --model gemma --run majority
"""

import argparse
import importlib

compare = importlib.import_module("08g_compare_with_hand_codes")
draw = importlib.import_module("08d_draw_coding_samples")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--run", default="1")
    a = ap.parse_args()
    found = {r["Key"]: r for r in compare.read(compare.OUT / a.prompt / a.model / f"run_{a.run}.csv")}
    held_out = {r["Key"] for r in compare.read(compare.DATA / "coding_samples.csv") if r["Role"] == "code"}
    articles = compare.read(compare.ROOT / "data/05_institutions/articles_without_methods.csv")

    keys = {draw.file_key(r) for r in articles}
    missing, unknown = keys - set(found) - held_out, set(found) - keys
    if missing or unknown:
        raise SystemExit(f"{len(missing)} articles have no codes, and {len(unknown)} codes have no article. "
                         f"For example: {sorted(missing | unknown)[:3]}")
    methods = {k: list(dict.fromkeys(compare.methods(r))) for k, r in found.items()}
    width = max(len(m) for m in methods.values())

    out = []
    for r in articles:
        key = draw.file_key(r)
        x, m = found.get(key), methods.get(key, [])
        if x and x["DOI"].lower() != r["DOI"].lower():
            raise SystemExit(f"The DOI of {key} differs.")
        out.append({"Key": key, **{c: v for c, v in r.items() if c != "Notes"}, **{f"Method_{i + 1}": m[i] if i < len(m) else "" for i in range(width)},
                    "Method_Other_Name": x["Other_Name"] if x else "", "Method_Other_Kind": x["Other_Kind"] if x else "",
                    "Only_Theory": x["Only_Theory"] if x else "", "Method_Type": x["Type"] if x else "",
                    "Method_Flags": x["Flags"] if x else "",
                    "Method_Votes": x.get("Votes", "") if x else "", "Method_Status": "model" if x else "held out",
                    "Notes": r["Notes"]})
    path = compare.ROOT / "data/articles.csv"
    draw.write(path, out)
    print(f"{len(out)} rows, {len(keys)} articles, {len(held_out - set(found))} of them held out: {path.relative_to(compare.ROOT)}")


if __name__ == "__main__":
    main()
