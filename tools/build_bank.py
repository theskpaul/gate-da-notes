import json, re, sys
sys.path.insert(0, "/scratch/work")
from tolatex import latexify

CODE = re.compile(r"[;←]")              # braces appear in piecewise maths, not just code
MARKER = re.compile(r"[\^_]\{[^{}]*\}")   # the ^{...} / _{...} the extractor inserts
TERM = ".:;?!)]}\"'"
CODE_LINE = re.compile(r"^\s*(Set|Push|Pop|if|else|while|for|return|def|end|Output|Create|x =|\w+ ←)")

def clean_lines(t):
    t = t.replace("\r", "")
    ls = [re.sub(r"[ \t]+", " ", l).strip() for l in t.split("\n")]
    return [l for l in ls if l]

def reflow(lines):
    out = []
    for l in lines:
        if out:
            p = out[-1]
            if (p[-1] not in TERM) and l[:1].islower() and not CODE.search(p) and not CODE.search(l):
                out[-1] = p + " " + l
                continue
        out.append(l)
    return out

OPT = re.compile(r"\(([A-D])\)\s*")
OPT_STRICT = re.compile(r"(?m)^[ \t]*\(([A-D])\)[ \t]*")
def split_options(text):
    """find a genuine A,B,C,D run — option letters also occur in prose (A.extend(B))"""
    ms = list(OPT_STRICT.finditer(text))
    if sum(1 for _ in ms) < 4:
        ms = list(OPT.finditer(text))
    run = None
    for start in range(len(ms) - 3):
        if [ms[start + k].group(1) for k in range(4)] == ["A", "B", "C", "D"]:
            run = start                      # keep the LAST run: options sit at the end
    if run is None:
        return text, None
    four = ms[run:run + 4]
    stem = text[:four[0].start()].strip()
    opts = []
    for i, m in enumerate(four):
        end = four[i + 1].start() if i + 1 < 4 else len(text)
        body = re.sub(r"\s+", " ", text[m.end():end]).strip()
        opts.append({"l": m.group(1), "t": body})
    if any(not o["t"] for o in opts):
        return text, None
    return stem, opts

def is_code_line(line):
    """braces from a superscript are not code — strip the markers before deciding"""
    bare = MARKER.sub("", line)
    return bool(CODE.search(bare)) or bool(CODE_LINE.match(bare))

def plainify(line):
    """code lines keep their text, but the ^{...} markers become plain ^x / _x"""
    line = re.sub(r"\^\{([^{}]*)\}", r"^\1", line)
    line = re.sub(r"_\{([^{}]*)\}", r"_\1", line)
    return re.sub(r"[\x01\x02]", "", line)

def find_tables(rows):
    """a run of rows that each split into short cells is a table"""
    if not rows: return []
    KW = {"create", "set", "push", "pop", "if", "else", "while", "for", "return", "def",
          "end", "output", "print", "insert", "delete", "update", "select", "from", "where"}
    runs, cur, start_i = [], [], 0
    for idx, r in enumerate(rows):
        if r and re.match(r"^\(?[A-D]\)?$", r[0].strip()):
            r = []                                  # an option row, never a table
        elif r and r[0].strip().lower().split()[0] in KW:
            r = []                                  # pseudocode, not tabular data
        short = (len(r) >= 3 and all(len(c) <= 18 for c in r))
        if short:
            if not cur: start_i = idx
            cur.append(r)
        else:
            if len(cur) >= 3: runs.append((start_i, cur))
            cur = []
    if len(cur) >= 3: runs.append((start_i, cur))
    if not runs: return []
    # a header row often sits immediately above the run with fewer cells
    fixed = []
    for st, run in runs:
        if st > 0:
            h = rows[st - 1]
            if h and 2 <= len(h) < len(run[0]) and all(len(c) <= 18 for c in h):
                run = [h] + run
        fixed.append(run)
    runs = fixed
    runs = [r for r in runs if max(len(x) for x in r) >= 3]
    if not runs: return []
    tables = []
    for best in runs:
        ncol = max(len(r) for r in best)
        if ncol > 12: continue                     # a formula, not a table
        out = []
        for r in best:
            cells = list(r)
            if len(cells) < ncol:                  # a header row can arrive as one run
                split = " ".join(cells).split(" ")
                if len(split) == ncol: cells = split
            out.append(cells)
        tables.append(out)
    return tables

