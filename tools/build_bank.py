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
def split_options(text):
    ms = list(OPT.finditer(text))
    if len(ms) < 2 or ms[0].group(1) != "A": return text, None
    stem = text[:ms[0].start()].strip()
    opts = []
    for i, m in enumerate(ms):
        end = ms[i+1].start() if i+1 < len(ms) else len(text)
        body = re.sub(r"\s+", " ", text[m.end():end]).strip()
        opts.append({"l": m.group(1), "t": body})
    if [o["l"] for o in opts] != ["A","B","C","D"] or any(not o["t"] for o in opts):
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
        prev = old.get((year, n), {})
        item = {
            "y": year, "n": n, "p": q["page"],
            "m": 2 if ((6 <= n <= 10) or n >= 36) else 1,
            "t": mathify(stem),
            "o": [{"l": o["l"], "t": latexify(o["t"])} for o in opts] if opts else None,
            "code": bool(any(is_code_line(l) for l in stem.split("\n"))),
            "g": prev.get("g", ["Other"]),
        }
        if n <= 10: item["k"] = "GA"
        elif not opts: item["k"] = "NAT"
        elif re.search(r"is/are (correct|true)|statements? (is|are) correct|which of the following (statements|options) (is|are)", stem, re.I): item["k"] = "MSQ"
        else: item["k"] = "MCQ"
        data.append(item)

data.sort(key=lambda d: (d["y"], d["n"]))
json.dump(data, open("/scratch/work/push/assets/questions.json","w"), ensure_ascii=False, separators=(",",":"))
n_math = sum(1 for d in data if "$" in d["t"] or (d["o"] and any("$" in o["t"] for o in d["o"])))
print("questions:", len(data), "| with LaTeX:", n_math)
print("with options:", sum(1 for d in data if d["o"]))
bal = [d for d in data if (d["t"].count("$") % 2) or (d["o"] and any(o["t"].count("$") % 2 for o in d["o"]))]
print("unbalanced $ (would break):", len(bal))
for d in bal[:5]: print("   ", d["y"], d["n"], repr(d["t"][:120]))
