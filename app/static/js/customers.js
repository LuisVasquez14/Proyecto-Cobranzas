requireAuth();

const customerForm    = document.getElementById("customerForm");
const saveCustomerBtn = document.getElementById("saveCustomerBtn");
const cancelEditBtn   = document.getElementById("cancelEditBtn");
const customersTable  = document.getElementById("customersTable");

let editingCustomerId  = null;
let customerIdToDelete = null;

// ── Toast ─────────────────────────────────────────────────────────────────────

function showToast(message, type = "success") {
  const toastEl   = document.getElementById("appToast");
  const toastBody = document.getElementById("appToastBody");
  toastBody.textContent = message;
  toastEl.classList.remove("text-bg-success","text-bg-danger","text-bg-warning","text-bg-dark");
  toastEl.classList.add(
    type === "success" ? "text-bg-success" :
    type === "error"   ? "text-bg-danger"  :
    type === "warning" ? "text-bg-warning" : "text-bg-dark"
  );
  new bootstrap.Toast(toastEl, { delay: 2500 }).show();
}

// ── Badges SUNAT ──────────────────────────────────────────────────────────────

function renderSunatBadges(c) {
  const badges = [];
  if (c.sunat_estado === "ACTIVO")
    badges.push(`<span class="badge bg-success">ACTIVO</span>`);
  else if (c.sunat_estado)
    badges.push(`<span class="badge bg-secondary">${c.sunat_estado}</span>`);

  if (c.sunat_condicion === "HABIDO")
    badges.push(`<span class="badge bg-primary">HABIDO</span>`);
  else if (c.sunat_condicion)
    badges.push(`<span class="badge bg-warning text-dark">${c.sunat_condicion}</span>`);

  if (c.sunat_agente_retencion)
    badges.push(`<span class="badge bg-danger" title="Agente de Retención">Ret.</span>`);
  if (c.sunat_agente_percepcion)
    badges.push(`<span class="badge bg-danger" title="Agente de Percepción">Perc.</span>`);
  if (c.sunat_buen_contribuyente)
    badges.push(`<span class="badge bg-info text-dark" title="Buen Contribuyente">⭐</span>`);

  return badges.join(" ");
}

// ── Carga de tipos de documento ───────────────────────────────────────────────

async function loadDocumentTypes() {
  const response = await fetch("/catalogs/document-types", { headers: authHeaders() });
  if (!response.ok) return;
  const items  = await response.json();
  const select = document.getElementById("document_type");
  select.innerHTML = `<option value="">Selecciona tipo doc</option>`;
  items.forEach(item => {
    select.innerHTML += `<option value="${item.code}">${item.name}</option>`;
  });
}

// ── Carga de clientes ─────────────────────────────────────────────────────────

async function loadCustomers() {
  const response = await fetch("/customers", { headers: authHeaders() });
  if (!response.ok) { logout(); return; }
  const customers = await response.json();
  customersTable.innerHTML = "";

  customers.forEach(c => {
    const location = [c.district_name, c.province_name, c.department_name]
      .filter(Boolean).join(", ");

    customersTable.innerHTML += `
      <tr>
        <td>${c.id}</td>
        <td>
          <div>${c.full_name || ""}</div>
          ${c.business_name ? `<small class="text-muted">${c.business_name}</small>` : ""}
        </td>
        <td>${c.document_type_name || c.document_type || ""}</td>
        <td>${c.document_number || ""}</td>
        <td>${c.phone || ""}</td>
        <td>${c.email || ""}</td>
        <td>${location || ""}</td>
        <td>${renderSunatBadges(c)}</td>
        <td class="text-end">
          <button class="btn btn-sm btn-outline-primary me-1" onclick="editCustomer(${c.id})">Editar</button>
          <button class="btn btn-sm btn-outline-danger" onclick="openDeleteCustomerModal(${c.id})">Eliminar</button>
        </td>
      </tr>
    `;
  });
}

// ── Consulta SUNAT ────────────────────────────────────────────────────────────

