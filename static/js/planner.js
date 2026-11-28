(() => {
  // Referencias del formulario y botones del planificador
  const form = document.getElementById('plannerForm');
  if (!form) return;

  const steps = [...form.querySelectorAll('.planner-step')];
  const nextButton = document.getElementById('nextStep');
  const prevButton = document.getElementById('prevStep');
  const submitButton = document.getElementById('submitPlanner');
  const progressBar = document.getElementById('progressBar');
  const progressLabel = document.getElementById('progressLabel');
  const progressPercent = document.getElementById('progressPercent');
  let current = 0;

  // Revisa que el paso actual tenga sus campos obligatorios llenos
  function validateStep(index) {
    const required = [...steps[index].querySelectorAll('[required]')];
    const groups = new Set(required.filter((el) => el.type === 'radio').map((el) => el.name));
    let valid = true;

    groups.forEach((name) => {
      if (!form.querySelector(`input[name="${name}"]:checked`)) valid = false;
    });

    required.filter((el) => !['radio', 'checkbox'].includes(el.type)).forEach((el) => {
      if (!el.value) valid = false;
    });

    // Si falta algo, agita el bloque y enfoca el primer campo
    if (!valid) {
      steps[index].classList.add('invalid-step');
      setTimeout(() => steps[index].classList.remove('invalid-step'), 350);
      const first = steps[index].querySelector('[required]');
      first?.focus({ preventScroll: true });
    }
    return valid;
  }

  // Muestra el paso actual, actualiza el porcentaje y alterna los botones
  function render() {
    steps.forEach((step, index) => step.classList.toggle('active', index === current));

    const percent = Math.round(((current + 1) / steps.length) * 100);
    progressBar.style.width = `${percent}%`;
    progressLabel.textContent = `Paso ${current + 1} de ${steps.length}`;
    progressPercent.textContent = `${percent}%`;

    prevButton.disabled = current === 0;
    nextButton.hidden = current === steps.length - 1;
    submitButton.hidden = current !== steps.length - 1;

    // Solo sube el scroll en celular/tablet
    if (window.innerWidth < 960) {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }

  // Boton Siguiente
  nextButton.addEventListener('click', () => {
    if (!validateStep(current)) return;
    current = Math.min(current + 1, steps.length - 1);
    render();
  });

  // Boton Atras
  prevButton.addEventListener('click', () => {
    current = Math.max(current - 1, 0);
    render();
  });

  // Envio final del formulario
  form.addEventListener('submit', (event) => {
    if (!validateStep(current)) {
      event.preventDefault();
    } else {
      submitButton.disabled = true;
      submitButton.textContent = 'Analizando destinos...';
    }
  });

  // Limpia selecciones viejas al entrar y dibuja el paso 1
  form.reset();
  render();
})();