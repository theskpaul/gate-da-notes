/* Question bank: search + filter over every GATE DA question 2024-2026. */
(function () {
  var el = function (t, c, x) {
    var n = document.createElement(t);
    if (c) n.className = c;
    if (x !== undefined) n.textContent = x;
    return n;
  };
  var mount = document.getElementById("qbank");
  if (!mount) return;

  var DATA = [], ready = false, PAGE = 40;
  var state = { q: "", years: {}, types: {}, topics: {}, marks: {} };

  var TOPICS = ["General Aptitude", "Probability & Statistics", "Linear Algebra", "Calculus & Optimization",
                "Programming & Data Structures", "Algorithms", "Databases", "Machine Learning", "AI",
                "Data Mining / Warehouse", "Other"];
  var TYPES = ["MCQ", "MSQ", "NAT", "GA"];

  fetch("assets/questions.json").then(function (r) { return r.json(); }).then(function (d) {
    DATA = d; ready = true; buildControls(); render();
  }).catch(function () {
    mount.innerHTML = '<p class="qerr">Could not load <code>assets/questions.json</code>.</p>';
  });

  function chip(label, group, value) {
    var b = el("button", "chip", label);
    b.type = "button";
    b.setAttribute("aria-pressed", "false");
    b.addEventListener("click", function () {
      var on = b.classList.toggle("on");
      b.setAttribute("aria-pressed", on ? "true" : "false");
      if (on) state[group][value] = 1; else delete state[group][value];
      render();
    });
    return b;
  }

  function buildControls() {
    mount.innerHTML = "";
    var bar = el("div", "qbar");

    var search = el("input", "qsearch");
    search.type = "search";
    search.placeholder = "Search the questions \u2014 try \u201cstack\u201d, \u201ceigen\u201d or \u201c2025 Q.64\u201d";
    search.setAttribute("aria-label", "Search questions");
    search.addEventListener("input", function () { state.q = search.value.toLowerCase().trim(); render(); });
    bar.appendChild(search);

    function row(label, items, group, fmt) {
      var r = el("div", "qrow");
      r.appendChild(el("span", "qlabel", label));
      items.forEach(function (v) { r.appendChild(chip(fmt ? fmt(v) : v, group, v)); });
      bar.appendChild(r);
    }
    row("Year", ["2024", "2025", "2026"], "years");
    row("Marks", [1, 2], "marks", function (v) { return v + " mark" + (v > 1 ? "s" : ""); });
    row("Type", TYPES, "types");
    row("Topic", TOPICS, "topics");

    var reset = el("button", "qreset", "Clear all filters");
    reset.type = "button";
    reset.addEventListener("click", function () {
      state = { q: "", years: {}, types: {}, topics: {}, marks: {} };
      search.value = "";
      Array.prototype.forEach.call(bar.querySelectorAll(".chip.on"), function (c) {
        c.classList.remove("on"); c.setAttribute("aria-pressed", "false");
      });
      render();
    });
    bar.appendChild(reset);
    mount.appendChild(bar);

    var count = el("p", "qcount"); count.id = "qcount"; mount.appendChild(count);
    var list = el("div", "qlist"); list.id = "qlist"; mount.appendChild(list);
    var more = el("button", "qmore", "Show more"); more.type = "button"; more.id = "qmore";
    more.addEventListener("click", function () { PAGE += 40; render(); });
    mount.appendChild(more);
  }

  function matches(d) {
    if (Object.keys(state.years).length && state.years[d.y] === undefined) return false;
    if (Object.keys(state.marks).length && state.marks[d.m] === undefined) return false;
    if (Object.keys(state.types).length && state.types[d.k] === undefined) return false;
    if (Object.keys(state.topics).length && !d.g.some(function (g) { return state.topics[g]; })) return false;
    if (state.q) {
      var hay = (d.t + " " + (d.o ? d.o.map(function (o) { return o.t; }).join(" ") : "") + " " +
                 d.g.join(" ") + " " + d.y + " q." + d.n + " q" + d.n).toLowerCase();
      if (hay.indexOf(state.q) === -1) return false;
    }
    return true;
  }

  function card(d) {
    var art = el("article", "qcard");

    var head = el("header", "qhead");
    head.appendChild(el("span", "qyear y" + d.y, d.y));
    head.appendChild(el("span", "qnum", "Q." + d.n));
    head.appendChild(el("span", "qtype t-" + d.k, d.k));
    head.appendChild(el("span", "qmarks", d.m + " mark" + (d.m > 1 ? "s" : "")));
    var a = el("a", "qpaper", "p." + d.p + " \u2197");
    a.href = "assets/papers/DA" + d.y + ".pdf#page=" + d.p;
    a.target = "_blank"; a.rel = "noopener";
    a.title = "Open this question in the original paper";
    head.appendChild(a);
    art.appendChild(head);

    var main = el("div", "qmain");

    var tags = el("div", "qtags");
    d.g.forEach(function (g) { tags.appendChild(el("span", "qtag", g)); });
    main.appendChild(tags);

    /* only fold long prose — never a code block, the fade cuts through its border */
    var long = !d.code && (d.t.length > 420 || d.t.split("\n").length > 11);
    var stem = el("p", "qstem" + (d.code ? " is-code" : ""), d.t);
    if (long) {
      var fold = el("div", "qfold");
      fold.appendChild(stem);
      main.appendChild(fold);
      var btn = el("button", "qmore-btn", "Show the whole question");
      btn.type = "button";
      btn.addEventListener("click", function () {
        var open = fold.classList.toggle("qfold");
        btn.textContent = open ? "Show the whole question" : "Show less";
      });
      main.appendChild(btn);
    } else {
      main.appendChild(stem);
    }

    if (d.tbl && d.tbl.length) {
      d.tbl.forEach(function (rows) {
        var table = el("table", "qtable");
        rows.forEach(function (row, ri) {
          var tr = el("tr");
          row.forEach(function (cell) {
            tr.appendChild(el(ri === 0 ? "th" : "td", null, cell));
          });
          table.appendChild(tr);
        });
        var wrap = el("div", "qtable-wrap");
        wrap.appendChild(table);
        main.appendChild(wrap);
      });
    }

    if (d.o && d.o.length) {
      var ol = el("ol", "qopts");
      d.o.forEach(function (o) {
        var li = el("li");
        li.appendChild(el("span", "qopt-l", o.l));
        li.appendChild(el("span", "qopt-t", o.t));
        ol.appendChild(li);
      });
      main.appendChild(ol);
    }

    art.appendChild(main);
    return art;
  }

  function render() {
    if (!ready) return;
    var hits = DATA.filter(matches);

    var c = document.getElementById("qcount");
    c.innerHTML = "";
    c.appendChild(el("b", null, hits.length === DATA.length ? "All " + DATA.length : hits.length + " of " + DATA.length));
    c.appendChild(document.createTextNode(hits.length === DATA.length
      ? " questions" : " questions match" + (hits.length === 1 ? "" : "")));

    var list = document.getElementById("qlist");
    list.innerHTML = "";
    if (!hits.length) {
      list.appendChild(el("p", "qempty", "Nothing matches those filters. Try clearing one."));
    } else {
      hits.slice(0, PAGE).forEach(function (d) { list.appendChild(card(d)); });
    }

    var more = document.getElementById("qmore");
    var left = hits.length - PAGE;
    more.style.display = left > 0 ? "" : "none";
    more.textContent = "Show " + Math.min(40, left) + " more of " + hits.length;

    /* cards are built after page load, so ask KaTeX to render the maths in them */
    if (window.renderMath) window.renderMath();
  }
})();