async function consultarSunat() {
  const docType   = document.getElementById("document_type").value;
  const docNumber = document.getElementById("document_number").value.trim();
  const btn       = document.getElementById("consultarSunatBtn");
  const badge     = document.getElementById("sunatBadge");

  if (!docNumber) { showToast("Ingresa el número de documento", "warning"); return; }

  const isDNI = docType === "1" || docType === "DNI";
  const isRUC = docType === "6" || docType === "RUC";
  if (!isDNI && !isRUC) { showToast("Consulta disponible solo para DNI y RUC", "warning"); return; }

  btn.disabled   = true;
  btn.innerHTML  = `<span class="spinner-border spinner-border-sm"></span>`;
  if (badge) { badge.textContent = ""; badge.className = "badge"; }

  try {
    const endpoint = isDNI ? `/sunat/dni/${docNumber}` : `/sunat/ruc/${docNumber}`;
    const response = await fetch(endpoint, { headers: authHeaders() });
    const data     = await response.json();

    if (!response.ok) {
      showToast(data.detail || "No se encontró el documento", "error");
      if (badge) { badge.textContent = "No encontrado"; badge.className = "badge bg-danger"; }
      return;
    }

    // ── Autocompletar campos ─────────────────────────────────────────────────
    if (isDNI) {
      document.getElementById("full_name").value = data.full_name || "";
    }

    if (isRUC) {
      document.getElementById("full_name").value     = data.razon_social || "";
      document.getElementById("business_name").value  = data.razon_social || "";
      document.getElementById("address").value        = data.direccion    || "";

      // Campos SUNAT ocultos
      document.getElementById("sunat_estado").value             = data.estado    || "";
      document.getElementById("sunat_condicion").value          = data.condicion || "";
      document.getElementById("sunat_agente_retencion").value   = data.agente_de_retencion   ? "true" : "false";
      document.getElementById("sunat_agente_percepcion").value  = data.agente_de_percepcion  ? "true" : "false";
      document.getElementById("sunat_buen_contribuyente").value = data.buen_contribuyente     ? "true" : "false";
      document.getElementById("sunat_ubigeo").value             = data.ubigeo || "";

      // Autocompletar ubicación si se resolvió el district_id
      if (data.department_id && data.province_id && data.district_id) {
        await preloadLocation(data.department_id, data.province_id, data.district_id);
      }

      // Mostrar info SUNAT debajo del botón
      const infoEl = document.getElementById("sunatInfoBlock");
      if (infoEl) {
        const badges = [];
        if (data.estado)    badges.push(`<span class="badge ${data.estado === 'ACTIVO' ? 'bg-success' : 'bg-secondary'}">${data.estado}</span>`);
        if (data.condicion) badges.push(`<span class="badge ${data.condicion === 'HABIDO' ? 'bg-primary' : 'bg-warning text-dark'}">${data.condicion}</span>`);
        if (data.agente_de_retencion)   badges.push(`<span class="badge bg-danger">Agente Retención</span>`);
        if (data.agente_de_percepcion)  badges.push(`<span class="badge bg-danger">Agente Percepción</span>`);
        if (data.buen_contribuyente)    badges.push(`<span class="badge bg-info text-dark">⭐ Buen Contribuyente</span>`);

        infoEl.innerHTML = badges.length
          ? `<div class="mt-1 d-flex flex-wrap gap-1">${badges.join("")}</div>`
          : "";
      }
    }

    if (badge) { badge.textContent = "✓ Datos cargados"; badge.className = "badge bg-success"; }
    showToast("Datos autocargados desde SUNAT", "success");

  } catch (err) {
    showToast("Error al consultar SUNAT", "error");
  } finally {
    btn.disabled  = false;
    btn.innerHTML = `🔍 Consultar SUNAT`;
  }
}

// ── Comportamiento del campo documento ───────────────────────────────────────

function setupDocumentNumberBehavior() {
  const docTypeSelect  = document.getElementById("document_type");
  const docNumberInput = document.getElementById("document_number");
  const consultarBtn   = document.getElementById("consultarSunatBtn");
  const sunatBadge     = document.getElementById("sunatBadge");
  const sunatInfoBlock = document.getElementById("sunatInfoBlock");

  if (!docTypeSelect || !docNumberInput) return;

  const updateBtn = (type) => {
    if (!consultarBtn) return;
    const show = ["1","DNI","6","RUC"].includes(type);
    consultarBtn.style.display = show ? "inline-block" : "none";
    if (sunatBadge) { sunatBadge.textContent = ""; sunatBadge.className = "badge"; }
    if (sunatInfoBlock) sunatInfoBlock.innerHTML = "";
  };

  docTypeSelect.addEventListener("change", () => {
    const type = docTypeSelect.value;
    docNumberInput.value = "";
    if (type === "1" || type === "DNI") {
      docNumberInput.placeholder = "DNI (8 dígitos)"; docNumberInput.maxLength = 8;
    } else if (type === "6" || type === "RUC") {
      docNumberInput.placeholder = "RUC (11 dígitos)"; docNumberInput.maxLength = 11;
    } else {
      docNumberInput.placeholder = "N° documento"; docNumberInput.removeAttribute("maxLength");
    }
    updateBtn(type);
  });

  updateBtn(docTypeSelect.value);
}

