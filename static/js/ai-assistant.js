// AI design assistant widget (vanilla port of AIAssistant.tsx). Talks to POST /api/ai-chat.
(function () {
  "use strict";
  const root = document.querySelector("[data-ai-root]");
  if (!root) return;
  const panel = root.querySelector("[data-ai-panel]");
  const list = root.querySelector("[data-ai-messages]");
  const form = root.querySelector("[data-ai-form]");
  const history = [];

  function csrf() {
    const m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : "";
  }

  function bubble(role, text) {
    const el = document.createElement("div");
    el.className = role === "user"
      ? "ml-auto max-w-[85%] rounded-lg bg-primary p-3 text-primary-foreground"
      : "max-w-[85%] rounded-lg bg-muted p-3 whitespace-pre-wrap";
    el.textContent = text;
    list.appendChild(el);
    list.scrollTop = list.scrollHeight;
    return el;
  }

  function productCards(products) {
    const wrap = document.createElement("div");
    wrap.className = "grid gap-2";
    products.forEach((p) => {
      const a = document.createElement("a");
      a.href = p.url;
      a.className = "flex items-center gap-3 rounded-md border border-border bg-background p-2 hover:border-primary";
      const img = document.createElement("img");
      img.src = p.image; img.alt = p.name; img.className = "h-12 w-12 rounded object-cover";
      const info = document.createElement("div");
      const name = document.createElement("div"); name.className = "font-medium"; name.textContent = p.name;
      const price = document.createElement("div"); price.className = "text-xs text-muted-foreground";
      price.textContent = "₹" + Math.round(Number(p.price)).toLocaleString("en-IN");
      info.append(name, price);
      a.append(img, info);
      wrap.appendChild(a);
    });
    list.appendChild(wrap);
    list.scrollTop = list.scrollHeight;
  }

  root.querySelector("[data-ai-assistant]").addEventListener("click", () => {
    if (root.dataset.authenticated !== "1") {
      panel.classList.remove("hidden"); panel.classList.add("flex");
      if (!panel.dataset.prompted) {
        bubble("assistant", "Please sign in to chat with the design assistant.");
        const a = document.createElement("a");
        a.href = root.dataset.loginUrl; a.className = "btn-primary btn-sm"; a.textContent = "Sign in";
        list.appendChild(a);
        panel.dataset.prompted = "1";
      }
      return;
    }
    panel.classList.toggle("hidden");
    panel.classList.toggle("flex");
    if (!panel.classList.contains("hidden")) form.message.focus();
  });
  root.querySelector("[data-ai-close]").addEventListener("click", () => {
    panel.classList.add("hidden"); panel.classList.remove("flex");
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const message = form.message.value.trim();
    if (!message || root.dataset.authenticated !== "1") return;
    form.message.value = "";
    bubble("user", message);
    const pending = bubble("assistant", "…");
    try {
      const res = await fetch("/api/ai-chat", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
        body: JSON.stringify({ message, conversationHistory: history.slice(-10) }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || (res.status === 429 ? "Rate limit exceeded. Please try again in a moment." : "Request failed"));
      pending.textContent = data.response;
      history.push({ role: "user", content: message }, { role: "assistant", content: data.response });
      if (data.products && data.products.length) productCards(data.products);
      if (data.redirect) setTimeout(() => { window.location.href = data.redirect; }, 1500);
    } catch (err) {
      pending.textContent = err.message || "Sorry, I couldn't reach the assistant.";
    }
  });
})();
