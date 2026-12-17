(() => {
  document.querySelectorAll("input[data-digit-limit]").forEach((input) => {
    const digitLimit = Number(input.dataset.digitLimit);
    input.addEventListener("input", () => {
      input.value = input.value.replace(/\D/g, "").slice(0, digitLimit);
    });
  });

  const chart = document.getElementById("attendance-chart");
  const valuesNode = document.getElementById("attendance-data");
  const monthsNode = document.getElementById("months-data");
  if (chart && valuesNode && monthsNode) {

  const values = JSON.parse(valuesNode.textContent);
  const months = JSON.parse(monthsNode.textContent);
  const render = () => {
    const width = Math.max(chart.clientWidth, 240);
    const height = chart.clientHeight || 120;
    const left = 25;
    const right = width - 8;
    const top = 8;
    const bottom = height - 19;
    const x = (index) => left + (right - left) * index / Math.max(values.length - 1, 1);
    const y = (value) => bottom - value / 100 * (bottom - top);
    const points = values.map((value, index) => value === null ? null : `${x(index)},${y(value)}`);
    const segments = [];
    let segment = [];
    points.forEach((point) => {
      if (point === null) {
        if (segment.length) segments.push(segment);
        segment = [];
      } else {
        segment.push(point);
      }
    });
    if (segment.length) segments.push(segment);

    const ticks = [0, 25, 50, 75, 100];
    const grid = ticks.map((tick) => `
      <line x1="${left}" y1="${y(tick)}" x2="${right}" y2="${y(tick)}" stroke="#edf1f5"/>
      <text x="0" y="${y(tick) + 2}" fill="#8795a8" font-size="6">${tick}%</text>
    `).join("");
    const labels = months.map((month, index) => `
      <text x="${x(index)}" y="${height - 2}" text-anchor="middle" fill="#8795a8" font-size="6">${month}</text>
    `).join("");
    const lines = segments
      .filter((items) => items.length > 1)
      .map((items) => `<polyline points="${items.join(" ")}" fill="none" stroke="#3569e8" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>`)
      .join("");
    const dots = values.map((value, index) => value === null ? "" : `
      <circle cx="${x(index)}" cy="${y(value)}" r="2.3" fill="#3569e8">
        <title>${months[index]}: ${Number(value).toFixed(1)}%</title>
      </circle>
    `).join("");

    chart.innerHTML = `
      <svg viewBox="0 0 ${width} ${height}" width="100%" height="100%" role="img" aria-label="Asistencia mensual basada en registros">
        ${grid}${lines}${dots}${labels}
      </svg>`;
  };

  render();
  window.addEventListener("resize", render, { passive: true });
  }

  const studentForm = document.querySelector("form[data-representative-lookup-url]");
  if (!studentForm) return;

  const cedulaInput = document.getElementById("id_cedula_representante");
  const status = document.getElementById("representative-lookup-status");
  const lookupButton = studentForm.querySelector(".representative-lookup-button");
  const representativeFields = {
    nombre_apellido: document.getElementById("id_nombre_apellido"),
    direccion: document.getElementById("id_direccion"),
    sexo_representante: document.getElementById("id_sexo_representante"),
    parentesco: document.getElementById("id_parentesco"),
  };

  const lookupRepresentative = async () => {
    const cedula = cedulaInput.value.trim();
    if (!cedula) {
      status.textContent = "Ingresa la cédula del representante para buscarlo.";
      return;
    }

    lookupButton.disabled = true;
    status.textContent = "Buscando representante...";
    const url = new URL(studentForm.dataset.representativeLookupUrl, window.location.origin);
    url.searchParams.set("cedula", cedula);

    try {
      const response = await fetch(url, { headers: { Accept: "application/json" } });
      const result = await response.json();
      if (!response.ok) {
        status.textContent = result.error || "No se pudo consultar la cédula.";
        return;
      }

      if (!result.found) {
        Object.values(representativeFields).forEach((field) => { field.value = ""; });
        status.textContent = "No existe un representante con esa cédula. Completa sus datos para crearlo.";
        return;
      }

      Object.entries(representativeFields).forEach(([name, field]) => {
        field.value = result[name];
      });
      status.textContent = "Representante encontrado. Se cargaron sus datos.";
    } catch {
      status.textContent = "No se pudo consultar la cédula. Inténtalo nuevamente.";
    } finally {
      lookupButton.disabled = false;
    }
  };

  lookupButton.addEventListener("click", lookupRepresentative);
  cedulaInput.addEventListener("change", lookupRepresentative);
})();
