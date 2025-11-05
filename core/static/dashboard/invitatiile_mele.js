document.addEventListener("click", async (event) => {
  const trigger = event.target.closest("[data-copy-link]");
  if (!trigger) {
    return;
  }

  event.preventDefault();
  const link = trigger.getAttribute("data-link");
  try {
    await navigator.clipboard.writeText(link);
    window.showToast?.("Link copiat");
  } catch (err) {
    window.showToast?.("Nu am putut copia");
  }
});

(function () {
  const input = document.getElementById("q");
  const grid = document.getElementById("grid");
  const empty = document.getElementById("empty-js");
  if (!input || !grid) {
    return;
  }

  let timeoutId;

  function applyFilter() {
    const query = (input.value || "").trim().toLowerCase();
    const cards = Array.from(grid.querySelectorAll(".invite-card"));
    let visible = 0;

    cards.forEach((card) => {
      const title = card.querySelector(".invite-card__title")?.textContent.toLowerCase() || "";
      const show = !query || title.includes(query);
      card.style.display = show ? "" : "none";
      visible += show ? 1 : 0;
    });

    if (empty) {
      empty.style.display = visible ? "none" : "block";
    }
  }

  input.addEventListener("input", () => {
    window.clearTimeout(timeoutId);
    timeoutId = window.setTimeout(applyFilter, 250);
  });
})();
