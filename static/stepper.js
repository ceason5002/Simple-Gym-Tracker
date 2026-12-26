/* Minus/plus buttons around a number input. The input itself still takes typing and the arrow keys.
   Markup: [data-stepper] > button[data-step] + input[type=number] + button[data-step]. Buttons start hidden,
   so without JavaScript only the working input shows. */
(function () {
  "use strict";
  const status = document.getElementById("step-status");

  document.querySelectorAll("[data-stepper]").forEach((box) => {
    const input = box.querySelector("input");
    box.querySelectorAll("[data-step]").forEach((b) => {
      b.hidden = false;
      b.addEventListener("click", () => {
        const min = Number(input.min || 0), max = Number(input.max || Infinity);
        const next = (parseFloat(input.value) || 0) + Number(b.dataset.step);
        input.value = Math.round(Math.min(max, Math.max(min, next)) * 100) / 100;
        input.dispatchEvent(new Event("input", { bubbles: true }));
        if (status) status.textContent = `${input.labels[0].textContent}: ${input.value}`;   // for screen readers
      });
    });
  });
})();
