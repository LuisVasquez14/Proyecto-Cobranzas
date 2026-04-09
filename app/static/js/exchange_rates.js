requireAuth();

let allRates = [];
let editModalInstance = null;

// ── Helpers ───────────────────────────────────────────────────────────────────

function todayISO() {
  return new Date().toISOString().split("T")[0];
}

document.getElementById("er_date").value = todayISO();

// ── Carga ─────────────────────────────────────────────────────────────────────

async function loadRates() {
  const response = await fetch("/exchange-rates", { headers: authHeaders() });
  if (!response.ok) { logout(); return; }
  allRates = await response.json();
  renderRates(allRates);
}

function renderRates(rates) {
  const table = document.getElementById("exchangeRatesTable");
  table.innerHTML = "";

  if (!rates.length) {
    table.innerHTML = `<tr><td colspan="6" class="text-center text-muted">Sin registros</td></tr>`;
    return;
  }

  rates.forEach((r) => {
    const sourceBadge = r.source === "SUNAT"
      ? `<span class="badge bg-danger">SUNAT</span>`
      : r.source === "exchangerate-api"
      ? `<span class="badge bg-info text-dark">exchangerate-api</span>`
      : `<span class="badge bg-secondary">${r.source}</span>`;

    table.innerHTML += `
      <tr>
        <td>${r.date}</td>
        <td><strong>${r.currency}</strong></td>
        <td>S/ ${Number(r.buy_rate).toFixed(4)}</td>
        <td><strong>S/ ${Number(r.sell_rate).toFixed(4)}</strong></td>
        <td>${sourceBadge}</td>
        <td>
          <button class="btn btn-outline-secondary btn-sm me-1" onclick="openEditModal(${r.id})">✏️</button>
          <button class="btn btn-outline-danger btn-sm" onclick="deleteRate(${r.id})">🗑️</button>
        </td>
      </tr>
    `;
  });
}

// ── Filtrar por mes ───────────────────────────────────────────────────────────

function filterByMonth() {
  const month = document.getElementById("filterMonth").value; // "2024-03"
  if (!month) { renderRates(allRates); return; }
  const filtered = allRates.filter((r) => r.date.startsWith(month));
  renderRates(filtered);
}

// ── Consulta automática desde fuentes ────────────────────────────────────────

document.getElementById("fetchTodayBtn").addEventListener("click", async () => {
  const btn = document.getElementById("fetchTodayBtn");
  btn.disabled = true;
  btn.textContent = "Consultando...";

  const response = await fetch("/exchange-rates/fetch-today", {
    method: "POST",
    headers: authHeaders(),
  });

  btn.disabled = false;
  btn.textContent = "🔄 Consultar hoy desde fuentes oficiales";

  if (!response.ok) {
    const err = await response.json();
    alert(err.detail || "No se pudo consultar el tipo de cambio");
    return;
  }

  const data = await response.json();
  const msg = data.map(r => `${r.currency}: Compra S/${Number(r.buy_rate).toFixed(4)} | Venta S/${Number(r.sell_rate).toFixed(4)}`).join("\n");
  alert(`✅ Tipo de cambio actualizado:\n\n${msg}`);
  await loadRates();
});

// ── Registro manual ───────────────────────────────────────────────────────────

const form = document.getElementById("exchangeRateForm");
if (form) {
  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const payload = {
      date:      document.getElementById("er_date").value,
      currency:  document.getElementById("er_currency").value,
      buy_rate:  Number(document.getElementById("er_buy").value),
      sell_rate: Number(document.getElementById("er_sell").value),
      source:    document.getElementById("er_source").value || "manual",
    };

    const response = await fetch("/exchange-rates", {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(payload),
    });

    const data = await response.json();
    if (!response.ok) { alert(data.detail || "No se pudo guardar"); return; }

    form.reset();
    document.getElementById("er_date").value = todayISO();
    document.getElementById("er_source").value = "manual";
    await loadRates();
  });
}

// ── Editar ────────────────────────────────────────────────────────────────────

function openEditModal(rateId) {
  const r = allRates.find((x) => x.id === rateId);
  if (!r) return;

  document.getElementById("edit_rate_id").value = r.id;
  document.getElementById("edit_rate_info").textContent = `${r.currency} — ${r.date}`;
  document.getElementById("edit_buy").value  = r.buy_rate;
  document.getElementById("edit_sell").value = r.sell_rate;
  document.getElementById("edit_source").value = r.source;

  editModalInstance = new bootstrap.Modal(document.getElementById("editRateModal"));
  editModalInstance.show();
}

document.getElementById("saveEditRateBtn").addEventListener("click", async () => {
  const id = document.getElementById("edit_rate_id").value;

  const payload = {
    buy_rate:  Number(document.getElementById("edit_buy").value),
    sell_rate: Number(document.getElementById("edit_sell").value),
    source:    document.getElementById("edit_source").value,
  };

  const response = await fetch(`/exchange-rates/${id}`, {
    method: "PUT",
    headers: authHeaders(),
    body: JSON.stringify(payload),
  });

  const data = await response.json();
  if (!response.ok) { alert(data.detail || "No se pudo actualizar"); return; }

  if (editModalInstance) editModalInstance.hide();
  await loadRates();
});

// ── Eliminar ──────────────────────────────────────────────────────────────────

async function deleteRate(rateId) {
  if (!confirm("¿Eliminar este tipo de cambio?")) return;

  const response = await fetch(`/exchange-rates/${rateId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });

  if (!response.ok) {
    const data = await response.json();
    alert(data.detail || "No se pudo eliminar");
    return;
  }
  await loadRates();
}

// ── Init ──────────────────────────────────────────────────────────────────────
loadRates();