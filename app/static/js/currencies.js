requireAuth();

let allCurrencies = [];
let editModalInstance = null;

// ── Carga inicial ────────────────────────────────────────────────────────────

async function loadCurrencies() {
  const response = await fetch("/currencies/all", { headers: authHeaders() });

  if (!response.ok) { logout(); return; }

  allCurrencies = await response.json();
  renderCurrencies();
  populateExchangeSelects();
}

// ── Render tabla ─────────────────────────────────────────────────────────────

function renderCurrencies() {
  const table = document.getElementById("currenciesTable");
  table.innerHTML = "";

  if (!allCurrencies.length) {
    table.innerHTML = `<tr><td colspan="6" class="text-center text-muted">Sin monedas registradas</td></tr>`;
    return;
  }

  allCurrencies.forEach((c) => {
    table.innerHTML += `
      <tr>
        <td><strong>${c.code}</strong></td>
        <td>${c.name}</td>
        <td>${c.symbol}</td>
        <td>${c.is_default ? '<span class="badge bg-primary">Default</span>' : ""}</td>
        <td>${c.is_active
          ? '<span class="badge bg-success">Activa</span>'
          : '<span class="badge bg-secondary">Inactiva</span>'}</td>
        <td>
          <button class="btn btn-outline-secondary btn-sm me-1" onclick="openEditModal(${c.id})">✏️</button>
          ${c.is_default
            ? `<button class="btn btn-outline-danger btn-sm" disabled title="No puedes eliminar la moneda default">🗑️</button>`
            : `<button class="btn btn-outline-danger btn-sm" onclick="deleteCurrency(${c.id})">🗑️</button>`}
        </td>
      </tr>
    `;
  });
}

// ── Crear moneda ─────────────────────────────────────────────────────────────

const currencyForm = document.getElementById("currencyForm");

if (currencyForm) {
  currencyForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const payload = {
      code: document.getElementById("currency_code").value.toUpperCase(),
      name: document.getElementById("currency_name").value,
      symbol: document.getElementById("currency_symbol").value,
      is_default: document.getElementById("currency_is_default").checked,
      is_active: true,
    };

    const response = await fetch("/currencies", {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(payload),
    });

    const data = await response.json();

    if (!response.ok) {
      alert(data.detail || "No se pudo guardar la moneda");
      return;
    }

    currencyForm.reset();
    await loadCurrencies();
  });
}

// ── Editar moneda ────────────────────────────────────────────────────────────

function openEditModal(currencyId) {
  const c = allCurrencies.find((x) => x.id === currencyId);
  if (!c) return;

  document.getElementById("edit_currency_id").value = c.id;
  document.getElementById("edit_currency_name").value = c.name;
  document.getElementById("edit_currency_symbol").value = c.symbol;
  document.getElementById("edit_currency_is_default").checked = c.is_default;
  document.getElementById("edit_currency_is_active").checked = c.is_active;

  const modalEl = document.getElementById("editCurrencyModal");
  editModalInstance = new bootstrap.Modal(modalEl);
  editModalInstance.show();
}

const saveEditBtn = document.getElementById("saveEditCurrencyBtn");

if (saveEditBtn) {
  saveEditBtn.addEventListener("click", async () => {
    const id = document.getElementById("edit_currency_id").value;

    const payload = {
      name: document.getElementById("edit_currency_name").value,
      symbol: document.getElementById("edit_currency_symbol").value,
      is_default: document.getElementById("edit_currency_is_default").checked,
      is_active: document.getElementById("edit_currency_is_active").checked,
    };

    const response = await fetch(`/currencies/${id}`, {
      method: "PUT",
      headers: authHeaders(),
      body: JSON.stringify(payload),
    });

    const data = await response.json();

    if (!response.ok) {
      alert(data.detail || "No se pudo actualizar");
      return;
    }

    if (editModalInstance) editModalInstance.hide();
    await loadCurrencies();
  });
}

// ── Eliminar moneda ───────────────────────────────────────────────────────────

async function deleteCurrency(currencyId) {
  if (!confirm("¿Seguro que deseas eliminar esta moneda?")) return;

  const response = await fetch(`/currencies/${currencyId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });

  if (!response.ok) {
    const data = await response.json();
    alert(data.detail || "No se pudo eliminar");
    return;
  }

  await loadCurrencies();
}

// ── Seed ──────────────────────────────────────────────────────────────────────

async function seedCurrencies() {
  const response = await fetch("/currencies/seed", {
    method: "POST",
    headers: authHeaders(),
  });

  const data = await response.json();

  if (!response.ok) {
    alert(data.detail || "Error al cargar monedas");
    return;
  }

  const msg = data.seeded.length
    ? `Monedas cargadas: ${data.seeded.join(", ")}`
    : "Las monedas ya existían";
  alert(msg);
  await loadCurrencies();
}

// ── Tipo de cambio ────────────────────────────────────────────────────────────

function populateExchangeSelects() {
  const active = allCurrencies.filter((c) => c.is_active);
  ["fromCurrency", "toCurrency"].forEach((selectId) => {
    const select = document.getElementById(selectId);
    select.innerHTML = `<option value="">Selecciona moneda</option>`;
    active.forEach((c) => {
      select.innerHTML += `<option value="${c.code}">${c.code} — ${c.name}</option>`;
    });
  });
}

async function fetchExchangeRate() {
  const from = document.getElementById("fromCurrency").value;
  const to = document.getElementById("toCurrency").value;
  const resultEl = document.getElementById("exchangeResult");

  if (!from || !to) {
    alert("Selecciona ambas monedas");
    return;
  }

  resultEl.className = "alert alert-info mb-0";
  resultEl.textContent = "Consultando...";
  resultEl.classList.remove("d-none");

  const response = await fetch(`/currencies/exchange-rate/${from}/${to}`, {
    headers: authHeaders(),
  });

  const data = await response.json();

  if (!response.ok) {
    resultEl.className = "alert alert-danger mb-0";
    resultEl.textContent = data.detail || "No se pudo obtener el tipo de cambio";
    return;
  }

  const fromCur = allCurrencies.find((c) => c.code === from);
  const toCur = allCurrencies.find((c) => c.code === to);
  const fromSymbol = fromCur?.symbol || from;
  const toSymbol = toCur?.symbol || to;

  resultEl.className = "alert alert-success mb-0";
  resultEl.innerHTML = `
    <strong>1 ${fromSymbol} ${from}</strong> = 
    <strong>${Number(data.rate).toFixed(4)} ${toSymbol} ${to}</strong>
    <br><small class="text-muted">Fecha: ${data.date || "hoy"}</small>
  `;
}

// ── Init ──────────────────────────────────────────────────────────────────────

loadCurrencies();