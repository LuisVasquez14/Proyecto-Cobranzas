function saveToken(token) {
  localStorage.setItem("access_token", token);
}

function getToken() {
  return localStorage.getItem("access_token");
}

function logout() {
  localStorage.removeItem("access_token");
  window.location.href = "/login-page";
}

function authHeaders() {
  const token = getToken();
  return {
    "Content-Type": "application/json",
    "Authorization": `Bearer ${token}`
  };
}

function requireAuth() {
  const token = getToken();
  if (!token) {
    window.location.href = "/login-page";
  }
}

const loginForm = document.getElementById("loginForm");

if (loginForm) {
  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const errorBox = document.getElementById("errorBox");
    errorBox.classList.add("d-none");

    const body = new URLSearchParams();
    body.append("username", document.getElementById("email").value);
    body.append("password", document.getElementById("password").value);

    const response = await fetch("/auth/login", {
      method: "POST",
      headers: {
        "Content-Type": "application/x-www-form-urlencoded"
      },
      body
    });

    const data = await response.json();

    if (!response.ok) {
      errorBox.textContent = data.detail || "Error al iniciar sesión";
      errorBox.classList.remove("d-none");
      return;
    }

    saveToken(data.access_token);
    window.location.href = "/dashboard-page";
  });
}