// ── Validación local ──────────────────────────────────────────────────────────

function validateDocument(documentType, documentNumber) {
  if (!documentType || !documentNumber) return { valid: true, message: "" };
  const type   = String(documentType).trim();
  const number = String(documentNumber).trim();
  if ((type === "1" || type === "DNI") && !/^\d{8}$/.test(number))
    return { valid: false, message: "El DNI debe tener exactamente 8 dígitos" };
  if ((type === "6" || type === "RUC") && !/^\d{11}$/.test(number))
    return { valid: false, message: "El RUC debe tener exactamente 11 dígitos" };
  return { valid: true, message: "" };
}

// ── Reset formulario ──────────────────────────────────────────────────────────

function resetCustomerForm() {
  editingCustomerId = null;
  customerForm.reset();
  saveCustomerBtn.textContent = "Guardar cliente";
  cancelEditBtn.classList.add("d-none");
  const docNumber = document.getElementById("document_number");
  docNumber.placeholder = "N° documento"; docNumber.removeAttribute("maxLength");
  const badge = document.getElementById("sunatBadge");
  if (badge) { badge.textContent = ""; badge.className = "badge"; }
  const btn = document.getElementById("consultarSunatBtn");
  if (btn) btn.style.display = "none";
  const info = document.getElementById("sunatInfoBlock");
  if (info) info.innerHTML = "";
  // Limpiar campos ocultos
  ["sunat_estado","sunat_condicion","sunat_agente_retencion",
   "sunat_agente_percepcion","sunat_buen_contribuyente","sunat_ubigeo"]
    .forEach(id => { const el = document.getElementById(id); if (el) el.value = ""; });
}

function cancelEditCustomer() {
  resetCustomerForm();
  showToast("Edición cancelada", "warning");
}

// ── Editar cliente ────────────────────────────────────────────────────────────

async function editCustomer(customerId) {
  const response = await fetch(`/customers/${customerId}`, { headers: authHeaders() });
  const data     = await response.json();
  if (!response.ok) { showToast(data.detail || "No se pudo cargar el cliente", "error"); return; }

  editingCustomerId = data.id;
  document.getElementById("full_name").value      = data.full_name      || "";
  document.getElementById("business_name").value  = data.business_name  || "";
  document.getElementById("document_type").value  = data.document_type  || "";
  document.getElementById("document_type").dispatchEvent(new Event("change"));
  document.getElementById("document_number").value = data.document_number || "";
  document.getElementById("phone").value           = data.phone          || "";
  document.getElementById("email").value           = data.email          || "";
  document.getElementById("address").value         = data.address        || "";
  document.getElementById("notes").value           = data.notes          || "";

  // Campos SUNAT ocultos
  document.getElementById("sunat_estado").value             = data.sunat_estado              || "";
  document.getElementById("sunat_condicion").value          = data.sunat_condicion           || "";
  document.getElementById("sunat_agente_retencion").value   = data.sunat_agente_retencion   != null ? String(data.sunat_agente_retencion)   : "";
  document.getElementById("sunat_agente_percepcion").value  = data.sunat_agente_percepcion  != null ? String(data.sunat_agente_percepcion)  : "";
  document.getElementById("sunat_buen_contribuyente").value = data.sunat_buen_contribuyente != null ? String(data.sunat_buen_contribuyente) : "";
  document.getElementById("sunat_ubigeo").value             = data.ubigeo || "";

  await preloadLocation(data.department_id, data.province_id, data.district_id);

  saveCustomerBtn.textContent = "Actualizar cliente";
  cancelEditBtn.classList.remove("d-none");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// ── Eliminar ──────────────────────────────────────────────────────────────────

function openDeleteCustomerModal(customerId) {
  customerIdToDelete = customerId;
  new bootstrap.Modal(document.getElementById("deleteCustomerModal")).show();
}

async function confirmDeleteCustomer() {
  if (!customerIdToDelete) return;
  const response = await fetch(`/customers/${customerIdToDelete}`, {
    method: "DELETE", headers: authHeaders(),
  });
  bootstrap.Modal.getInstance(document.getElementById("deleteCustomerModal"))?.hide();
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    showToast(data.detail || "No se pudo eliminar el cliente", "error");
    return;
  }
  if (editingCustomerId === customerIdToDelete) resetCustomerForm();
  customerIdToDelete = null;
  await loadCustomers();
  showToast("Cliente eliminado correctamente", "success");
}

