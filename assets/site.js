// Shared helpers: board filter/search, flag spoiler reveal, copy buttons.
// Original implementation; no dependencies.

(function () {
  "use strict";

  // --- Board filter + search ---------------------------------------------
  var search = document.getElementById("wp-search");
  var chips = Array.prototype.slice.call(document.querySelectorAll(".chip[data-filter]"));
  var rows = Array.prototype.slice.call(document.querySelectorAll(".ch-row"));
  var sections = Array.prototype.slice.call(document.querySelectorAll("section.board"));
  var count = document.getElementById("wp-count");
  var empty = document.getElementById("wp-empty");
  var activeCat = "all";

  function apply() {
    var q = search ? search.value.trim().toLowerCase() : "";
    var visible = 0;
    rows.forEach(function (row) {
      var cat = row.getAttribute("data-cat") || "";
      var hay = row.getAttribute("data-search") || "";
      var show =
        (activeCat === "all" || cat === activeCat) &&
        (!q || hay.indexOf(q) !== -1);
      row.style.display = show ? "" : "none";
      if (show) visible++;
    });
    sections.forEach(function (sec) {
      var any = Array.prototype.some.call(
        sec.querySelectorAll(".ch-row"),
        function (r) { return r.style.display !== "none"; }
      );
      sec.style.display = any ? "" : "none";
    });
    if (count) count.textContent = visible + " shown";
    if (empty) empty.style.display = visible === 0 ? "block" : "none";
  }

  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      chips.forEach(function (c) { c.classList.remove("is-on"); });
      chip.classList.add("is-on");
      activeCat = chip.getAttribute("data-filter") || "all";
      apply();
    });
  });
  if (search) {
    search.addEventListener("input", apply);
    document.addEventListener("keydown", function (e) {
      if ((e.key === "/" && document.activeElement !== search) ||
          ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k")) {
        e.preventDefault();
        search.focus();
      }
    });
    apply();
  }

  // --- Flag spoiler reveal + copy -----------------------------------------
  document.querySelectorAll(".spoiler-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var box = btn.closest(".spoiler");
      if (box) {
        box.classList.add("revealed");
        btn.textContent = "Flag revealed";
        btn.setAttribute("aria-expanded", "true");
        btn.disabled = true;
      }
    });
  });

  document.querySelectorAll(".copy-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var box = btn.closest(".spoiler") || document;
      var code = box.querySelector("code");
      if (!code) return;
      var text = code.innerText.trim();
      function done() {
        var old = btn.textContent;
        btn.textContent = "Copied!";
        setTimeout(function () { btn.textContent = old; }, 1500);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, done);
      } else {
        done();
      }
    });
  });
})();
