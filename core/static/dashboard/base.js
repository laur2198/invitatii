(function () {
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("overlay");
  const toggles = document.querySelectorAll("[data-drawer-toggle]");
  const closes = document.querySelectorAll("[data-drawer-close]");

  if (!sidebar) {
    return;
  }

  const body = document.body;
  sidebar.setAttribute("aria-hidden", "false");
  overlay && (overlay.hidden = true);
  toggles.forEach((btn) => btn.setAttribute("aria-expanded", "false"));

  function setState(isOpen) {
    sidebar.classList.toggle("is-open", isOpen);
    if (overlay) {
      overlay.hidden = !isOpen;
    }
    body.classList.toggle("nav-open", isOpen);
    sidebar.setAttribute("aria-hidden", isOpen ? "false" : "true");
    toggles.forEach((btn) => btn.setAttribute("aria-expanded", isOpen ? "true" : "false"));
  }

  function open() {
    setState(true);
  }

  function close() {
    setState(false);
  }

  toggles.forEach((btn) => {
    btn.addEventListener("click", (event) => {
      event.preventDefault();
      const isOpen = sidebar.classList.contains("is-open");
      setState(!isOpen);
    });
  });

  closes.forEach((btn) => {
    btn.addEventListener("click", (event) => {
      event.preventDefault();
      close();
    });
  });

  overlay?.addEventListener("click", close);

  window.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      close();
    }
  });

  window.dashboardDrawer = { open, close };
})();

(function () {
  const toast = document.getElementById("toast");
  if (!toast) {
    return;
  }

  window.showToast = (message, duration = 1600) => {
    toast.textContent = message;
    toast.classList.add("show");
    window.setTimeout(() => {
      toast.classList.remove("show");
    }, duration);
  };
})();
