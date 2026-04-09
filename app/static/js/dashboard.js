requireAuth();

// ── Helpers ──────────────────────────────────────────────────────────────────

function renderStatusBadge(status) {
  const colors = {
    pendiente:            "secondary",
    parcialmente_pagado:  "warning",
    vencido:              "danger",
    pagado:               "success",
  };
  return `<span class="badge bg-${colors[status] || "secondary"}">${status}</span>`;
}

// ── Dashboard summary ────────────────────────────────────────────────────────

async function loadDashboard() {
  const response = await fetch("/dashboard/summary", { headers: authHeaders() });

  if (!response.ok) { logout(); return; }

  const data = await response.json();

  // Contadores globales (no dependen de moneda)
  document.getElementById("clientesConDeuda").textContent = data.clientes_con_deuda;
  document.getElementById("deudasPendientes").textContent = data.deudas_pendientes;
  document.getElementById("deudasVencidas").textContent   = data.deudas_vencidas;

  // Tarjetas de montos por moneda
  renderCurrencyCards(data.resumen_monedas);
}

function renderCurrencyCards(resumen) {
  const container = document.getElementById("currencyCardsContainer");
  if (!container) return;

  container.innerHTML = "";

  if (!resumen || !resumen.length) {
    container.innerHTML = `<p class="text-muted">Sin datos</p>`;
    return;
  }

  resumen.forEach((cur) => {
    container.innerHTML += `
      <div class="col-md-4 mb-3">
        <div class="card shadow-sm h-100">
          <div class="card-header d-flex justify-content-between align-items-center">
            <strong>${cur.code}</strong>
            <span class="badge bg-light text-dark border">${cur.symbol}</span>
          </div>
          <div class="card-body p-0">
            <table class="table table-sm mb-0">
              <tbody>
                <tr>
                  <td class="text-muted ps-3">Por cobrar</td>
                  <td class="text-end pe-3 fw-semibold text-primary">
                    ${cur.symbol} ${cur.por_cobrar.toFixed(2)}
                  </td>
                </tr>
                <tr>
                  <td class="text-muted ps-3">Vencido</td>
                  <td class="text-end pe-3 fw-semibold text-danger">
                    ${cur.symbol} ${cur.vencido.toFixed(2)}
                  </td>
                </tr>
                <tr>
                  <td class="text-muted ps-3">Cobrado</td>
                  <td class="text-end pe-3 fw-semibold text-success">
                    ${cur.symbol} ${cur.pagado.toFixed(2)}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  });
}

// ── Últimas deudas ────────────────────────────────────────────────────────────

async function loadLatestDebts() {
  const response = await fetch("/dashboard/latest-debts", { headers: authHeaders() });
  if (!response.ok) return;

  const debts = await response.json();
  const table = document.getElementById("latestDebtsTable");
  table.innerHTML = "";

  if (!debts.length) {
    table.innerHTML = `<tr><td colspan="6" class="text-center text-muted">Sin deudas recientes</td></tr>`;
    return;
  }

  debts.forEach((debt) => {
    const sym = debt.currency_symbol || "S/";
    const code = debt.currency_code || "";
    table.innerHTML += `
      <tr>
        <td>${debt.id}</td>
        <td>${debt.customer_name || debt.customer_id}</td>
        <td>${debt.concept_name || ""}</td>
        <td>
          ${sym} ${Number(debt.pending_amount).toFixed(2)}
          <span class="badge bg-light text-dark border ms-1">${code}</span>
        </td>
        <td>${renderStatusBadge(debt.status)}</td>
      </tr>
    `;
  });
}

// ── Init ──────────────────────────────────────────────────────────────────────

loadDashboard();
loadLatestDebts();