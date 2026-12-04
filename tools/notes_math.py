import re, sys
sys.path.insert(0, "/scratch/work")
from tolatex import SYM

SUP = {"⁰":"0","¹":"1","²":"2","³":"3","⁴":"4","⁵":"5","⁶":"6","⁷":"7","⁸":"8","⁹":"9",
       "⁻":"-","⁺":"+","ⁿ":"n","ⁱ":"i","ʲ":"j","ᵏ":"k","ᵀ":"\\top","ᶿ":"\\top","ˣ":"x","ᵐ":"m"}
SUB = {"₀":"0","₁":"1","₂":"2","₃":"3","₄":"4","₅":"5","₆":"6","₇":"7","₈":"8","₉":"9",
       "ᵢ":"i","ⱼ":"j","ₖ":"k","ₙ":"n","ₘ":"m"}
SUPCH, SUBCH = "".join(SUP), "".join(SUB)
MATHCH = set("=<>+−±∈×≤≥≠⊤√∑∏→←↔⇒∼·∪∩⊂⊆∞∂∠∘∀∃‖^_|λμσθαβγδεπρτφωΣΦΓΛΔ") | set(SUPCH) | set(SUBCH)
FUNCS = {"det":"\\det","tr":"\\operatorname{tr}","rank":"\\operatorname{rank}",
         "adj":"\\operatorname{adj}","cof":"\\operatorname{cof}","min":"\\min","max":"\\max",
         "log":"\\log","ln":"\\ln","exp":"\\exp","sin":"\\sin","cos":"\\cos","tan":"\\tan"}
ENG = re.compile(r"^[A-Za-z]{3,}$")
SHORT = set("as is in of to at by or an be on if so no up we it do go he my us am".split())

def updown(s):
    hold = []
    def sup(m):
        hold.append(("^", "".join(SUP[c] for c in m.group(1)))); return "\x01%d\x02" % (len(hold)-1)
    def sub(m):
        hold.append(("_", "".join(SUB[c] for c in m.group(1)))); return "\x01%d\x02" % (len(hold)-1)
    s = re.sub("([" + SUPCH + "]+)", sup, s)
    s = re.sub("([" + SUBCH + "]+)", sub, s)
    return s, hold

def mapcmd(s):
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        if ch in SYM:
            cmd = SYM[ch]; out.append(cmd)
            nxt = s[i+1] if i+1 < len(s) else ""
            if nxt.isalpha() and cmd[-1].isalpha(): out.append(" ")
            i += 1
        else:
            out.append(ch); i += 1
    return "".join(out)

FUNCALL = re.compile(r"^[a-z]{1,5}\(.*\)$")

def is_math(w):
    core = w.strip("_.,;:[]")
    if not core: return False
    if core in FUNCS: return True          # check before the English-word test
    if FUNCALL.match(core): return True    # tr(A), det(M), rank(A)
    if ENG.match(core): return False
    return any(c in MATHCH for c in w)

def extends(w):
    """a token that can join a maths run without being maths itself"""
    core = w.strip("().,;:")
    if ENG.match(core) or core.lower() in SHORT: return False
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9()\[\]|.,;:]{0,7}", w))

def convert(text):
    if "$" in text: return text
    toks = text.split(" ")
    n = len(toks)
    flags = [is_math(t) for t in toks]
    out, i = [], 0
    while i < n:
        if not flags[i]:
            out.append(toks[i]); i += 1; continue
        j = i
        while j + 1 < n:
            if toks[j].endswith((".", "?", "!")) and not flags[j+1]: break   # sentence ends
            if toks[j].endswith(".") and toks[j+1][:1].isupper(): break
            if flags[j+1] or (extends(toks[j+1]) and not ENG.match(toks[j+1].strip("().,;:"))):
                j += 1
            else:
                break
        run = " ".join(toks[i:j+1])
        trail = ""
        if run and run[-1] in ".,;:" and not run[-2:-1].isdigit():
            trail = run[-1]; run = run[:-1]
        pre, hold = updown(run)
        pre = pre.replace("{", "\\{").replace("}", "\\}")
        body = mapcmd(pre)
        body = re.sub("\x01(\\d+)\x02",
                      lambda m: hold[int(m.group(1))][0] + "{" + mapcmd(hold[int(m.group(1))][1]) + "}", body)
        for w, c in FUNCS.items():
            body = re.sub(r"(?<![\\A-Za-z])" + w + r"(?![A-Za-z])", lambda m, c=c: c + " ", body)
        if re.fullmatch(r"[.,;:()\[\]\-]+", body.strip()):
            out.append(run + trail)          # punctuation is not maths
        else:
            out.append("$" + body.strip() + "$" + trail)
        i = j + 1
    return " ".join(out)

if __name__ == "__main__":
    tests = ["tr(A) = Σ aᵢᵢ — sum of the diagonal elements.",
             "Sign of aᵢⱼ = (−1)^(i+j). 2×2:",
             "A⁻¹ = adj A / |A| = (cof A)ᵀ / |A|.",
             "(ABC)ᵀ = CᵀBᵀAᵀ · (ABC)ᶿ = CᶿBᶿAᶿ · (ABC)⁻¹ = C⁻¹B⁻¹A⁻¹",
             "If AB = BA = I then A⁻¹ = B and B⁻¹ = A.",
             "Max terms in the expansion of an n×n determinant =",
             "The queue peaks at 7 and still holds 2 when the goal is found — the O(b^d) space cost, made concrete.",
             "Infix → postfix uses a stack of operators",
             "The sum of the diagonal elements of A is 1"]
    for s in tests:
        print("IN :", s)
        print("OUT:", convert(s), "\n")
