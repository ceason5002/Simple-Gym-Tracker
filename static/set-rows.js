/* Rows of sets (templates/_set_rows.html): add, remove, renumber. On the workout page it also switches between
   the quick form (identical sets) and one row per set. The hidden half is a disabled fieldset, so it isn't sent. */
(function () {
  "use strict";
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];

  const box = $("[data-set-rows]");
  if (!box) return;
  const list = $("[data-rows]", box), blank = $("template", box);
  const total = $("[name$=-TOTAL_FORMS]", box), max = Number(box.dataset.max), add = $("[data-add-set]", box);
  const rows = () => $$("[data-row]", list);
  const field = (row, name) => $(`[name$=-${name}]`, row);

  function renumber() {
    rows().forEach((row, i, all) => {
      $$("[name], [id], [for]", row).forEach((el) => ["name", "id", "for"].forEach((a) => {
        if (el.hasAttribute(a)) el.setAttribute(a, el.getAttribute(a).replace(/-(\d+|__prefix__)-/, `-${i}-`));
      }));
      $("[data-label]", row).textContent = `Set ${i + 1}`;
      row.setAttribute("aria-label", `Set ${i + 1}`);
      const rm = $("[data-remove-set]", row);
      rm.hidden = all.length < 2;
      rm.setAttribute("aria-label", `Remove set ${i + 1}`);
    });
    total.value = rows().length;
    add.disabled = rows().length >= max;
  }

  function addRow(values) {
    if (rows().length >= max) return null;
    list.append(blank.content.cloneNode(true));
    const row = rows().at(-1);
    Object.entries(values).forEach(([k, v]) => { field(row, k).value = v; });
    renumber();
    return row;
  }

  add.addEventListener("click", () => {
    const last = rows().at(-1);         // the next set usually starts from the same numbers
    const row = addRow(last ? { weight: field(last, "weight").value, reps: field(last, "reps").value } : {});
    if (row) field(row, "reps").focus();
  });
  list.addEventListener("click", (e) => {
    const b = e.target.closest("[data-remove-set]");
    if (!b) return;
    const i = rows().indexOf(b.closest("[data-row]"));
    rows()[i].remove();
    renumber();
    field(rows()[Math.min(i, rows().length - 1)], "weight").focus();
  });
  renumber();

  /* ---------- workout page: quick form or one row per set ---------- */
  const quick = $("[data-mode=quick]"), each = $("[data-mode=each]"), mode = $("#lift-mode");
  if (!quick || !each) return;
  const toggle = $("[data-toggle-mode]");
  toggle.hidden = false;

  function show(name) {
    mode.value = name;
    [quick, each].forEach((f) => { f.hidden = f.disabled = f.dataset.mode !== name; });
    toggle.textContent = name === "quick" ? "Different sets" : "Same for every set";
  }
  toggle.addEventListener("click", () => {
    if (mode.value === "each") { show("quick"); return; }
    const val = (id) => document.getElementById(id).value;
    const untouched = rows().every((r) => !field(r, "weight").value && !field(r, "reps").value);
    if (untouched) {                    // start from what the quick form says
      rows().forEach((r) => r.remove());
      const n = Math.min(max, Math.max(1, parseInt(val("f_s"), 10) || 1));
      for (let i = 0; i < n; i++) addRow({ weight: val("f_w"), reps: val("f_r"), rir: val("f_rir") });
    }
    show("each");
    field(rows()[0], "weight").focus();
  });
  document.addEventListener("lift:quick", () => show("quick"));   // a planned exercise fills the quick form
  show(mode.value);
})();
