// Checkout: POST the shipping form to /payment/create-intent, then either follow the demo redirect
// or mount Stripe's Payment Element and confirm the PaymentIntent.
(function () {
  "use strict";
  const form = document.getElementById("checkout-form");
  if (!form) return;
  const button = form.querySelector("[data-submit]");
  const label = button.querySelector("[data-label]");
  const spinner = button.querySelector("[data-spinner]");
  const saved = form.querySelector("[name=saved_address]");
  const newAddress = form.querySelector("[data-new-address]");
  let stripe = null, elements = null, returnUrl = null;

  function toggleNewAddress() {
    if (saved) newAddress.classList.toggle("hidden", Boolean(saved.value));
  }
  if (saved) { saved.addEventListener("change", toggleNewAddress); toggleNewAddress(); }

  function busy(on) {
    button.disabled = on;
    spinner.classList.toggle("hidden", !on);
  }

  function showErrors(errors) {
    form.querySelectorAll("[data-field-error]").forEach((el) => el.remove());
    const general = form.querySelector('[data-error="__all__"]');
    general.classList.add("hidden");
    Object.entries(errors || {}).forEach(([name, messages]) => {
      if (name === "__all__") {
        general.textContent = messages.join(" ");
        general.classList.remove("hidden");
        return;
      }
      const input = form.querySelector(`[name="${name}"]`);
      if (!input) return;
      const p = document.createElement("p");
      p.className = "field-error"; p.dataset.fieldError = "1"; p.textContent = messages.join(" ");
      input.insertAdjacentElement("afterend", p);
    });
  }

  async function createIntent() {
    const res = await fetch(form.action, {
      method: "POST",
      body: new FormData(form),
      headers: { "X-CSRFToken": form.querySelector("[name=csrfmiddlewaretoken]").value },
    });
    const data = await res.json().catch(() => ({ errors: { __all__: ["Unexpected server response."] } }));
    if (!res.ok) { showErrors(data.errors); return null; }
    return data;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    busy(true);
    try {
      if (!elements) {
        const data = await createIntent();
        if (!data) return;
        if (data.redirect) { window.location.href = data.redirect; return; }
        stripe = window.Stripe(form.dataset.stripeKey);
        elements = stripe.elements({ clientSecret: data.client_secret, appearance: { theme: "stripe" } });
        elements.create("payment").mount("#payment-element");
        returnUrl = data.return_url;
        form.querySelector("[data-payment-step]").classList.remove("hidden");
        form.querySelectorAll("input, textarea, select").forEach((el) => {
          if (el.name !== "csrfmiddlewaretoken") el.disabled = true;
        });
        label.textContent = "Pay now";
        return;
      }
      const { error } = await stripe.confirmPayment({ elements, confirmParams: { return_url: returnUrl } });
      if (error) {
        const box = form.querySelector("[data-payment-error]");
        box.textContent = error.message;
        box.classList.remove("hidden");
      }
    } finally {
      busy(false);
    }
  });
})();
