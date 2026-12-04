import re

SYM = {"∈":"\\in","∉":"\\notin","×":"\\times","÷":"\\div","≤":"\\le","≥":"\\ge","≠":"\\ne",
       "≈":"\\approx","⊤":"\\top","⊥":"\\perp","∑":"\\sum","∏":"\\prod","∞":"\\infty",
       "→":"\\to","←":"\\leftarrow","↔":"\\leftrightarrow","⇒":"\\Rightarrow","‖":"\\|",
       "∼":"\\sim","·":"\\cdot","∪":"\\cup","∩":"\\cap","⊂":"\\subset","⊆":"\\subseteq",
       "ℝ":"\\mathbb{R}","ℕ":"\\mathbb{N}","ℤ":"\\mathbb{Z}","∅":"\\emptyset","∂":"\\partial",
       "∠":"\\angle","±":"\\pm","∘":"\\circ","∀":"\\forall","∃":"\\exists",
       "⌈":"\\lceil","⌉":"\\rceil","⌊":"\\lfloor","⌋":"\\rfloor","λ":"\\lambda","μ":"\\mu",
       "σ":"\\sigma","θ":"\\theta","α":"\\alpha","β":"\\beta","γ":"\\gamma","δ":"\\delta",
       "Δ":"\\Delta","ε":"\\epsilon","π":"\\pi","ρ":"\\rho","τ":"\\tau","φ":"\\phi","ω":"\\omega",
       "Σ":"\\Sigma","Φ":"\\Phi","Γ":"\\Gamma","Λ":"\\Lambda","−":"-","√":"\\sqrt","\uf0e0":"\\to","\uf0e8":"\\to"}
MATHCHARS = set("=<>+±∈×≤≥≠⊤√∑∏→←↔⇒∼·∪∩⊂⊆∞∂∠∘∀∃⌈⌉⌊⌋‖^_\u0305") | set("λμσθαβγδεπρτφωΣΦΓΛΔℝℕℤ")
FUNCS = {"log":"\\log","ln":"\\ln","exp":"\\exp","sin":"\\sin","cos":"\\cos","tan":"\\tan",
         "max":"\\max","min":"\\min","det":"\\det","rank":"\\rank","arg":"\\arg"}
OPND = re.compile(r"^(\d+[A-Za-z]?|[A-Za-z]\d+|\d+|[A-Za-z]|[A-Za-z]\([A-Za-z0-9, ]*\))[\])\.,;:]*$")

SUPSUB = re.compile(r"([\^_])\{([^{}]*)\}")

def charmap(s):
    """replace maths symbols with LaTeX commands"""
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

def map_syms(s):
    # literal { } in the source are set-builder braces, not LaTeX groups: escape them,
    # but keep the ^{...} / _{...} markers the extractor produced, and translate the
    # symbols inside those markers too
    hold = []
    def keep(m):
        hold.append((m.group(1), m.group(2)))
        return "\x01%d\x02" % (len(hold) - 1)
    s = SUPSUB.sub(keep, s)
    s = s.replace("{", "\\{").replace("}", "\\}")
    body = charmap(s)
    body = re.sub("\x01(\\d+)\x02",
                  lambda m: hold[int(m.group(1))][0] + "{" + charmap(hold[int(m.group(1))][1]) + "}",
                  body)
    body = re.sub("([A-Za-z0-9])\u0305+", r"\\bar{\1}", body)      # Q̅̅̅ -> \bar{Q}
    body = re.sub(r"[\^_]\\\{", r"\\{", body)                     # orphan ^ before a brace
    body = re.sub("[\x01\x02]", "", body)                           # never leak a placeholder
    body = re.sub(r"\\sqrt\s*$", r"\\surd", body)
    body = re.sub(r"\\sqrt(?![\s{\dA-Za-z\\])", r"\\surd", body)
    return body

def is_mathy(w):
    if not w.strip("_.,;:()").strip(): return False
    if any(c in MATHCHARS for c in w): return True
    return bool(re.match(r"^[A-Za-z]+\([A-Za-z]*$", w))   # O(log n)

def is_operand(w):
    core = w.rstrip(")].,;:")
    if OPND.match(w): return True
    return core.lower() in FUNCS

def latexify(text):
    if not text: return text
    # a combining mark must sit on its letter, never after a space
    text = re.sub(r"\s+([\u0300-\u036f])", r"\1", text)
    toks = text.split(" ")
    n = len(toks)
    flags = [is_mathy(t) for t in toks]
    out, i = [], 0
    while i < n:
        if not flags[i]:
            out.append(toks[i]); i += 1; continue
        j = i
        while j + 1 < n and (flags[j+1] or is_operand(toks[j+1])):
            j += 1
        k = i
        while k - 1 >= 0 and is_operand(toks[k-1]) and not flags[k-1]:
            k -= 1
        run = " ".join(toks[k:j+1])
        trail = ""
        if run.endswith(".") and len(run) > 1:
            trail = "."; run = run[:-1]
        body = map_syms(run)
        for w, c in FUNCS.items():
            body = re.sub(r"(?<![\\A-Za-z])" + w + r"(?![A-Za-z])", lambda m, c=c: c + " ", body)
        if k < i:
            del out[len(out) - (i - k):]      # drop tokens we have pulled into the maths
        out.append("$" + body.strip() + "$" + trail)
        i = j + 1
    return " ".join(out)

if __name__ == "__main__":
    tests = [
      "Let A ∈R^{n×n} be such that A^{3} = A. Which one of the following statements is ALWAYS",
      "For which of the following inputs does binary search take time O(log n) in the worst case?",
      "The determinant of (M^{2}+ 12M) is ______.",
      "Let x1, x2, x3, x4, x5 be a system of orthonormal vectors in R^{10}.",
      "A ∈Rn×n such that A^{3} = A",
      "The sample average of 50 data points is 40. The updated sample average after including a new data point taking the value of 142 is ______.",
      "Let f(x) = x^{3} + 7x^{2} + 10x + 13, x ∈[-8, 0].",
      "Which of the following is true when reaching the goal state number 6?",
    ]
    for s in tests: print("IN :", s, "\nOUT:", latexify(s), "\n")
