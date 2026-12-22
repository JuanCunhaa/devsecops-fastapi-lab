requireLogin();
renderTopbar();

const listaEl = document.getElementById("lista");
const cardForm = document.getElementById("card-form");
const cardDetalhe = document.getElementById("card-detalhe");

async function carregarStats() {
  const r = await api("/stats");
  if (r.ok) {
    document.getElementById("stat-total").textContent = r.data.total;
    document.getElementById("stat-menores").textContent = r.data.menores;
  }
}

async function carregarLista() {
  const termo = document.getElementById("busca").value;
  const r = await api("/patients?name=" + termo);
  const msg = document.getElementById("msg-lista");
  msg.textContent = "";
  if (!r.ok) {
    msg.className = "msg error";
    msg.textContent = "Não foi possível carregar a lista.";
    return;
  }
  let html = "";
  r.data.forEach(function (p) {
    html +=
      "<tr>" +
      "<td>" + p.id + "</td>" +
      "<td>" + p.nome + "</td>" +
      "<td>" + p.cpf + "</td>" +
      "<td>" + p.nascimento + "</td>" +
      "<td>" + p.diagnostico + "</td>" +
      '<td class="actions">' +
      '<button class="small secondary" onclick="ver(' + p.id + ')">Ver</button> ' +
      '<button class="small secondary" onclick="editar(' + p.id + ')">Editar</button> ' +
      '<button class="small danger" onclick="excluir(' + p.id + ')">Excluir</button>' +
      "</td></tr>";
  });
  listaEl.innerHTML = html || '<tr><td colspan="6">Nenhum cadastro encontrado.</td></tr>';
}

async function ver(id) {
  const r = await api("/patients/" + id);
  if (!r.ok) return;
  const p = r.data;
  document.getElementById("detalhe").innerHTML =
    "<p><strong>Nome:</strong> " + p.nome + "</p>" +
    "<p><strong>CPF:</strong> " + p.cpf + "</p>" +
    "<p><strong>Nascimento:</strong> " + p.nascimento + "</p>" +
    "<p><strong>Responsável:</strong> " + p.responsavel + "</p>" +
    "<p><strong>Observação:</strong> " + p.diagnostico + "</p>";
  cardDetalhe.style.display = "block";
}

function abrirForm(titulo) {
  document.getElementById("form-titulo").textContent = titulo;
  document.getElementById("msg-form").textContent = "";
  cardForm.style.display = "block";
}

function limparForm() {
  ["f-id", "f-nome", "f-cpf", "f-nasc", "f-resp", "f-diag"].forEach(function (id) {
    document.getElementById(id).value = "";
  });
}

async function editar(id) {
  const r = await api("/patients/" + id);
  if (!r.ok) return;
  const p = r.data;
  document.getElementById("f-id").value = p.id;
  document.getElementById("f-nome").value = p.nome;
  document.getElementById("f-cpf").value = p.cpf;
  document.getElementById("f-nasc").value = p.nascimento;
  document.getElementById("f-resp").value = p.responsavel;
  document.getElementById("f-diag").value = p.diagnostico;
  abrirForm("Editar cadastro #" + p.id);
}

async function excluir(id) {
  if (!confirm("Excluir o cadastro #" + id + "?")) return;
  const r = await api("/patients/" + id, { method: "DELETE" });
  if (r.ok) {
    cardDetalhe.style.display = "none";
    await carregarLista();
    await carregarStats();
  }
}

document.getElementById("btn-buscar").addEventListener("click", carregarLista);
document.getElementById("busca").addEventListener("keydown", function (e) {
  if (e.key === "Enter") carregarLista();
});
document.getElementById("btn-novo").addEventListener("click", function () {
  limparForm();
  abrirForm("Novo cadastro");
});
document.getElementById("btn-cancelar").addEventListener("click", function () {
  cardForm.style.display = "none";
});

document.getElementById("form-paciente").addEventListener("submit", async function (event) {
  event.preventDefault();
  const id = document.getElementById("f-id").value;
  const corpo = {
    nome: document.getElementById("f-nome").value,
    cpf: document.getElementById("f-cpf").value,
    nascimento: document.getElementById("f-nasc").value,
    responsavel: document.getElementById("f-resp").value,
    diagnostico: document.getElementById("f-diag").value,
  };
  const r = await api(id ? "/patients/" + id : "/patients", {
    method: id ? "PUT" : "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corpo),
  });
  const msg = document.getElementById("msg-form");
  if (!r.ok) {
    msg.className = "msg error";
    msg.textContent = "Erro ao salvar o cadastro.";
    return;
  }
  cardForm.style.display = "none";
  await carregarLista();
  await carregarStats();
});

carregarStats();
carregarLista();
