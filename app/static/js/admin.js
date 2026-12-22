requireLogin();
renderTopbar();

function mostrar(id, resultado) {
  const el = document.getElementById(id);
  el.textContent = typeof resultado.data === "string" ? resultado.data : JSON.stringify(resultado.data, null, 2);
}

document.getElementById("btn-dns").addEventListener("click", async function () {
  const host = document.getElementById("dns-host").value;
  mostrar("out-dns", await api("/admin/ping?host=" + host, { method: "POST" }));
});

document.getElementById("btn-yaml").addEventListener("click", async function () {
  const corpo = document.getElementById("yaml-body").value;
  mostrar("out-yaml", await api("/import", { method: "POST", body: corpo }));
});

document.getElementById("btn-rel").addEventListener("click", async function () {
  const nome = document.getElementById("rel-nome").value;
  const r = await api("/report?name=" + nome);
  document.getElementById("out-rel").textContent = r.data;
});

document.getElementById("btn-url").addEventListener("click", async function () {
  const alvo = document.getElementById("url-alvo").value;
  mostrar("out-url", await api("/fetch?url=" + alvo));
});

document.getElementById("btn-doc").addEventListener("click", async function () {
  const nome = document.getElementById("doc-nome").value;
  mostrar("out-doc", await api("/files/" + nome));
});
