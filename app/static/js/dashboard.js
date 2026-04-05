requireAuth();

async function loadDashboard() {
  const response = await fetch("/dashboard/summary", {
    headers: authHeaders()
  });

  if (!response.ok) {
    logout();
    return;
  }

  const data = await response.json();

  document.getElementById("totalPorCobrar").textContent = `S/ ${data.total_por_cobrar.toFixed(2)}`;
  document.getElementById("totalVencido").textContent = `S/ ${data.total_vencido.toFixed(2)}`;
  document.getElementById("totalPagado").textContent = `S/ ${data.total_pagado.toFixed(2)}`;
  document.getElementById("clientesConDeuda").textContent = data.clientes_con_deuda;
  document.getElementById("deudasPendientes").textContent = data.deudas_pendientes;
  document.getElementById("deudasVencidas").textContent = data.deudas_vencidas;
}

async function loadLatestDebts() {
  const response = await fetch("/dashboard/latest-debts", {
    headers: authHeaders()
  });

  if (!response.ok) return;

  const debts = await response.json();
  const table = document.getElementById("latestDebtsTable");
  table.innerHTML = "";

  debts.forEach((debt) => {
    table.innerHTML += `
      <tr>
        <td>${debt.id}</td>
        <td>${debt.customer_id}</td>
        <td>${debt.concept_name}</td>
        <td>S/ ${Number(debt.pending_amount).toFixed(2)}</td>
        <td>${debt.status}</td>
      </tr>
    `;
  });
}

loadDashboard();
loadLatestDebts();