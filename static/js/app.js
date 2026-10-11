// HouseMax UI glue: theme, menus, cart drawer, toasts, dialogs and scroll reveal.
(function () {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  // Theme (replaces ThemeContext): data-theme on <html>, remembered in localStorage + cookie.
  function setTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    try { localStorage.setItem("theme", theme); } catch (e) { /* private mode */ }
    document.cookie = "theme=" + theme + ";path=/;max-age=31536000;samesite=lax";
  }
  document.addEventListener("click", (e) => {
    if (e.target.closest("[data-theme-toggle]")) {
      setTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
    }
  });

  // Mobile menu + dropdowns (aria-expanded kept in sync; Escape closes)
  function closeMenus(except) {
    $$("[data-dropdown]").forEach((dd) => {
      const menu = $("[data-dropdown-menu]", dd);
      if (dd === except || !menu) return;
      menu.classList.add("hidden");
      const t = $("[data-dropdown-toggle]", dd);
      if (t) t.setAttribute("aria-expanded", "false");
    });
  }
  document.addEventListener("click", (e) => {
    const menuToggle = e.target.closest("[data-menu-toggle]");
    if (menuToggle) {
      const menu = $("[data-mobile-menu]");
      const open = menu.classList.toggle("hidden") === false;
      menuToggle.setAttribute("aria-expanded", String(open));
    }
    const ddToggle = e.target.closest("[data-dropdown-toggle]");
    if (ddToggle) {
      const dd = ddToggle.closest("[data-dropdown]");
      const menu = $("[data-dropdown-menu]", dd);
      const open = menu.classList.contains("hidden");
      closeMenus(dd);
      menu.classList.toggle("hidden", !open);
      ddToggle.setAttribute("aria-expanded", String(open));
      if (open) { const first = $("a, button", menu); if (first && e.detail === 0) first.focus(); }
    } else if (!e.target.closest("[data-dropdown-menu]")) {
      closeMenus();
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const open = $$("[data-dropdown]").find((dd) => { const m = $("[data-dropdown-menu]", dd); return m && !m.classList.contains("hidden"); });
    closeMenus();
    if (open) $("[data-dropdown-toggle]", open).focus();
  });
  document.addEventListener("focusin", (e) => {
    const dd = e.target.closest("[data-dropdown]");
    if (!dd) closeMenus();
  });

  // Cart drawer
  const drawer = () => $("#cart-drawer");
  const overlay = () => $("[data-cart-overlay]");
  function openCart() {
    drawer().classList.add("is-open");
    drawer().setAttribute("aria-hidden", "false");
    overlay().classList.remove("hidden");
  }
  function closeCart() {
    drawer().classList.remove("is-open");
    drawer().setAttribute("aria-hidden", "true");
    overlay().classList.add("hidden");
  }
  document.addEventListener("click", (e) => {
    const toggle = e.target.closest("[data-cart-toggle]");
    if (toggle) {
      if (toggle.dataset.href) { window.location.href = toggle.dataset.href; return; }
      openCart();
    }
    if (e.target.closest("[data-cart-close]") || e.target.matches("[data-cart-overlay]")) closeCart();
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeCart(); });
  document.body.addEventListener("cart-open", openCart);

  // Toasts: Django messages render server-side; HTMX responses send HX-Trigger {"toast": "..."}.
  function toast(text, isError) {
    const box = $("#toasts");
    if (!box || !text) return;
    const el = document.createElement("div");
    el.className = "toast pointer-events-auto rounded-md border bg-card px-4 py-3 text-sm shadow-lg " +
      (isError ? "border-destructive text-destructive" : "border-border");
    el.textContent = text;
    box.appendChild(el);
    setTimeout(() => el.remove(), 3500);
  }
  window.housemaxToast = toast;
  document.body.addEventListener("toast", (e) => toast(e.detail.value || e.detail));
  $$("[data-toast]").forEach((el) => setTimeout(() => el.remove(), 4000));
  document.body.addEventListener("htmx:responseError", (e) => {
    if (e.detail.xhr.status === 429) toast("Too many requests. Please slow down.", true);
    else toast("Something went wrong. Please try again.", true);
  });
  document.body.addEventListener("htmx:sendError", () => toast("Network error. Check your connection.", true));

  // <dialog> helpers: data-dialog-open="id", data-dialog-close
  document.addEventListener("click", (e) => {
    const opener = e.target.closest("[data-dialog-open]");
    if (opener) {
      const dlg = document.getElementById(opener.dataset.dialogOpen);
      if (dlg) dlg.showModal();
    }
    const closer = e.target.closest("[data-dialog-close]");
    if (closer && closer.closest("dialog")) closer.closest("dialog").close();
    if (e.target.tagName === "DIALOG") e.target.close(); // backdrop click
  });

  // Links that act like buttons for feature cards etc.
  document.addEventListener("click", (e) => {
    const card = e.target.closest("[data-action]");
    if (!card) return;
    if (card.dataset.action === "assistant") { const b = $("[data-ai-assistant]"); if (b) b.click(); }
    if (card.dataset.action === "consultation") { const d = $("#consultation-dialog"); if (d) d.showModal(); }
  });

  // Confirmation prompts for destructive forms: <form data-confirm="Are you sure?">
  document.addEventListener("submit", (e) => {
    const msg = e.target.dataset && e.target.dataset.confirm;
    if (msg && !window.confirm(msg)) e.preventDefault();
  }, true);

  // Before/after comparison sliders
  document.addEventListener("input", (e) => {
    if (!e.target.matches("[data-compare-range]")) return;
    e.target.closest("[data-compare]").style.setProperty("--pos", e.target.value + "%");
  });

  // <select data-autosubmit> submits its form on change.
  document.addEventListener("change", (e) => {
    if (e.target.matches("[data-autosubmit]")) e.target.form.requestSubmit();
  });

  // Tabs: <div data-tabs> buttons [data-tab="x"] and panels [data-panel="x"]
  function activateTab(root, name) {
    $$("[data-tab]", root).forEach((b) => b.classList.toggle("is-active", b.dataset.tab === name));
    $$("[data-panel]", root).forEach((p) => p.classList.toggle("hidden", p.dataset.panel !== name));
  }
  $$("[data-tabs]").forEach((root) => {
    activateTab(root, root.dataset.tabs || $("[data-tab]", root).dataset.tab);
    root.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-tab]");
      if (btn && root.contains(btn)) activateTab(root, btn.dataset.tab);
    });
  });

  // Scroll reveal (replaces ScrollReveal.tsx / framer-motion whileInView)
  function reveal(root) {
    const items = $$(".reveal:not(.is-visible)", root);
    if (!("IntersectionObserver" in window)) { items.forEach((el) => el.classList.add("is-visible")); return; }
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) { entry.target.classList.add("is-visible"); io.unobserve(entry.target); }
      });
    }, { threshold: 0.1 });
    items.forEach((el) => io.observe(el));
  }
  reveal(document);
  document.body.addEventListener("htmx:afterSettle", (e) => reveal(e.target));

  // Track client-side navigations for GA when HTMX pushes URLs.
  document.body.addEventListener("htmx:pushedIntoHistory", () => {
    if (typeof window.gtag === "function") window.gtag("event", "page_view", { page_path: location.pathname + location.search });
  });
})();
