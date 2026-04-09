requireAuth();

const paymentForm = document.getElementById("paymentForm");
const debtSelect  = document.getElementById("debt_id");
const refreshPaymentsBtn = document.getElementById("refreshPaymentsBtn");

function todayISO() {
  return new Date().toISOString().split("T")[0];
}

document.getElementById("payment_date").value = todayISO();

let debtsCache = [];

// ── Helpers ───────────────────────────────────────────────────────────────────

function renderStatusBadge(status) {
  const colors = { pendiente: "secondary", parcialmente_pagado: "warning", vencido: "danger", pagado: "success" };
  return `<span class="badge bg-${colors[status] || "secondary"}">${status}</span>`;
}

// ── Carga de opciones ─────────────────────────────────────────────────────────

async function loadDebtOptions() {
  const response = await fetch("/debts", { headers: authHeaders() });
  if (!response.ok) { logout(); return; }

  const debts = await response.json();
  debtsCache  = debts;

  debtSelect.innerHTML = `<option value="">Selecciona una deuda</option>`;

  const activas = debts.filter(d => d.status !== "pagado");
  const pagadas = debts.filter(d => d.status === "pagado");

  if (activas.length) {
    const group = document.createElement("optgroup");
    group.label = "── Pendientes / Vencidas";
    activas.forEach((debt) => {
      const sym  = debt.currency_symbol || "S/";
      const code = debt.currency_code ? ` (${debt.currency_code})` : "";
      const opt  = document.createElement("option");
      opt.value  = debt.id;
      opt.textContent = `#${debt.id} - ${debt.customer_name || "Cliente"} - Saldo ${sym} ${Number(debt.pending_amount).toFixed(2)}${code} - ${debt.status}`;
      group.appendChild(opt);
    });
    debtSelect.appendChild(group);
  }

  if (pagadas.length) {
    const group = document.createElement("optgroup");
    group.label = "── Pagadas";
    pagadas.forEach((debt) => {
      const sym  = debt.currency_symbol || "S/";
      const code = debt.currency_code ? ` (${debt.currency_code})` : "";
      const opt  = document.createElement("option");
      opt.value  = debt.id;
      opt.textContent = `#${debt.id} - ${debt.customer_name || "Cliente"} - Total ${sym} ${Number(debt.total_amount).toFixed(2)}${code} - pagado`;
      group.appendChild(opt);
    });
    debtSelect.appendChild(group);
  }
}

async function loadPaymentMethodOptions() {
  const response = await fetch("/payment-methods", { headers: authHeaders() });
  if (!response.ok) { logout(); return; }
  const methods  = await response.json();
  const select   = document.getElementById("payment_method_id");
  select.innerHTML = `<option value="">Selecciona método</option>`;
  methods.forEach((m) => {
    select.innerHTML += `<option value="${m.id}">${m.name}</option>`;
  });
}

// ── Lógica cross-moneda al seleccionar deuda ──────────────────────────────────

async function onDebtSelected(debtId) {
  await loadPaymentsByDebt(debtId);

  const debt             = debtsCache.find((d) => String(d.id) === String(debtId));
  const debtCurrencyCode = debt?.currency_code || "PEN";
  const debtSymbol       = debt?.currency_symbol || "S/";

  const prefix         = document.getElementById("amountCurrencyPrefix");
  const crossBlock     = document.getElementById("crossCurrencyBlock");
  const currencySelect = document.getElementById("payment_currency");
  const tcInfo         = document.getElementById("tcInfo");

  if (prefix) prefix.textContent = debtSymbol;

  if (debtCurrencyCode !== "PEN" && crossBlock) {
    crossBlock.classList.remove("d-none");

    currencySelect.innerHTML = `
      <option value="${debtCurrencyCode}">${debtCurrencyCode} — misma moneda de la deuda</option>
      <option value="PEN">PEN — Soles</option>
    `;
    currencySelect.value = debtCurrencyCode;
    if (tcInfo) tcInfo.textContent = "";

    currencySelect.onchange = async () => {
      if (currencySelect.value === "PEN") {
        if (prefix) prefix.textContent = "S/";
        await fetchTCInfo(debtCurrencyCode);
      } else {
        if (prefix) prefix.textContent = debtSymbol;
        if (tcInfo) tcInfo.textContent = "";
      }
    };
  } else if (crossBlock) {
    crossBlock.classList.add("d-none");
  }
}

