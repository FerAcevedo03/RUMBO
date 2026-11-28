(() => {
  const root = document.documentElement;
  const header = document.getElementById('siteHeader');
  const navToggle = document.getElementById('navToggle');
  const mainNav = document.getElementById('mainNav');
  const themeToggle = document.getElementById('themeToggle');

  const savedTheme = localStorage.getItem('rumbo-theme');
  if (savedTheme) root.dataset.theme = savedTheme;

  themeToggle?.addEventListener('click', () => {
    const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
    root.dataset.theme = next;
    localStorage.setItem('rumbo-theme', next);
  });

  navToggle?.addEventListener('click', () => {
    const open = mainNav.classList.toggle('open');
    navToggle.setAttribute('aria-expanded', String(open));
  });

  document.addEventListener('click', (event) => {
    if (mainNav?.classList.contains('open') && !mainNav.contains(event.target) && !navToggle.contains(event.target)) {
      mainNav.classList.remove('open');
      navToggle.setAttribute('aria-expanded', 'false');
    }
  });

let lastScrollY = window.scrollY;
  const updateHeader = () => {
    const currentY = window.scrollY;
    header?.classList.toggle('scrolled', currentY > 8);
    if (currentY > 90 && currentY > lastScrollY) {
      header?.classList.add('nav-hidden');
    } else {
      header?.classList.remove('nav-hidden');
    }
    lastScrollY = currentY;
  };
  updateHeader();
  window.addEventListener('scroll', updateHeader, { passive: true });

  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => entry.isIntersecting && entry.target.classList.add('visible'));
  }, { threshold: 0.12 });
  document.querySelectorAll('.reveal').forEach((element) => observer.observe(element));

  document.querySelectorAll('.toast-close').forEach((button) => {
    button.addEventListener('click', () => button.closest('.toast')?.remove());
  });
  window.setTimeout(() => {
    document.querySelectorAll('.toast').forEach((toast) => toast.remove());
  }, 5500);

  document.querySelectorAll('[data-copy]').forEach((button) => {
    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(button.dataset.copy);
        const old = button.textContent;
        button.textContent = 'Copiado';
        setTimeout(() => (button.textContent = old), 1400);
      } catch (_) {
        button.textContent = 'Selecciona el código';
      }
    });
  });

  /* Estilos dinámicos (Recomendación y barras de puntaje) */
  document.querySelectorAll('[data-bg]').forEach((el) => {
    el.style.setProperty('--recommendation-image', `url('${el.dataset.bg}')`);
  });
  document.querySelectorAll('[data-width]').forEach((el) => {
    el.style.width = `${el.dataset.width}%`;
  });

  const compareButton = document.getElementById('compareSelected');
  compareButton?.addEventListener('click', () => {
    const selected = [...document.querySelectorAll('.compare-box:checked')].map((box) => box.value);
    if (selected.length < 2) {
      alert('Selecciona al menos dos destinos para comparar.');
      return;
    }
    if (selected.length > 3) {
      alert('Puedes comparar como máximo tres destinos.');
      return;
    }
    window.location.href = `/comparar?destinos=${selected.join(',')}`;
  });
  document.querySelectorAll('.compare-box').forEach((box) => {
    box.addEventListener('change', () => {
      const selected = document.querySelectorAll('.compare-box:checked');
      if (selected.length > 3) {
        box.checked = false;
        alert('Puedes seleccionar un máximo de tres destinos.');
      }
    });
  });

  const extras = [
    ['insurance', 'Seguro de viaje', 'S/ 25'],
    ['airport_vip', 'Asistencia en aeropuerto', 'S/ 20'],
    ['photo_pack', 'Pack fotográfico', 'S/ 40'],
    ['flexible', 'Cambio flexible', 'S/ 30']
  ];

  function futureDate(days = 30) {
    const d = new Date();
    d.setDate(d.getDate() + days);
    return d.toISOString().slice(0, 10);
  }

  function openPackageModal(packageId, packageName) {
    const backdrop = document.createElement('div');
    backdrop.className = 'modal-backdrop';
    backdrop.innerHTML = `
      <div class="package-modal" role="dialog" aria-modal="true" aria-label="Personalizar ${packageName}">
        <div class="modal-head">
          <div><span class="eyebrow">Personaliza tu viaje</span><h2>${packageName}</h2></div>
          <button class="modal-close" type="button" aria-label="Cerrar">×</button>
        </div>
        <form class="modal-body" method="post" action="/carrito/agregar/${encodeURIComponent(packageId)}">
          <div class="form-grid">
            <label class="field"><span>Viajeros</span><input type="number" name="travelers" min="1" max="12" value="1" required></label>
            <label class="field"><span>Fecha estimada</span><input type="date" name="travel_date" min="${new Date().toISOString().slice(0, 10)}" value="${futureDate()}" required></label>
          </div>
          <p class="eyebrow">Extras opcionales</p>
          <div class="modal-extra-grid">
            ${extras.map(([id, name, price]) => `<label><input type="checkbox" name="extras" value="${id}"><span><strong>${name}</strong><small>+ ${price} por viajero</small></span></label>`).join('')}
          </div>
          <button class="button button-primary button-block button-lg" type="submit">Agregar al carrito →</button>
        </form>
      </div>`;
    document.body.appendChild(backdrop);
    document.body.classList.add('modal-open');
    const close = () => {
      backdrop.remove();
      document.body.classList.remove('modal-open');
    };
    backdrop.querySelector('.modal-close').addEventListener('click', close);
    backdrop.addEventListener('click', (event) => event.target === backdrop && close());
    document.addEventListener('keydown', function escape(event) {
      if (event.key === 'Escape') {
        close();
        document.removeEventListener('keydown', escape);
      }
    });
  }

  document.querySelectorAll('.open-package-modal').forEach((button) => {
    button.addEventListener('click', () => openPackageModal(button.dataset.packageId, button.dataset.packageName));
  });
})();

/* si una imagen externa falla, se usa una imagen local */
document.addEventListener('error', function (e) {
  var t = e.target;
  if (t && t.tagName === 'IMG' && !t.dataset.fallback) {
    t.dataset.fallback = '1';
    t.src = '/static/img/placeholder.svg';
  }
}, true);