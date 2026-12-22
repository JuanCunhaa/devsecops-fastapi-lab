// Funções comuns da interface (cenário de teste, dados fictícios).

function getToken() {
  return localStorage.getItem("token");
}

function getRole() {
  return localStorage.getItem("role");
}

function logout() {
  localStorage.clear();
  window.location.href = "/ui/login.html";
}

function requireLogin() {
  if (!getToken()) {
    window.location.href = "/ui/login.html";
  }
}

async function api(path, options) {
  options = options || {};
  options.headers = options.headers || {};
  const token = getToken();
  if (token) {
    options.headers["Authorization"] = "Bearer " + token;
  }
  const response = await fetch(path, options);
  if (response.status === 401 && path !== "/login") {
    logout();
  }
  let data = null;
  const text = await response.text();
  try {
    data = JSON.parse(text);
  } catch (e) {
    data = text;
  }
  return { ok: response.ok, status: response.status, data: data };
}

function renderTopbar() {
  const user = localStorage.getItem("username") || "";
  const adminLink = getRole() === "admin" ? '<a href="/ui/admin.html">Administração</a>' : "";
  document.getElementById("topbar").innerHTML =
    '<div class="brand">A4PM <span>Teste DevSecOps</span></div>' +
    "<nav>" +
    '<a href="/ui/painel.html">Painel</a>' +
    adminLink +
    '<span class="user">' + user + "</span>" +
    '<a href="#" onclick="logout(); return false;">Sair</a>' +
    "</nav>";
}
