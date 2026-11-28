(() => {
  const form = document.getElementById('checkoutForm');
  if (!form) return;
  const radios = [...form.querySelectorAll('input[name="payment_method"]')];
  const panels = [...form.querySelectorAll('[data-payment-panel]')];
  const cardInput = form.querySelector('input[name="card_number"]');
  const expiryInput = form.querySelector('input[name="expiry"]');

  function panelFor(method) {
    if (['yape', 'plin'].includes(method)) return 'mobile';
    return method;
  }

  function updatePanels() {
    const selected = form.querySelector('input[name="payment_method"]:checked')?.value || 'card';
    const visible = panelFor(selected);
    panels.forEach((panel) => {
      const active = panel.dataset.paymentPanel === visible;
      panel.hidden = !active;
      panel.querySelectorAll('input').forEach((input) => (input.disabled = !active));
    });
  }

  radios.forEach((radio) => radio.addEventListener('change', updatePanels));
  updatePanels();

  cardInput?.addEventListener('input', () => {
    const digits = cardInput.value.replace(/\D/g, '').slice(0, 19);
    cardInput.value = digits.replace(/(.{4})/g, '$1 ').trim();
  });
  expiryInput?.addEventListener('input', () => {
    const digits = expiryInput.value.replace(/\D/g, '').slice(0, 4);
    expiryInput.value = digits.length > 2 ? `${digits.slice(0, 2)}/${digits.slice(2)}` : digits;
  });
  form.addEventListener('submit', () => {
    const button = form.querySelector('button[type="submit"]');
    if (button) {
      button.disabled = true;
      button.textContent = 'Registrando reserva...';
    }
  });
})();
