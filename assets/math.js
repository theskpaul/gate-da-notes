/* LaTeX rendering for maths in the notes.
   Write maths in LaTeX — $x^2$ or $$...$$ — and this renders it with KaTeX.
   If the CDN is unreachable the page still works: the raw LaTeX simply stays visible. */
(function () {
  var BASE = "https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/";

  var link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = BASE + "katex.min.css";
  document.head.appendChild(link);

  function load(src, cb) {
    var s = document.createElement("script");
    s.src = src;
    s.async = true;
    s.onload = cb;
    s.onerror = function () { /* leave the raw LaTeX on screen */ };
    document.head.appendChild(s);
  }

  /* auto-render's own processEscapes does not reliably protect a literal \$, so we
     swap it for a private-use character first and put it back afterwards. */
  var PH = "\uE000";
  var SKIP = { PRE: 1, CODE: 1, SCRIPT: 1, STYLE: 1, TEXTAREA: 1 };

  function walk(fn) {
    var w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
    var n;
    while ((n = w.nextNode())) {
      if (n.parentNode && SKIP[n.parentNode.nodeName]) continue;
      fn(n);
    }
  }

  function render() {
    if (!window.renderMathInElement) return;
    walk(function (n) { if (n.nodeValue.indexOf("\\$") !== -1) n.nodeValue = n.nodeValue.replace(/\\\$/g, PH); });
    window.renderMathInElement(document.body, {
      delimiters: [
        { left: "$$", right: "$$", display: true },
        { left: "\\[", right: "\\]", display: true },
        { left: "$", right: "$", display: false },
        { left: "\\(", right: "\\)", display: false }
      ],
      throwOnError: false,
      processEscapes: true,   /* \$ renders a literal dollar sign */
      errorColor: "#b4453c",
      /* never touch code, or a $ inside a Python block would be eaten */
      ignoredTags: ["script", "noscript", "style", "textarea", "pre", "code", "option"]
    });
    walk(function (n) { if (n.nodeValue.indexOf(PH) !== -1) n.nodeValue = n.nodeValue.split(PH).join("$"); });
  }

  /* exposed so content rendered later (the question bank) can ask for another pass */
  window.renderMath = render;

  load(BASE + "katex.min.js", function () {
    load(BASE + "contrib/auto-render.min.js", render);
  });
})();
