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

function elemento(tag, texto, props) {
  const el = document.createElement(tag);
  el.textContent = texto;
  return Object.assign(el, props);
}

function renderTopbar() {
  const user = localStorage.getItem("username") || "";
  const nav = elemento("nav");
  nav.append(elemento("a", "Painel", { href: "/ui/painel.html" }));
  if (getRole() === "admin") {
    nav.append(elemento("a", "Administração", { href: "/ui/admin.html" }));
  }
  nav.append(elemento("span", user, { className: "user" }));
  nav.append(elemento("a", "Sair", { href: "#", onclick: function () { logout(); return false; } }));
  document.getElementById("topbar").replaceChildren(elemento("div", "Teste DevSecOps", { className: "brand" }), nav);
}
