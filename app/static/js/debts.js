requireAuth();

const debtForm = document.getElementById("debtForm");
const openWhatsappBtn = document.getElementById("openWhatsappBtn");

let whatsappModalInstance = null;
let allDebts = [];
let allCurrencies = [];
let currentFilter = "all";
let paymentModalInstance = null;
let paymentsHistoryModalInstance = null;

// ── Helpers de moneda ────────────────────────────────────────────────────────

function getSymbol(currencyCode) {
  const c = allCurrencies.find((x) => x.code === currencyCode);
  return c ? c.symbol : "";
}

function formatAmount(amount, currencyCode) {
  const symbol = getSymbol(currencyCode) || "";
  return `${symbol} ${Number(amount).toFixed(2)}`;
}

// ── Carga de opciones ────────────────────────────────────────────────────────

async function loadCurrencyOptions() {
  const response = await fetch("/currencies", { headers: authHeaders() });
  if (!response.ok) return;

  allCurrencies = await response.json();

  const select = document.getElementById("currency_id");
  const hint = document.getElementById("defaultCurrencyHint");
  select.innerHTML = "";

  let defaultCurrency = null;

  allCurrencies.forEach((c) => {
    const option = document.createElement("option");
    option.value = c.id;
    option.textContent = `${c.symbol} ${c.code} — ${c.name}`;
    if (c.is_default) {
      option.selected = true;
      defaultCurrency = c;
    }
    select.appendChild(option);
  });

  if (defaultCurrency && hint) {
    hint.textContent = `(default: ${defaultCurrency.code})`;
  }

  // Actualizar símbolo en el input de monto al cambiar moneda
  select.addEventListener("change", () => {
    const selectedId = Number(select.value);
    const selected = allCurrencies.find((c) => c.id === selectedId);
    const prefix = document.getElementById("currencySymbolPrefix");
    if (prefix && selected) prefix.textContent = selected.symbol;
  });

  // Disparar al inicio para mostrar el símbolo correcto
  select.dispatchEvent(new Event("change"));
}

async function loadCustomerOptions() {
  const response = await fetch("/customers", { headers: authHeaders() });
  if (!response.ok) { logout(); return; }
  const customers = await response.json();
  const select = document.getElementById("customer_id");
  select.innerHTML = `<option value="">Selecciona cliente</option>`;
  customers.forEach((c) => {
    select.innerHTML += `<option value="${c.id}">${c.full_name}</option>`;
  });
}

async function loadDebts() {
  const response = await fetch("/debts", { headers: authHeaders() });
  if (!response.ok) { logout(); return; }
  allDebts = await response.json();
  renderDebts();
}

async function loadDebtConceptOptions() {
  const response = await fetch("/debt-concepts", { headers: authHeaders() });
  if (!response.ok) { logout(); return; }
  const concepts = await response.json();
  const select = document.getElementById("concept_id");
  select.innerHTML = `<option value="">Selecciona concepto</option>`;
  concepts.forEach((c) => {
    select.innerHTML += `<option value="${c.id}">${c.name}</option>`;
  });
}

async function loadPaymentMethodOptionsForModal() {
  const response = await fetch("/payment-methods", { headers: authHeaders() });
  if (!response.ok) { logout(); return; }
  const methods = await response.json();
  const select = document.getElementById("modal_payment_method_id");
  if (!select) return;
  select.innerHTML = `<option value="">Selecciona método</option>`;
  methods.forEach((m) => {
    select.innerHTML += `<option value="${m.id}">${m.name}</option>`;
  });
}

// ── Render tabla ─────────────────────────────────────────────────────────────

