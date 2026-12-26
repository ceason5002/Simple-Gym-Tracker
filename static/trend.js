/* Progress charts: pointing at or tapping a mark shows its value in the chart's heading. */
(function () {
  "use strict";
  document.querySelectorAll("[data-trend]").forEach((fig) => {
    const now = fig.querySelector("[data-trend-now]"), latest = now.textContent;
    const show = (e) => { const t = e.target.dataset && e.target.dataset.text; if (t) now.textContent = t; };
    fig.addEventListener("pointerover", show);
    fig.addEventListener("click", show);
    fig.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") now.textContent = latest; });
  });
})();
