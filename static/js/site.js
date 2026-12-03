/* WattWise - the only JavaScript on the site.
   Pages, forms and calculations are handled by Python; this file only makes
   two small things nicer:
     1. the appliance picker filters as you type (the Search button still works
        without it, because the form submits to Python)
     2. asking before deleting something. */

(function () {
  "use strict";

  /* 1. Search the appliance list as the user types. */
  const searchBox = document.getElementById("presetSearch");

  if (searchBox) {
    const cards = Array.prototype.slice.call(document.querySelectorAll("[data-preset]"));
    const sections = Array.prototype.slice.call(document.querySelectorAll("[data-preset-section]"));
    const counter = document.getElementById("presetCount");
    const emptyMessage = document.getElementById("presetEmpty");
    const total = cards.length;

    const applyFilter = function () {
      const needle = searchBox.value.trim().toLowerCase();
      let shown = 0;

      cards.forEach(function (card) {
        const match = !needle || (card.dataset.search || "").indexOf(needle) !== -1;
        card.hidden = !match;
        if (match) shown += 1;
      });

      sections.forEach(function (section) {
        section.hidden = !section.querySelector("[data-preset]:not([hidden])");
      });

      if (counter) counter.textContent = shown + " of " + total;
      if (emptyMessage) emptyMessage.hidden = shown !== 0;
    };

    searchBox.addEventListener("input", applyFilter);
    applyFilter();
  }

  /* 2. Ask before deleting or replacing anything. */
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.dataset.confirm)) {
        event.preventDefault();
      }
    });
  });

  /* 3. Print button on the bill report. */
  const printButton = document.getElementById("printBtn");
  if (printButton) {
    printButton.addEventListener("click", function () {
      window.print();
    });
  }
})();