function renderDebts() {
  const table = document.getElementById("debtsTable");
  table.innerHTML = "";

  let filtered = currentFilter === "all"
    ? allDebts
    : allDebts.filter((d) => d.status === currentFilter);

  if (!filtered.length) {
    table.innerHTML = `
      <tr>
        <td colspan="8" class="text-center text-muted">No hay deudas en este estado</td>
      </tr>`;
    return;
  }

  filtered.forEach((debt) => {
    const sym = debt.currency_symbol || "";
    const code = debt.currency_code || "";

    table.innerHTML += `
      <tr>
        <td>${debt.id}</td>
        <td>${debt.customer_name || debt.customer_id}</td>
        <td>${debt.concept_name || ""}</td>
        <td><span class="badge bg-light text-dark border">${sym} ${code}</span></td>
        <td>${sym} ${Number(debt.total_amount).toFixed(2)}</td>
        <td>${sym} ${Number(debt.pending_amount).toFixed(2)}</td>
        <td>${renderStatusBadge(debt.status)}</td>
        <td>
          <button class="btn btn-success btn-sm me-1" onclick="previewWhatsapp(${debt.id})">📲</button>
          ${
            debt.status === "pagado"
              ? `<button class="btn btn-secondary btn-sm" disabled>💰</button>`
              : `<button class="btn btn-primary btn-sm" onclick="openPaymentModal(${debt.id})">💰</button>`
          }
          <button class="btn btn-dark btn-sm" onclick="openPaymentsHistoryModal(${debt.id})">📄</button>
        </td>
      </tr>
    `;
  });
}

function filterDebts(status) {
  currentFilter = status;
  renderDebts();
}

function renderStatusBadge(status) {
  const colors = {
    pendiente: "secondary",
    parcialmente_pagado: "warning",
    vencido: "danger",
    pagado: "success",
  };
  return `<span class="badge bg-${colors[status] || "secondary"}">${status}</span>`;
}

// ── WhatsApp ─────────────────────────────────────────────────────────────────

async function previewWhatsapp(debtId) {
  const response = await fetch(`/reminders/preview/${debtId}`, { headers: authHeaders() });
  const data = await response.json();
  if (!response.ok) { alert(data.detail || "No se pudo generar el recordatorio"); return; }

  document.getElementById("waDebtId").value = data.debt_id;
  document.getElementById("waPhone").value = data.phone;
  document.getElementById("waMessage").value = data.message;
  document.getElementById("waUrl").value = data.whatsapp_url;

  whatsappModalInstance = new bootstrap.Modal(document.getElementById("whatsappModal"));
  whatsappModalInstance.show();
}

if (openWhatsappBtn) {
  openWhatsappBtn.addEventListener("click", async () => {
    const debtId = document.getElementById("waDebtId").value;
    const whatsappUrl = document.getElementById("waUrl").value;
    if (!debtId || !whatsappUrl) { alert("No se pudo abrir WhatsApp"); return; }

    const saveResponse = await fetch(`/reminders/send/${debtId}`, {
      method: "POST",
      headers: authHeaders(),
    });

    if (!saveResponse.ok) {
      const err = await saveResponse.json();
      alert(err.detail || "No se pudo registrar el reminder");
      return;
    }

    window.open(whatsappUrl, "_blank");
    if (whatsappModalInstance) whatsappModalInstance.hide();
  });
}

// ── Modal de pago ─────────────────────────────────────────────────────────────

function todayISO() {
  return new Date().toISOString().split("T")[0];
}

function openPaymentModal(debtId) {
  const debt = allDebts.find((d) => d.id === debtId);
  if (!debt) { alert("No se encontró la deuda"); return; }

  const sym = debt.currency_symbol || "";

  document.getElementById("paymentDebtId").value = debt.id;
  document.getElementById("paymentDebtInfo").value =
    `#${debt.id} - ${debt.customer_name || debt.customer_id} - ${debt.concept_name || ""} - Pendiente: ${sym} ${Number(debt.pending_amount).toFixed(2)}`;
  document.getElementById("modal_payment_date").value = todayISO();
  document.getElementById("modal_amount").value = "";
  document.getElementById("modal_payment_method_id").value = "";
  document.getElementById("modal_reference").value = "";
  document.getElementById("modal_notes").value = "";

  // Mostrar símbolo correcto en el modal de pago
  const paymentSymbol = document.getElementById("paymentCurrencySymbol");
  if (paymentSymbol) paymentSymbol.textContent = sym || "S/";

  paymentModalInstance = new bootstrap.Modal(document.getElementById("paymentModal"));
  paymentModalInstance.show();
}

const savePaymentBtn = document.getElementById("savePaymentBtn");