def mathify(text):
    """latexify prose lines, leave pseudocode lines alone"""
    return "\n".join(plainify(line) if is_code_line(line) else latexify(line)
                     for line in text.split("\n"))

raw = json.load(open("raw_spans.json"))
old = {(q["y"], q["n"]): q for q in json.load(open("questions.json"))}
data = []
for year, qs in raw.items():
    for n_str, q in qs.items():
        n = int(n_str)
        lines = reflow(clean_lines(q["text"]))
        joined = "\n".join(lines)
        stem, opts = split_options(joined)
        stem = re.sub(r"\n{2,}", "\n", stem).strip()
        tables = find_tables(q.get("rows") or [])
        if tables:
            norm = lambda s: re.sub(r"\s+", " ", s).strip()
            drop = set()
            for t in tables:
                for r in t:
                    drop.add(norm(" ".join(r)))
                    drop.add(norm(" ".join(r)[:40]))
            kept = []
            for line in stem.split("\n"):
                nrm = norm(line)
                if nrm in drop or any(nrm.startswith(d) and len(nrm) <= len(d) + 4 for d in drop if len(d) > 8):
                    continue
                kept.append(line)
            stem = re.sub(r"\n{2,}", "\n", "\n".join(kept)).strip()
        tbl = tables or None
        if not opts:
            # options that are pure figures leave bare (A) (B) (C) (D) behind
            stem = re.sub(r"(?:\s*\([A-D]\))+\.?\s*$", "", stem).strip()
        prev = old.get((year, n), {})
        item = {
            "y": year, "n": n, "p": q["page"],
            "m": 2 if ((6 <= n <= 10) or n >= 36) else 1,
            "t": mathify(stem),
            "o": [{"l": o["l"], "t": latexify(o["t"])} for o in opts] if opts else None,
            "code": bool(any(is_code_line(l) for l in stem.split("\n"))),
            "tbl": tbl,
            "g": prev.get("g", ["Other"]),
        }
        if n <= 10: item["k"] = "GA"
        elif not opts: item["k"] = "NAT"
        elif re.search(r"is/are (correct|true)|statements? (is|are) correct|which of the following (statements|options) (is|are)", stem, re.I): item["k"] = "MSQ"
        else: item["k"] = "MCQ"
        data.append(item)

# Questions the extractor cannot get right on its own. Kept here so a rebuild never loses them.
FIXUPS = {
    ("2024", 61): {
        "t": ("Let $u = [1, 2, 3, 4, 5]^{\\top}$, and let "
              "$C_{1}, C_{2}, C_{3}, C_{4}, C_{5}$ be the singular values of the matrix "
              "$M = uu^{\\top}$ (where $u^{\\top}$ is the transpose of $u$). "
              "The value of $\\sum_{i=1}^{5} C_{i}$ is ______."),
        "code": False},
    ("2026", 17): {
        "replace": [("$F=\\{A\uf0e0BC, CD\uf0e0E, E\uf0e0A}",
                     "$F=\\{A \\to BC,\\ CD \\to E,\\ E \\to A\\}$")]},
    ("2025", 60): {
        "replace": [("u^{\\top}x^{(i)}^{2}", "{u^{\\top}x^{(i)}}^{2}")]},
}

for item in data:
    fx = FIXUPS.get((item["y"], item["n"]))
    if not fx: continue
    if "t" in fx: item["t"] = fx["t"]
    if "code" in fx: item["code"] = fx["code"]
    for old, new in fx.get("replace", []):
        item["t"] = item["t"].replace(old, new)
    for o in (item["o"] or []):
        for old, new in fx.get("replace", []):
            o["t"] = o["t"].replace(old, new)

data.sort(key=lambda d: (d["y"], d["n"]))
json.dump(data, open("/scratch/work/push/assets/questions.json","w"), ensure_ascii=False, separators=(",",":"))
n_math = sum(1 for d in data if "$" in d["t"] or (d["o"] and any("$" in o["t"] for o in d["o"])))
print("questions:", len(data), "| with LaTeX:", n_math)
print("with options:", sum(1 for d in data if d["o"]))
bal = [d for d in data if (d["t"].count("$") % 2) or (d["o"] and any(o["t"].count("$") % 2 for o in d["o"]))]
print("unbalanced $ (would break):", len(bal))
for d in bal[:5]: print("   ", d["y"], d["n"], repr(d["t"][:120]))
