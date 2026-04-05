requireAuth();

const customerForm = document.getElementById("customerForm");
const saveCustomerBtn = document.getElementById("saveCustomerBtn");
const cancelEditBtn = document.getElementById("cancelEditBtn");
const customersTable = document.getElementById("customersTable");

let editingCustomerId = null;
let customerIdToDelete = null;

function showToast(message, type = "success") {
  const toastEl = document.getElementById("appToast");
  const toastBody = document.getElementById("appToastBody");

  toastBody.textContent = message;

  toastEl.classList.remove("text-bg-success", "text-bg-danger", "text-bg-warning", "text-bg-dark");

  if (type === "success") {
    toastEl.classList.add("text-bg-success");
  } else if (type === "error") {
    toastEl.classList.add("text-bg-danger");
  } else if (type === "warning") {
    toastEl.classList.add("text-bg-warning");
  } else {
    toastEl.classList.add("text-bg-dark");
  }

  const toast = new bootstrap.Toast(toastEl, {
    delay: 2500
  });

  toast.show();
}

async function loadDocumentTypes() {
  const response = await fetch("/catalogs/document-types", {
    headers: authHeaders()
  });

  if (!response.ok) return;

  const items = await response.json();
  const select = document.getElementById("document_type");
  select.innerHTML = `<option value="">Selecciona tipo doc</option>`;

  items.forEach((item) => {
    select.innerHTML += `<option value="${item.code}">${item.name}</option>`;
  });
}

async function loadCustomers() {
  const response = await fetch("/customers", {
    headers: authHeaders()
  });

  if (!response.ok) {
    logout();
    return;
  }

  const customers = await response.json();
  customersTable.innerHTML = "";

  customers.forEach((customer) => {
    customersTable.innerHTML += `
      <tr>
        <td>${customer.id}</td>
        <td>${customer.full_name || ""}</td>
        <td>${customer.document_type_name || customer.document_type || ""}</td>
        <td>${customer.document_number || ""}</td>
        <td>${customer.phone || ""}</td>
        <td>${customer.email || ""}</td>
        <td class="text-end">
          <button class="btn btn-sm btn-outline-primary me-2" onclick="editCustomer(${customer.id})">
            Editar
          </button>
          <button class="btn btn-sm btn-outline-danger" onclick="openDeleteCustomerModal(${customer.id})">
            Eliminar
          </button>
        </td>
      </tr>
    `;
  });
}

function validateDocument(documentType, documentNumber) {
  if (!documentType || !documentNumber) {
    return { valid: true, message: "" };
  }

  const type = String(documentType).trim().toUpperCase();
  const number = String(documentNumber).trim();

  if (type === "DNI" && !/^\d{8}$/.test(number)) {
    return { valid: false, message: "El DNI debe tener exactamente 8 dígitos" };
  }

  if (type === "RUC" && !/^\d{11}$/.test(number)) {
    return { valid: false, message: "El RUC debe tener exactamente 11 dígitos" };
  }

  return { valid: true, message: "" };
}

function setupDocumentNumberBehavior() {
  const documentTypeSelect = document.getElementById("document_type");
  const documentNumberInput = document.getElementById("document_number");

  if (!documentTypeSelect || !documentNumberInput) return;

  documentTypeSelect.addEventListener("change", () => {
    const type = documentTypeSelect.value;

    documentNumberInput.value = "";

    if (type === "DNI") {
      documentNumberInput.placeholder = "DNI (8 dígitos)";
      documentNumberInput.maxLength = 8;
    } else if (type === "RUC") {
      documentNumberInput.placeholder = "RUC (11 dígitos)";
      documentNumberInput.maxLength = 11;
    } else {
      documentNumberInput.placeholder = "N° documento";
      documentNumberInput.removeAttribute("maxLength");
    }
  });
}

function resetCustomerForm() {
  editingCustomerId = null;
  customerForm.reset();
  saveCustomerBtn.textContent = "Guardar cliente";
  cancelEditBtn.classList.add("d-none");

  const documentNumberInput = document.getElementById("document_number");
  documentNumberInput.placeholder = "N° documento";
  documentNumberInput.removeAttribute("maxLength");
}

function cancelEditCustomer() {
  resetCustomerForm();
  showToast("Edición cancelada", "warning");
}