if (savePaymentBtn) {
  savePaymentBtn.addEventListener("click", async () => {
    const debtId = document.getElementById("paymentDebtId").value;
    if (!debtId) { alert("No se seleccionó una deuda"); return; }

    const payload = {
      payment_date: document.getElementById("modal_payment_date").value,
      amount: Number(document.getElementById("modal_amount").value),
      payment_method_id: document.getElementById("modal_payment_method_id").value
        ? Number(document.getElementById("modal_payment_method_id").value)
        : null,
      reference: document.getElementById("modal_reference").value || null,
      notes: document.getElementById("modal_notes").value || null,
    };

    const response = await fetch(`/payments/debts/${debtId}`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(payload),
    });

    const data = await response.json();
    if (!response.ok) { alert(data.detail || "No se pudo registrar el pago"); return; }

    if (paymentModalInstance) paymentModalInstance.hide();
    await loadDebts();
    alert("Pago registrado correctamente");
  });
}

// ── Formulario nueva deuda ───────────────────────────────────────────────────

if (debtForm) {
  debtForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const payload = {
      customer_id: Number(document.getElementById("customer_id").value),
      concept_id: Number(document.getElementById("concept_id").value),
      currency_id: Number(document.getElementById("currency_id").value) || null,
      issue_date: document.getElementById("issue_date").value,
      due_date: document.getElementById("due_date").value,
      total_amount: Number(document.getElementById("total_amount").value),
      notes: document.getElementById("notes").value || null,
    };

    const response = await fetch("/debts", {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(payload),
    });

    const data = await response.json();
    if (!response.ok) { alert(data.detail || "No se pudo guardar la deuda"); return; }

    debtForm.reset();
    // Restaurar símbolo del prefix después del reset
    const defaultCur = allCurrencies.find((c) => c.is_default);
    const prefix = document.getElementById("currencySymbolPrefix");
    if (defaultCur && prefix) prefix.textContent = defaultCur.symbol;

    loadDebts();
  });
}

// ── Historial de pagos ────────────────────────────────────────────────────────

async function openPaymentsHistoryModal(debtId) {
  const debt = allDebts.find((d) => d.id === debtId);
  if (!debt) { alert("No se encontró la deuda"); return; }

  const sym = debt.currency_symbol || "";

  document.getElementById("historyDebtInfo").innerHTML = `
    <strong>Deuda #${debt.id}</strong> |
    Cliente: ${debt.customer_name || debt.customer_id} |
    Concepto: ${debt.concept_name || ""} |
    Moneda: <strong>${debt.currency_code || ""}</strong> |
    Total: ${sym} ${Number(debt.total_amount).toFixed(2)} |
    Pendiente: ${sym} ${Number(debt.pending_amount).toFixed(2)} |
    Estado: ${debt.status}
  `;

  const table = document.getElementById("paymentsHistoryTable");
  const totalPaidEl = document.getElementById("historyTotalPaid");
  table.innerHTML = `<tr><td colspan="6" class="text-center text-muted">Cargando...</td></tr>`;
  totalPaidEl.textContent = `${sym} 0.00`;

  const response = await fetch(`/payments/debts/${debtId}`, { headers: authHeaders() });

  if (!response.ok) {
    table.innerHTML = `<tr><td colspan="6" class="text-center text-danger">No se pudo cargar el historial</td></tr>`;
  } else {
    const payments = await response.json();
    if (!payments.length) {
      table.innerHTML = `<tr><td colspan="6" class="text-center text-muted">No hay pagos registrados</td></tr>`;
    } else {
      table.innerHTML = "";
      let totalPaid = 0;
      payments.forEach((p) => {
        totalPaid += Number(p.amount);
        table.innerHTML += `
          <tr>
            <td>${p.id}</td>
            <td>${p.payment_date}</td>
            <td>${sym} ${Number(p.amount).toFixed(2)}</td>
            <td>${p.payment_method_name || ""}</td>
            <td>${p.reference || ""}</td>
            <td>${p.notes || ""}</td>
          </tr>
        `;
      });
      totalPaidEl.textContent = `${sym} ${totalPaid.toFixed(2)}`;
    }
  }

  paymentsHistoryModalInstance = new bootstrap.Modal(document.getElementById("paymentsHistoryModal"));
  paymentsHistoryModalInstance.show();
}

// ── Init ──────────────────────────────────────────────────────────────────────

async function initDebtsPage() {
  await loadCurrencyOptions();
  await loadCustomerOptions();
  await loadDebtConceptOptions();
  await loadPaymentMethodOptionsForModal();
  await loadDebts();
}

initDebtsPage();