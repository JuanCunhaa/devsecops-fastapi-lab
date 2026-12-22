document.getElementById("form-login").addEventListener("submit", async function (event) {
  event.preventDefault();
  const msg = document.getElementById("msg");
  msg.className = "msg";
  msg.textContent = "";
  const username = document.getElementById("username").value;
  const password = document.getElementById("password").value;

  const result = await api("/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: username, password: password }),
  });

  if (!result.ok) {
    msg.className = "msg error";
    msg.textContent = result.status === 429
      ? "Muitas tentativas. Aguarde alguns minutos."
      : "Usuário ou senha inválidos.";
    return;
  }

  localStorage.setItem("token", result.data.access_token);
  localStorage.setItem("username", username);
  const me = await api("/me");
  if (me.ok) {
    localStorage.setItem("role", me.data.role);
  }
  window.location.href = "/ui/painel.html";
});