// ── Submit formulario ─────────────────────────────────────────────────────────

if (customerForm) {
  customerForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const documentType   = document.getElementById("document_type").value   || null;
    const documentNumber = document.getElementById("document_number").value || null;
    const validation     = validateDocument(documentType, documentNumber);
    if (!validation.valid) { showToast(validation.message, "error"); return; }

    const getBool = (id) => {
      const val = document.getElementById(id)?.value;
      if (val === "true")  return true;
      if (val === "false") return false;
      return null;
    };

    const payload = {
      full_name:       document.getElementById("full_name").value,
      business_name:   document.getElementById("business_name").value  || null,
      document_type:   documentType,
      document_number: documentNumber,
      phone:           document.getElementById("phone").value           || null,
      email:           document.getElementById("email").value           || null,
      address:         document.getElementById("address").value         || null,
      notes:           document.getElementById("notes").value           || null,
      ubigeo:          document.getElementById("sunat_ubigeo").value    || null,
      district_id:     document.getElementById("district_id").value
        ? parseInt(document.getElementById("district_id").value) : null,
      sunat_estado:             document.getElementById("sunat_estado").value    || null,
      sunat_condicion:          document.getElementById("sunat_condicion").value || null,
      sunat_agente_retencion:   getBool("sunat_agente_retencion"),
      sunat_agente_percepcion:  getBool("sunat_agente_percepcion"),
      sunat_buen_contribuyente: getBool("sunat_buen_contribuyente"),
    };

    const isEditing = editingCustomerId !== null;
    const response  = await fetch(
      isEditing ? `/customers/${editingCustomerId}` : `/customers`,
      { method: isEditing ? "PUT" : "POST", headers: authHeaders(), body: JSON.stringify(payload) }
    );

    const data = await response.json();
    if (!response.ok) { showToast(data.detail || "No se pudo guardar el cliente", "error"); return; }

    resetCustomerForm();
    await loadCustomers();
    showToast(isEditing ? "Cliente actualizado" : "Cliente creado", "success");
  });
}

document.getElementById("confirmDeleteCustomerBtn").addEventListener("click", confirmDeleteCustomer);

// ── Ubicación ─────────────────────────────────────────────────────────────────

async function loadDepartments() {
  const data   = await (await fetch("/locations/departments")).json();
  const select = document.getElementById("department_id");
  select.innerHTML = '<option value="">Seleccione</option>';
  data.forEach(item => { select.innerHTML += `<option value="${item.id}">${item.name}</option>`; });
}

async function loadProvinces(departmentId) {
  const ps = document.getElementById("province_id");
  const ds = document.getElementById("district_id");
  ps.innerHTML = '<option value="">Seleccione</option>';
  ds.innerHTML = '<option value="">Seleccione</option>';
  if (!departmentId) return;
  const data = await (await fetch(`/locations/provinces/${departmentId}`)).json();
  data.forEach(item => { ps.innerHTML += `<option value="${item.id}">${item.name}</option>`; });
}

async function loadDistricts(provinceId) {
  const ds = document.getElementById("district_id");
  ds.innerHTML = '<option value="">Seleccione</option>';
  if (!provinceId) return;
  const data = await (await fetch(`/locations/districts/${provinceId}`)).json();
  data.forEach(item => { ds.innerHTML += `<option value="${item.id}">${item.name}</option>`; });
}

document.getElementById("department_id").addEventListener("change", function() { loadProvinces(this.value); });
document.getElementById("province_id").addEventListener("change",   function() { loadDistricts(this.value); });

async function preloadLocation(departmentId, provinceId, districtId) {
  if (!departmentId) return;
  await loadDepartments();
  document.getElementById("department_id").value = departmentId;
  if (provinceId) {
    await loadProvinces(departmentId);
    document.getElementById("province_id").value = provinceId;
  }
  if (districtId) {
    await loadDistricts(provinceId);
    document.getElementById("district_id").value = districtId;
  }
}

// ── Init ──────────────────────────────────────────────────────────────────────

async function initCustomersPage() {
  await loadDocumentTypes();
  setupDocumentNumberBehavior();
  await loadCustomers();
  await loadDepartments();
}

initCustomersPage();