async function fetchTCInfo(currency) {
  const paymentDate = document.getElementById("payment_date").value || todayISO();
  const tcInfo      = document.getElementById("tcInfo");
  if (!tcInfo) return;

  tcInfo.textContent = "Buscando tipo de cambio...";
  tcInfo.className   = "form-text text-muted";

  try {
    const response = await fetch(
      `/exchange-rates/${currency}/date/${paymentDate}`,
      { headers: authHeaders() }
    );

    if (!response.ok) {
      tcInfo.innerHTML = `⚠️ No hay TC registrado para <strong>${currency}</strong> en ${paymentDate}.
        <a href="/exchange-rates-page" target="_blank">Ir al maestro de tipos de cambio →</a>`;
      tcInfo.className = "form-text text-danger";
      return;
    }

    const data = await response.json();
    tcInfo.innerHTML = `
      TC ${data.source} ${currency}/PEN —
      Compra: <strong>S/ ${Number(data.buy_rate).toFixed(4)}</strong> |
      Venta: <strong class="text-success">S/ ${Number(data.sell_rate).toFixed(4)}</strong>
      <span class="badge bg-danger ms-1">${data.source}</span>
      <br><small class="text-muted">Se usará el tipo de cambio <strong>venta</strong>.</small>
    `;
    tcInfo.className = "form-text";
  } catch {
    tcInfo.textContent = "No se pudo consultar el tipo de cambio.";
    tcInfo.className   = "form-text text-danger";
  }
}

// Actualizar TC cuando cambia la fecha de pago
document.getElementById("payment_date").addEventListener("change", async () => {
  const currencySelect = document.getElementById("payment_currency");
  const debtId         = debtSelect?.value;
  if (!debtId || !currencySelect) return;
  const debt = debtsCache.find((d) => String(d.id) === String(debtId));
  if (debt?.currency_code !== "PEN" && currencySelect.value === "PEN") {
    await fetchTCInfo(debt.currency_code);
  }
});

// ── Tabla general de pagos ────────────────────────────────────────────────────

async function loadAllPayments() {
  const table = document.getElementById("paymentsTable");
  table.innerHTML = `<tr><td colspan="10" class="text-center text-muted">Cargando...</td></tr>`;

  const allRows = [];
  for (const debt of debtsCache) {
    const response = await fetch(`/payments/debts/${debt.id}`, { headers: authHeaders() });
    if (!response.ok) continue;
    const payments = await response.json();
    payments.forEach((p) => allRows.push({ payment: p, debt }));
  }

  table.innerHTML = "";
  if (!allRows.length) {
    table.innerHTML = `<tr><td colspan="10" class="text-center text-muted">No hay pagos registrados.</td></tr>`;
    return;
  }

  allRows.sort((a, b) => b.payment.id - a.payment.id);

  allRows.forEach(({ payment, debt }) => {
    const debtSym  = debt.currency_symbol || "S/";
    const debtCode = debt.currency_code   || "";

    const amountCell = payment.exchange_rate
      ? `S/ ${Number(payment.amount_received).toFixed(2)} PEN
         <small class="text-muted d-block">≈ ${debtSym} ${Number(payment.amount).toFixed(2)} ${debtCode} · TC: ${Number(payment.exchange_rate).toFixed(4)}</small>`
      : `${debtSym} ${Number(payment.amount).toFixed(2)} <span class="badge bg-light text-dark border">${debtCode}</span>`;

    table.innerHTML += `
      <tr>
        <td>${payment.id}</td>
        <td>#${payment.debt_id}</td>
        <td>${payment.customer_name || ""}</td>
        <td>${payment.debt_concept || ""}</td>
        <td>${payment.payment_date}</td>
        <td>${amountCell}</td>
        <td>${payment.payment_currency || debtCode}</td>
        <td>${payment.payment_method_name || ""}</td>
        <td>${payment.reference || ""}</td>
        <td>${payment.notes || ""}</td>
      </tr>
    `;
  });
}

// ── Historial por deuda ───────────────────────────────────────────────────────

