requireAuth();

const paymentForm = document.getElementById("paymentForm");
const debtSelect = document.getElementById("debt_id");
const refreshPaymentsBtn = document.getElementById("refreshPaymentsBtn");

function todayISO() {
  return new Date().toISOString().split("T")[0];
}

document.getElementById("payment_date").value = todayISO();

let debtsCache = [];

async function loadDebtOptions() {
  const response = await fetch("/debts", {
    headers: authHeaders()
  });

  if (!response.ok) {
    logout();
    return;
  }

  const debts = await response.json();
  debtsCache = debts;

  debtSelect.innerHTML = `<option value="">Selecciona una deuda</option>`;

  debts.forEach((debt) => {
    debtSelect.innerHTML += `
      <option value="${debt.id}">
        Deuda #${debt.id} - ${debt.customer_name || "Cliente"} - Saldo S/ ${Number(debt.pending_amount).toFixed(2)} - ${debt.status}
      </option>
    `;
  });
}

async function loadAllPayments() {
  const table = document.getElementById("paymentsTable");
  table.innerHTML = "";

  for (const debt of debtsCache) {
    const response = await fetch(`/payments/debts/${debt.id}`, {
      headers: authHeaders()
    });

    if (!response.ok) {
      continue;
    }

    const payments = await response.json();

    payments.forEach((payment) => {
      table.innerHTML += `
        <tr>
          <td>${payment.id}</td>
          <td>${payment.debt_id}</td>
          <td>${payment.customer_name || ""}</td>
          <td>${payment.debt_concept || ""}</td>
          <td>${payment.payment_date}</td>
          <td>S/ ${Number(payment.amount).toFixed(2)}</td>
          <td>${payment.payment_method_name || ""}</td>
          <td>${payment.reference || ""}</td>
        </tr>
      `;
    });
  }

  if (!table.innerHTML.trim()) {
    table.innerHTML = `<tr><td colspan="8" class="text-center text-muted">No hay pagos registrados.</td></tr>`;
  }
}

async function loadPaymentsByDebt(debtId) {
  const table = document.getElementById("debtPaymentsTable");
  const info = document.getElementById("selectedDebtInfo");

  table.innerHTML = "";

  if (!debtId) {
    info.textContent = "Selecciona una deuda para ver su historial.";
    return;
  }

  const debt = debtsCache.find((d) => String(d.id) === String(debtId));
  if (debt) {
    info.innerHTML = `
      <strong>Deuda #${debt.id}</strong> |
      Cliente: ${debt.customer_name || debt.customer_id} |
      Concepto: ${debt.concept_name || ""} |
      Total: S/ ${Number(debt.total_amount).toFixed(2)} |
      Pendiente: S/ ${Number(debt.pending_amount).toFixed(2)} |
      Estado: ${debt.status}
    `;
  }

  const response = await fetch(`/payments/debts/${debtId}`, {
    headers: authHeaders()
  });

  if (!response.ok) {
    table.innerHTML = `<tr><td colspan="5" class="text-center text-danger">No se pudo cargar el historial.</td></tr>`;
    return;
  }

  const payments = await response.json();

  if (!payments.length) {
    table.innerHTML = `<tr><td colspan="5" class="text-center text-muted">No hay pagos para esta deuda.</td></tr>`;
    return;
  }

  payments.forEach((payment) => {
    table.innerHTML += `
      <tr>
        <td>${payment.id}</td>
        <td>${payment.payment_date}</td>
        <td>S/ ${Number(payment.amount).toFixed(2)}</td>
        <td>${payment.payment_method_name || ""}</td>
        <td>${payment.reference || ""}</td>
      </tr>
    `;
  });
}

if (debtSelect) {
  debtSelect.addEventListener("change", async () => {
    await loadPaymentsByDebt(debtSelect.value);
  });
}

if (paymentForm) {
  paymentForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const debtId = debtSelect.value;
    if (!debtId) {
      alert("Selecciona una deuda");
      return;
    }

    const payload = {
      payment_date: document.getElementById("payment_date").value,
      amount: Number(document.getElementById("amount").value),
      payment_method_id: document.getElementById("payment_method_id").value
      ? Number(document.getElementById("payment_method_id").value)
      : null,
      reference: document.getElementById("reference").value || null,
      notes: document.getElementById("notes").value || null
    };

    const response = await fetch(`/payments/debts/${debtId}`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(payload)
    });

    const data = await response.json();

    if (!response.ok) {
      alert(data.detail || "No se pudo registrar el pago");
      return;
    }

    paymentForm.reset();
    document.getElementById("payment_date").value = todayISO();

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

async function loadPaymentMethodOptions() {
  const response = await fetch("/payment-methods", {
    headers: authHeaders()
  });

  if (!response.ok) {
    logout();
    return;
  }

  const methods = await response.json();
  const select = document.getElementById("payment_method_id");
  select.innerHTML = `<option value="">Selecciona método</option>`;

  methods.forEach((method) => {
    select.innerHTML += `<option value="${method.id}">${method.name}</option>`;
  });
}

async function initPaymentsPage() {
  await loadDebtOptions();
  await loadPaymentMethodOptions();
  await loadAllPayments();
}

initPaymentsPage();