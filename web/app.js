"use strict";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const fmt = (n, d = 0) => Number(n).toLocaleString("pt-BR", { maximumFractionDigits: d, minimumFractionDigits: d });
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const semMovimento = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

async function api(rota, corpo) {
  const r = await fetch(rota, corpo === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corpo),
  });
  const dados = await r.json();
  if (!r.ok || dados.erro) throw new Error(dados.erro || `O servidor respondeu ${r.status}.`);
  return dados;
}

function status(id, texto, erro = false) {
  const el = $(id);
  el.textContent = texto;
  el.classList.toggle("erro", erro);
}

/* ================= tabelas dentro de "ver mais" ================= */
const tabelasGuardadas = new Map();
function tabelaPreguicosa(id, html) {
  tabelasGuardadas.set(id, html);
  const el = $(id);
  const det = el.closest("details");
  el.innerHTML = !det || det.open ? html : "";
}
$$("details.mais").forEach((det) => det.addEventListener("toggle", () => {
  const tabela = $("table", det);
  if (!tabela || !tabelasGuardadas.has("#" + tabela.id)) return;
  tabela.innerHTML = det.open ? tabelasGuardadas.get("#" + tabela.id) : "";
}));

/* ================= entradas e navegacao ================= */
function prepararEntradas() {
  $$(".secao").forEach((secao) => {
    $$("[data-entra]", secao).forEach((el, k) => el.style.setProperty("--ordem", k));
  });
  if (!("IntersectionObserver" in window) || semMovimento()) {
    $$("[data-entra]").forEach((el) => el.classList.add("visto"));
    return;
  }
  const obs = new IntersectionObserver((itens) => {
    for (const it of itens) {
      if (it.isIntersecting) {
        it.target.classList.add("visto");
        obs.unobserve(it.target);
      }
    }
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
  $$("[data-entra]").forEach((el) => obs.observe(el));
  // rede de seguranca: nada fica escondido se o observador falhar
  setTimeout(() => $$("[data-entra]").forEach((el) => el.classList.add("visto")), 4000);
}

function prepararNav() {
  const links = new Map($$(".nav nav a").map((a) => [a.getAttribute("href").slice(1), a]));
  if (!("IntersectionObserver" in window)) return;
  const obs = new IntersectionObserver((itens) => {
    for (const it of itens) {
      if (it.isIntersecting) {
        links.forEach((a, id) => a.classList.toggle("atual", id === it.target.id));
      }
    }
  }, { rootMargin: "-45% 0px -50% 0px" });
  ["topo", ...links.keys()].forEach((id) => document.getElementById(id) && obs.observe(document.getElementById(id)));
}

/* ================= minimapas do hero ================= */
function minimapa(el, ops) {
  const espurias = marcarEspurias(ops);
  el.innerHTML = ops.map(([tag, texto], k) => {
    const largura = Math.max(6, Math.min(100, (texto.replace(/\s+$/, "").length / 56) * 100));
    const recuo = Math.min(30, ((texto.match(/^\s*/)[0].length) / 56) * 100);
    const cls = tag === "-" ? "rem" : tag === "+" ? "ins" : espurias.has(k) ? "esp" : "";
    return `<div class="barra-linha ${cls}" style="--i:${k};margin-left:${recuo}%;width:${Math.max(4, largura - recuo)}%"></div>`;
  }).join("");
}

async function desenharHero(exemplo) {
  try {
    const r = await api("/api/diff", { antigo: exemplo.antigo, novo: exemplo.novo, contexto: 10000 });
    for (const nome of ["alinhamento", "patience"]) {
      const alg = r.algoritmos[nome];
      if (alg.erro) continue;
      minimapa($(`#mini-${nome}`), alg.hunks.flatMap((h) => h.linhas));
      const n = alg.metricas.blocos_de_mudanca;
      $(`#mini-${nome}-num`).textContent = `${n} ${n === 1 ? "bloco" : "blocos"}`;
    }
  } catch (e) { /* o hero continua legivel sem os minimapas */ }
}

/* ================= 1. COMPARAR ================= */
let exemplos = [];

const TRIVIAIS = new Set(["", "{", "}", "};", "})", "});", "(", ")", "[", "]", "end", "else", "fi", "done", "*/", "/*", "#", "//"]);
function trivial(linha) {
  const s = linha.trim();
  return TRIVIAIS.has(s) || (s.length <= 2 && !/[\p{L}\p{N}]/u.test(s));
}

/* Linhas iguais "espurias": trechos so de linhas triviais presos entre duas mudancas. */
function marcarEspurias(linhas) {
  const grupos = [];
  linhas.forEach((l, k) => {
    const tipo = l[0] === "=" ? "igual" : "mudanca";
    if (grupos.length && grupos.at(-1).tipo === tipo) grupos.at(-1).idx.push(k);
    else grupos.push({ tipo, idx: [k] });
  });
  const espurias = new Set();
  for (let g = 1; g < grupos.length - 1; g++) {
    const { tipo, idx } = grupos[g];
    if (tipo === "igual" && idx.every((k) => trivial(linhas[k][1]))) idx.forEach((k) => espurias.add(k));
  }
  return espurias;
}

function renderDiff(painel, r, outro) {
  const num = $(".painel-num", painel);
  const div = $(".diff", painel);
  if (r.erro) {
    num.innerHTML = "";
    div.innerHTML = `<div class="vazio">${esc(r.erro)}</div>`;
    return;
  }
  const m = r.metricas;
  const om = outro && !outro.erro ? outro.metricas : null;
  const classe = (chave) => (!om || m[chave] === om[chave] ? "" : m[chave] < om[chave] ? "bom" : "ruim");
  num.innerHTML =
    `<b class="${classe("blocos_de_mudanca")}">${m.blocos_de_mudanca} ${m.blocos_de_mudanca === 1 ? "bloco" : "blocos"}</b> de mudança, ` +
    `<b class="${classe("casamentos_espurios")}">${m.casamentos_espurios}</b> ${m.casamentos_espurios === 1 ? "casamento espúrio" : "casamentos espúrios"}. ` +
    `${m.removidas + m.inseridas} linhas mudadas em ${fmt(r.ms, 2)} ms.`;

  if (!r.hunks.length) {
    div.innerHTML = `<div class="vazio">Os dois arquivos são iguais. Edite um deles para ver o diff.</div>`;
    return;
  }
  const linhas = r.hunks.flatMap((h) => h.linhas);
  const espurias = marcarEspurias(linhas);
  let k = 0;
  const html = ["<table>"];
  for (const h of r.hunks) {
    html.push(`<tr class="cab"><td colspan="4"><code>${esc(h.cabecalho)}</code></td></tr>`);
    for (const [tag, texto, na, nb] of h.linhas) {
      const cls = tag === "-" ? "rem" : tag === "+" ? "ins" : espurias.has(k) ? "espuria" : "";
      html.push(`<tr class="${cls}"><td class="n">${na ?? ""}</td><td class="n">${nb ?? ""}</td><td class="s">${tag === "=" ? " " : tag}</td><td><code>${esc(texto)}</code></td></tr>`);
      k++;
    }
  }
  html.push("</table>");
  div.innerHTML = html.join("");
}

async function comparar() {
  const btn = $("#btn-comparar");
  btn.disabled = true;
  status("#status-comparar", "Comparando…");
  try {
    const r = await api("/api/diff", {
      antigo: $("#antigo").value,
      novo: $("#novo").value,
      contexto: Number($("#contexto").value) || 0,
    });
    const { alinhamento, patience } = r.algoritmos;
    renderDiff($('[data-alg="alinhamento"]'), alinhamento, patience);
    renderDiff($('[data-alg="patience"]'), patience, alinhamento);
    status("#status-comparar", `${fmt(r.linhas_antigo)} linhas no antigo, ${fmt(r.linhas_novo)} no novo.`);
    montarLis();
  } catch (e) {
    status("#status-comparar", `Não deu para comparar: ${e.message} Confira se o servidor ainda está rodando.`, true);
  } finally {
    btn.disabled = false;
  }
}

function marcarExemplo(id) {
  $$("#exemplos button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.id === id)));
}

function carregarExemplo(id) {
  marcarExemplo(id);
  if (id === "livre") {
    $("#editor").open = true;
    $("#descricao-exemplo").textContent = "Cole as duas versões de um arquivo e clique em Comparar.";
    $("#antigo").focus();
    return;
  }
  const ex = exemplos.find((e) => e.id === id);
  if (!ex) return;
  $("#antigo").value = ex.antigo;
  $("#novo").value = ex.novo;
  $("#descricao-exemplo").textContent = ex.descricao;
  comparar();
}

$("#btn-comparar").addEventListener("click", comparar);
$("#contexto").addEventListener("change", comparar);
for (const id of ["#antigo", "#novo"]) {
  $(id).addEventListener("input", () => marcarExemplo("livre"));
}

