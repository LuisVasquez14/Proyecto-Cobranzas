requireAuth();

const debtForm = document.getElementById("debtForm");
const openWhatsappBtn = document.getElementById("openWhatsappBtn");

let whatsappModalInstance = null;
let allDebts = [];
let currentFilter = "all";
let paymentModalInstance = null;
let paymentsHistoryModalInstance = null;

async function loadCustomerOptions() {
  const response = await fetch("/customers", {
    headers: authHeaders()
  });

  if (!response.ok) {
    logout();
    return;
  }

  const customers = await response.json();
  const select = document.getElementById("customer_id");
  select.innerHTML = `<option value="">Selecciona cliente</option>`;

  customers.forEach((customer) => {
    select.innerHTML += `<option value="${customer.id}">${customer.full_name}</option>`;
  });
}

async function loadDebts() {
  const response = await fetch("/debts", {
    headers: authHeaders()
  });

  if (!response.ok) {
    logout();
    return;
  }

  const debts = await response.json();
  allDebts = debts;

  renderDebts();
}

function renderDebts() {
  const table = document.getElementById("debtsTable");
  table.innerHTML = "";

  let filtered = allDebts;

  if (currentFilter !== "all") {
    filtered = allDebts.filter(d => d.status === currentFilter);
  }

  if (!filtered.length) {
    table.innerHTML = `
      <tr>
        <td colspan="7" class="text-center text-muted">
          No hay deudas en este estado
        </td>
      </tr>
    `;
    return;
  }

  filtered.forEach((debt) => {
    table.innerHTML += `
      <tr>
        <td>${debt.id}</td>
        <td>${debt.customer_name || debt.customer_id}</td>
        <td>${debt.concept_name || ""}</td>
        <td>S/ ${Number(debt.total_amount).toFixed(2)}</td>
        <td>S/ ${Number(debt.pending_amount).toFixed(2)}</td>
        <td>${renderStatusBadge(debt.status)}</td>
        <td>
            <button class="btn btn-success btn-sm me-1" onclick="previewWhatsapp(${debt.id})">
                📲
            </button>
            ${
                debt.status === "pagado"
                ? `<button class="btn btn-secondary btn-sm" disabled>💰</button>`
                : `<button class="btn btn-primary btn-sm" onclick="openPaymentModal(${debt.id})">💰</button>`
            }
              <button class="btn btn-dark btn-sm" onclick="openPaymentsHistoryModal(${debt.id})">
                📄
              </button>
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
  let color = "secondary";

  if (status === "pendiente") color = "secondary";
  if (status === "parcialmente_pagado") color = "warning";
  if (status === "vencido") color = "danger";
  if (status === "pagado") color = "success";

  return `<span class="badge bg-${color}">${status}</span>`;
}

async function previewWhatsapp(debtId) {
  const response = await fetch(`/reminders/preview/${debtId}`, {
    headers: authHeaders()
  });

  const data = await response.json();

  if (!response.ok) {
    alert(data.detail || "No se pudo generar el recordatorio");
    return;
  }

  document.getElementById("waDebtId").value = data.debt_id;
  document.getElementById("waPhone").value = data.phone;
  document.getElementById("waMessage").value = data.message;
  document.getElementById("waUrl").value = data.whatsapp_url;

  const modalElement = document.getElementById("whatsappModal");
  whatsappModalInstance = new bootstrap.Modal(modalElement);
  whatsappModalInstance.show();
}

if (openWhatsappBtn) {
  openWhatsappBtn.addEventListener("click", async () => {
    const debtId = document.getElementById("waDebtId").value;
    const whatsappUrl = document.getElementById("waUrl").value;

    if (!debtId || !whatsappUrl) {
      alert("No se pudo abrir WhatsApp");
      return;
    }

    const saveResponse = await fetch(`/reminders/send/${debtId}`, {
      method: "POST",
      headers: authHeaders()
    });

    if (!saveResponse.ok) {
      const errorData = await saveResponse.json();
      alert(errorData.detail || "No se pudo registrar el reminder");
      return;
    }

    window.open(whatsappUrl, "_blank");

    if (whatsappModalInstance) {
      whatsappModalInstance.hide();
    }
  });
}

function todayISO() {
  return new Date().toISOString().split("T")[0];
}

function openPaymentModal(debtId) {
  const debt = allDebts.find((d) => d.id === debtId);

  if (!debt) {
    alert("No se encontró la deuda");
    return;
  }

  document.getElementById("paymentDebtId").value = debt.id;
  document.getElementById("paymentDebtInfo").value =
    `#${debt.id} - ${debt.customer_name || debt.customer_id} - ${debt.concept_name || ""} - Pendiente: S/ ${Number(debt.pending_amount).toFixed(2)}`

  document.getElementById("modal_payment_date").value = todayISO();
  document.getElementById("modal_amount").value = "";
  document.getElementById("modal_payment_method_id").value = "";
  document.getElementById("modal_reference").value = "";
  document.getElementById("modal_notes").value = "";

  const modalElement = document.getElementById("paymentModal");
  paymentModalInstance = new bootstrap.Modal(modalElement);
  paymentModalInstance.show();
}

const savePaymentBtn = document.getElementById("savePaymentBtn");

if (savePaymentBtn) {
  savePaymentBtn.addEventListener("click", async () => {
    const debtId = document.getElementById("paymentDebtId").value;

    if (!debtId) {
      alert("No se seleccionó una deuda");
      return;
    }

    const payload = {
      payment_date: document.getElementById("modal_payment_date").value,
      amount: Number(document.getElementById("modal_amount").value),
      payment_method_id: document.getElementById("modal_payment_method_id").value
      ? Number(document.getElementById("modal_payment_method_id").value)
      : null,
      reference: document.getElementById("modal_reference").value || null,
      notes: document.getElementById("modal_notes").value || null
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

    if (paymentModalInstance) {
      paymentModalInstance.hide();
    }

    await loadDebts();
    alert("Pago registrado correctamente");
  });
}

if (debtForm) {
  debtForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const payload = {
      customer_id: Number(document.getElementById("customer_id").value),
      concept_id: Number(document.getElementById("concept_id").value),
      issue_date: document.getElementById("issue_date").value,
      due_date: document.getElementById("due_date").value,
      total_amount: Number(document.getElementById("total_amount").value),
      notes: document.getElementById("notes").value || null
    };

    const response = await fetch("/debts", {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(payload)
    });

    const data = await response.json();

    if (!response.ok) {
      alert(data.detail || "No se pudo guardar la deuda");
      return;
    }

    debtForm.reset();
    loadDebts();
  });
}

async function openPaymentsHistoryModal(debtId) {
  const debt = allDebts.find((d) => d.id === debtId);

  if (!debt) {
    alert("No se encontró la deuda");
    return;
  }

  const info = document.getElementById("historyDebtInfo");
  const table = document.getElementById("paymentsHistoryTable");
  const totalPaidEl = document.getElementById("historyTotalPaid");

  info.innerHTML = `
    <strong>Deuda #${debt.id}</strong> |
    Cliente: ${debt.customer_name || debt.customer_id} |
    Concepto: ${debt.concept_name || ""} |
    Total: S/ ${Number(debt.total_amount).toFixed(2)} |
    Pendiente: S/ ${Number(debt.pending_amount).toFixed(2)} |
    Estado: ${debt.status}
  `;

  table.innerHTML = `<tr><td colspan="6" class="text-center text-muted">Cargando...</td></tr>`;
  totalPaidEl.textContent = "S/ 0.00";

  const response = await fetch(`/payments/debts/${debtId}`, {
    headers: authHeaders()
  });

  if (!response.ok) {
    table.innerHTML = `<tr><td colspan="6" class="text-center text-danger">No se pudo cargar el historial</td></tr>`;
  } else {
    const payments = await response.json();

    if (!payments.length) {
      table.innerHTML = `<tr><td colspan="6" class="text-center text-muted">No hay pagos registrados para esta deuda</td></tr>`;
    } else {
      table.innerHTML = "";
      let totalPaid = 0;

      payments.forEach((payment) => {
        totalPaid += Number(payment.amount);

        table.innerHTML += `
          <tr>
            <td>${payment.id}</td>
            <td>${payment.payment_date}</td>
            <td>S/ ${Number(payment.amount).toFixed(2)}</td>
            <td>${payment.payment_method_name || ""}</td>
            <td>${payment.reference || ""}</td>
            <td>${payment.notes || ""}</td>
          </tr>
        `;
      });

      totalPaidEl.textContent = `S/ ${totalPaid.toFixed(2)}`;
    }
  }

  const modalElement = document.getElementById("paymentsHistoryModal");
  paymentsHistoryModalInstance = new bootstrap.Modal(modalElement);
  paymentsHistoryModalInstance.show();
}

async function loadDebtConceptOptions() {
  const response = await fetch("/debt-concepts", {
    headers: authHeaders()
  });

  if (!response.ok) {
    logout();
    return;
  }

  const concepts = await response.json();
  const select = document.getElementById("concept_id");
  select.innerHTML = `<option value="">Selecciona concepto</option>`;

  concepts.forEach((concept) => {
    select.innerHTML += `<option value="${concept.id}">${concept.name}</option>`;
  });
}

async function loadPaymentMethodOptionsForModal() {
  const response = await fetch("/payment-methods", {
    headers: authHeaders()
  });

  if (!response.ok) {
    logout();
    return;
  }

  const methods = await response.json();
  const select = document.getElementById("modal_payment_method_id");

  if (!select) return;

  select.innerHTML = `<option value="">Selecciona método</option>`;

  methods.forEach((method) => {
    select.innerHTML += `<option value="${method.id}">${method.name}</option>`;
  });
}

async function initDebtsPage() {
  await loadCustomerOptions();
  await loadDebtConceptOptions();
  await loadPaymentMethodOptionsForModal();
  await loadDebts();
}

initDebtsPage();