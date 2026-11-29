/* Question bank: search + filter over every GATE DA question 2024-2026. */
(function () {
  var el = function (t, c, x) { var n = document.createElement(t); if (c) n.className = c; if (x !== undefined) n.textContent = x; return n; };
  var mount = document.getElementById("qbank");
  if (!mount) return;

  var DATA = [], ready = false;
  var PAGE = 60;
  var state = { q: "", years: {}, types: {}, topics: {}, marks: {} };

  fetch("assets/questions.json").then(function (r) { return r.json(); }).then(function (d) {
    DATA = d; ready = true; buildControls(); render();
  }).catch(function () {
    mount.innerHTML = '<p class="qerr">Could not load <code>assets/questions.json</code>.</p>';
  });

  var TOPICS = ["General Aptitude","Probability & Statistics","Linear Algebra","Calculus & Optimization",
                "Programming & Data Structures","Algorithms","Databases","Machine Learning","AI",
                "Data Mining / Warehouse","Other"];
  var TYPES = ["MCQ","MSQ","NAT","GA"];

  function chip(label, group, value, cls) {
    var b = el("button", "chip" + (cls ? " " + cls : ""), label);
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
    search.placeholder = "Search text, topic, \u201c2025 Q.64\u201d\u2026";
    search.setAttribute("aria-label", "Search questions");
    search.addEventListener("input", function () { state.q = search.value.toLowerCase().trim(); render(); });
    bar.appendChild(search);

    function row(label, items, group, fmt, cls) {
      var r = el("div", "qrow");
      r.appendChild(el("span", "qlabel", label));
      items.forEach(function (v) {
        r.appendChild(chip(fmt ? fmt(v) : v, group, v, cls));
      });
      bar.appendChild(r);
    }
    row("Year", ["2024","2025","2026"], "years", function (v) { return v; });
    row("Marks", [1,2], "marks", function (v) { return v + " mark" + (v > 1 ? "s" : ""); });
    row("Type", TYPES, "types", function (v) {
      return v === "GA" ? "GA" : v;
    });
    row("Topic", TOPICS, "topics", null, "topic");

    var reset = el("button", "qreset", "Clear all");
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
    more.addEventListener("click", function () { PAGE += 60; render(); });
    mount.appendChild(more);
  }

  function matches(d) {
    if (state.years[d.y] === undefined && Object.keys(state.years).length) return false;
    if (state.marks[d.m] === undefined && Object.keys(state.marks).length) return false;
    if (state.types[d.k] === undefined && Object.keys(state.types).length) return false;
    if (Object.keys(state.topics).length && !d.g.some(function (g) { return state.topics[g]; })) return false;
    if (state.q) {
      var hay = (d.t + " " + d.g.join(" ") + " " + d.y + " q." + d.n + " q" + d.n).toLowerCase();
      if (hay.indexOf(state.q) === -1) return false;
    }
    return true;
  }

  function render() {
    if (!ready) return;
    var hits = DATA.filter(matches);
    document.getElementById("qcount").textContent =
      hits.length + " of " + DATA.length + " questions" +
      (hits.length === DATA.length ? "" : " match");

    var list = document.getElementById("qlist");
    list.innerHTML = "";
    hits.slice(0, PAGE).forEach(function (d) {
      var card = el("article", "qcard");
      var head = el("div", "qhead");
      head.appendChild(el("span", "qnum", d.y + " \u00b7 Q." + d.n));
      head.appendChild(el("span", "qbadge t-" + d.k, d.k));
      head.appendChild(el("span", "qbadge", d.m + " mark" + (d.m > 1 ? "s" : "")));
      var a = el("a", "qpaper", "paper p." + d.p + " \u2192");
      a.href = "assets/papers/DA" + d.y + ".pdf#page=" + d.p;
      a.target = "_blank"; a.rel = "noopener";
      head.appendChild(a);
      card.appendChild(head);

      var tags = el("div", "qtags");
      d.g.forEach(function (g) { tags.appendChild(el("span", "qtag", g)); });
      card.appendChild(tags);

      var body = el("p", "qtext", d.t);
      card.appendChild(body);
      list.appendChild(card);
    });

    var more = document.getElementById("qmore");
    more.style.display = hits.length > PAGE ? "" : "none";
    more.textContent = "Show " + Math.min(60, hits.length - PAGE) + " more";
    if (!hits.length) list.innerHTML = '<p class="qempty">Nothing matches those filters.</p>';
  }
})();
