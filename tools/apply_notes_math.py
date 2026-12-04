import re, sys
sys.path.insert(0, "/scratch/work")
from notes_math import convert

TAG = re.compile(r"<[^>]+>")
SKIP_OPEN = re.compile(r"<(script|style|pre|code|textarea|button|title)\b", re.I)
SKIP_CLOSE = re.compile(r"</(script|style|pre|code|textarea|button|title)>", re.I)

def transform(html):
    out, pos, skip = [], 0, 0
    for m in TAG.finditer(html):
        seg = html[pos:m.start()]
        if seg and not skip:
            lead = seg[:len(seg) - len(seg.lstrip())]
            trail = seg[len(seg.rstrip()):]
            core = seg.strip()
            if core and "$" not in core:
                seg = lead + convert(core) + trail
        out.append(seg)
        tag = m.group(0)
        out.append(tag)
        if SKIP_OPEN.match(tag): skip += 1
        elif SKIP_CLOSE.match(tag): skip = max(0, skip - 1)
        pos = m.end()
    if pos < len(html) and not skip:
        out.append(convert(html[pos:]))
    elif pos < len(html):
        out.append(html[pos:])
    return "".join(out)

if __name__ == "__main__":
    import glob
    for f in sys.argv[1:]:
        before = open(f, encoding="utf-8").read()
        after = transform(before)
        open(f, "w", encoding="utf-8").write(after)
        print(f"{f}: {before.count('$')} -> {after.count('$')} dollar signs")