async function loadPaymentsByDebt(debtId) {
  const table       = document.getElementById("debtPaymentsTable");
  const info        = document.getElementById("selectedDebtInfo");
  const totalPaidEl = document.getElementById("debtTotalPaid");

  table.innerHTML = "";
  if (totalPaidEl) totalPaidEl.innerHTML = "";

  if (!debtId) { info.textContent = "Selecciona una deuda para ver su historial."; return; }

  const debt = debtsCache.find((d) => String(d.id) === String(debtId));
  const sym  = debt ? (debt.currency_symbol || "S/") : "S/";
  const code = debt ? (debt.currency_code   || "")   : "";

  if (debt) {
    info.innerHTML = `
      <strong>Deuda #${debt.id}</strong> |
      Cliente: <strong>${debt.customer_name || debt.customer_id}</strong> |
      Concepto: ${debt.concept_name || ""} |
      Moneda: <span class="badge bg-light text-dark border">${sym} ${code}</span> |
      Total: ${sym} ${Number(debt.total_amount).toFixed(2)} |
      Pendiente: <strong>${sym} ${Number(debt.pending_amount).toFixed(2)}</strong> |
      Estado: ${renderStatusBadge(debt.status)}
    `;
  }

  const response = await fetch(`/payments/debts/${debtId}`, { headers: authHeaders() });
  if (!response.ok) {
    table.innerHTML = `<tr><td colspan="7" class="text-center text-danger">No se pudo cargar el historial.</td></tr>`;
    return;
  }

  const payments = await response.json();
  if (!payments.length) {
    table.innerHTML = `<tr><td colspan="7" class="text-center text-muted">No hay pagos para esta deuda.</td></tr>`;
    return;
  }

  let totalPaid = 0;
  payments.forEach((p) => {
    totalPaid += Number(p.amount);
    const crossInfo = p.exchange_rate
      ? `<br><small class="text-muted">Recibido: S/ ${Number(p.amount_received).toFixed(2)} PEN · TC venta: ${Number(p.exchange_rate).toFixed(4)}</small>`
      : "";

    table.innerHTML += `
      <tr>
        <td>${p.id}</td>
        <td>${p.payment_date}</td>
        <td>${sym} ${Number(p.amount).toFixed(2)} ${crossInfo}</td>
        <td>${p.payment_currency || code}</td>
        <td>${p.payment_method_name || ""}</td>
        <td>${p.reference || ""}</td>
        <td>${p.notes || ""}</td>
      </tr>
    `;
  });

  if (totalPaidEl) {
    totalPaidEl.innerHTML = `<strong>Total pagado:</strong> ${sym} ${totalPaid.toFixed(2)} ${code}`;
  }
}

// ── Submit pago ───────────────────────────────────────────────────────────────

if (paymentForm) {
  paymentForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const debtId = debtSelect.value;
    if (!debtId) { alert("Selecciona una deuda"); return; }

    const debt = debtsCache.find((d) => String(d.id) === String(debtId));
    if (debt?.status === "pagado") { alert("Esta deuda ya está completamente pagada"); return; }

    const currencySelect  = document.getElementById("payment_currency");
    const paymentCurrency = currencySelect?.value || null;

    const payload = {
      payment_date:      document.getElementById("payment_date").value,
      amount:            Number(document.getElementById("amount").value),
      payment_method_id: document.getElementById("payment_method_id").value
        ? Number(document.getElementById("payment_method_id").value) : null,
      reference:         document.getElementById("reference").value || null,
      notes:             document.getElementById("notes").value || null,
      payment_currency:  paymentCurrency,
    };

    const response = await fetch(`/payments/debts/${debtId}`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(payload),
    });

    const data = await response.json();
    if (!response.ok) { alert(data.detail || "No se pudo registrar el pago"); return; }

    paymentForm.reset();
    document.getElementById("payment_date").value = todayISO();
    document.getElementById("crossCurrencyBlock")?.classList.add("d-none");

    await loadDebtOptions();
    await loadAllPayments();
    await loadPaymentsByDebt(debtId);
    alert("Pago registrado correctamente");
  });
}

if (refreshPaymentsBtn) {
  refreshPaymentsBtn.addEventListener("click", async () => {
    await loadDebtOptions();
    await loadAllPayments();
    await loadPaymentsByDebt(debtSelect.value);
  });
}

// ── Evento change del selector de deuda ──────────────────────────────────────

if (debtSelect) {
  debtSelect.addEventListener("change", async () => {
    const debtId = debtSelect.value;
    if (debtId) {
      await onDebtSelected(debtId);
    } else {
      // Limpiar bloque cross-moneda si se deselecciona
      document.getElementById("crossCurrencyBlock")?.classList.add("d-none");
      document.getElementById("amountCurrencyPrefix").textContent = "S/";
      document.getElementById("selectedDebtInfo").textContent =
        "Selecciona una deuda para ver su historial.";
      document.getElementById("debtPaymentsTable").innerHTML = "";
      const totalPaidEl = document.getElementById("debtTotalPaid");
      if (totalPaidEl) totalPaidEl.innerHTML = "";
    }
  });
}

// ── Init ──────────────────────────────────────────────────────────────────────

async function initPaymentsPage() {
  await loadDebtOptions();
  await loadPaymentMethodOptions();
  await loadAllPayments();
}

initPaymentsPage();