async function editCustomer(customerId) {
  const response = await fetch(`/customers/${customerId}`, {
    headers: authHeaders()
  });

  const data = await response.json();

  if (!response.ok) {
    showToast(data.detail || "No se pudo cargar el cliente", "error");
    return;
  }

  editingCustomerId = data.id;

  document.getElementById("full_name").value = data.full_name || "";
  document.getElementById("business_name").value = data.business_name || "";
  document.getElementById("document_type").value = data.document_type || "";

  const event = new Event("change");
  document.getElementById("document_type").dispatchEvent(event);

  document.getElementById("document_number").value = data.document_number || "";
  document.getElementById("phone").value = data.phone || "";
  document.getElementById("email").value = data.email || "";
  document.getElementById("address").value = data.address || "";
  document.getElementById("notes").value = data.notes || "";

  // 👇 ESTO ES LO QUE TE FALTABA
  await preloadLocation(
    data.department_id,
    data.province_id,
    data.district_id
  );

  saveCustomerBtn.textContent = "Actualizar cliente";
  cancelEditBtn.classList.remove("d-none");

  window.scrollTo({ top: 0, behavior: "smooth" });
}

function openDeleteCustomerModal(customerId) {
  customerIdToDelete = customerId;
  const modal = new bootstrap.Modal(document.getElementById("deleteCustomerModal"));
  modal.show();
}

async function confirmDeleteCustomer() {
  if (!customerIdToDelete) return;

  const response = await fetch(`/customers/${customerIdToDelete}`, {
    method: "DELETE",
    headers: authHeaders()
  });

  const modalEl = document.getElementById("deleteCustomerModal");
  const modalInstance = bootstrap.Modal.getInstance(modalEl);
  if (modalInstance) modalInstance.hide();

  if (!response.ok) {
    let data = {};
    try {
      data = await response.json();
    } catch (_) {}

    showToast(data.detail || "No se pudo eliminar el cliente", "error");
    return;
  }

  if (editingCustomerId === customerIdToDelete) {
    resetCustomerForm();
  }

  customerIdToDelete = null;
  await loadCustomers();
  showToast("Cliente eliminado correctamente", "success");
}

if (customerForm) {
  customerForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const documentType = document.getElementById("document_type").value || null;
    const documentNumber = document.getElementById("document_number").value || null;

    const validation = validateDocument(documentType, documentNumber);

    if (!validation.valid) {
      showToast(validation.message, "error");
      return;
    }

    const payload = {
      full_name: document.getElementById("full_name").value,
      business_name: document.getElementById("business_name").value || null,
      document_type: documentType,
      document_number: documentNumber,
      phone: document.getElementById("phone").value || null,
      email: document.getElementById("email").value || null,
      district_id: document.getElementById("district_id").value
      ? parseInt(document.getElementById("district_id").value)
      : null,
      address: document.getElementById("address").value || null,
      notes: document.getElementById("notes").value || null
    };

    const isEditing = editingCustomerId !== null;
    const url = isEditing ? `/customers/${editingCustomerId}` : `/customers`;
    const method = isEditing ? "PUT" : "POST";

    const response = await fetch(url, {
      method,
      headers: authHeaders(),
      body: JSON.stringify(payload)
    });

    const data = await response.json();

    if (!response.ok) {
      showToast(data.detail || "No se pudo guardar el cliente", "error");
      return;
    }

    resetCustomerForm();
    await loadCustomers();
    showToast(isEditing ? "Cliente actualizado correctamente" : "Cliente creado correctamente", "success");
  });
}

document.getElementById("confirmDeleteCustomerBtn").addEventListener("click", confirmDeleteCustomer);

async function loadDepartments() {
  const res = await fetch("/locations/departments");
  const data = await res.json();

  const select = document.getElementById("department_id");
  select.innerHTML = '<option value="">Seleccione</option>';

  data.forEach(item => {
    select.innerHTML += `<option value="${item.id}">${item.name}</option>`;
  });
}

async function loadProvinces(departmentId) {
  const provinceSelect = document.getElementById("province_id");
  const districtSelect = document.getElementById("district_id");

  provinceSelect.innerHTML = '<option value="">Seleccione</option>';
  districtSelect.innerHTML = '<option value="">Seleccione</option>';

  if (!departmentId) return;

  const res = await fetch(`/locations/provinces/${departmentId}`);
  const data = await res.json();

  data.forEach(item => {
    provinceSelect.innerHTML += `<option value="${item.id}">${item.name}</option>`;
  });
}

async function loadDistricts(provinceId) {
  const districtSelect = document.getElementById("district_id");
  districtSelect.innerHTML = '<option value="">Seleccione</option>';

  if (!provinceId) return;

  const res = await fetch(`/locations/districts/${provinceId}`);
  const data = await res.json();

  data.forEach(item => {
    districtSelect.innerHTML += `<option value="${item.id}">${item.name}</option>`;
  });
}

document.getElementById("department_id").addEventListener("change", function () {
  loadProvinces(this.value);
});

document.getElementById("province_id").addEventListener("change", function () {
  loadDistricts(this.value);
});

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


async function initCustomersPage() {
  await loadDocumentTypes();
  setupDocumentNumberBehavior();
  await loadCustomers();
  await loadDepartments();
}

initCustomersPage();




