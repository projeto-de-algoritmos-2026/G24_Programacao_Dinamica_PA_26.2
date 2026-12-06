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

/* ================= 2. PACIENCIA ================= */
let lisDados = null;
let passoAtual = 0;
let timer = null;
let jaTocou = false;

async function montarLis() {
  parar();
  try {
    lisDados = await api("/api/lis", { antigo: $("#antigo").value, novo: $("#novo").value });
  } catch (e) {
    $("#info-lis").textContent = `Não deu para montar as pilhas: ${e.message}`;
    return;
  }
  const n = lisDados.passos.length;
  $("#passo").max = n;
  irPara(n);
  const d = lisDados;
  $("#info-lis").innerHTML =
    `<b>${d.pares.length}</b> linhas únicas nos dois arquivos viraram cartas. Elas formaram <b>${d.pilhas.length}</b> pilhas, ` +
    `então a maior sequência crescente tem <b>${d.lis.length}</b> cartas: essas são as âncoras. ` +
    `Antes disso, ${d.prefixo_comum} linhas iguais no começo e ${d.sufixo_comum} no fim foram puladas.`;
  renderTabelaPares();
}

function irPara(p) {
  if (!lisDados) return;
  const n = lisDados.passos.length;
  passoAtual = Math.max(0, Math.min(n, p));
  $("#passo").value = passoAtual;
  $("#rotulo-passo").textContent = `Carta ${passoAtual} de ${n}`;
  renderPilhas();
}

function renderPilhas() {
  const { passos, pares, lis } = lisDados;
  const pilhas = [];
  for (let k = 0; k < passoAtual; k++) {
    const p = passos[k];
    (pilhas[p.pilha] ||= []).push(p);
  }
  const fim = passoAtual === passos.length;
  const naLis = new Set(fim ? lis : []);
  if (!pilhas.length) {
    $("#pilhas").innerHTML = `<div class="vazio">${timer ? "" : passos.length
      ? "Toque no botão de play para distribuir as cartas."
      : "Nenhuma linha aparece uma única vez nos dois arquivos. Aqui o patience cai direto no alinhamento."}</div>`;
    return;
  }
  $("#pilhas").innerHTML = pilhas.map((pilha, i) => `
    <div class="pilha">
      ${pilha.map((p) => {
        const par = pares[p.carta];
        const aponta = p.aponta_para >= 0 ? `<span class="apos">após </span>${pares[p.aponta_para].j + 1}` : "início";
        const cls = ["carta", p.carta === passoAtual - 1 ? "nova" : "", naLis.has(p.carta) ? "lis" : ""].join(" ");
        return `<div class="${cls}" title="${esc(par.texto.trim())}&#10;Linha ${par.i + 1} no antigo, ${par.j + 1} no novo">${par.j + 1}<small>${aponta}</small></div>`;
      }).reverse().join("")}
      <div class="base">Pilha ${i + 1}</div>
    </div>`).join("");
}

function renderTabelaPares() {
  const { pares, lis } = lisDados;
  const ancoras = new Set(lis);
  tabelaPreguicosa("#tabela-pares",
    `<tr><th class="num">Carta</th><th class="num">Linha no antigo</th><th class="num">Linha no novo</th><th>Âncora</th><th>Texto</th></tr>` +
    pares.map((p, k) => `<tr class="${ancoras.has(k) ? "ancora" : ""}"><td class="num">${k + 1}</td><td class="num">${p.i + 1}</td><td class="num">${p.j + 1}</td><td>${ancoras.has(k) ? "Sim" : "Não"}</td><td class="mono"><code>${esc(p.texto)}</code></td></tr>`).join(""));
}

function tocar() {
  if (timer) return parar();
  if (!lisDados || !lisDados.passos.length) return;
  if (!jaTocou || passoAtual >= lisDados.passos.length) irPara(0);
  jaTocou = true;
  const btn = $("#btn-tocar");
  btn.classList.add("tocando");
  btn.setAttribute("aria-label", "Pausar");
  timer = setInterval(() => {
    if (passoAtual >= lisDados.passos.length) return parar();
    irPara(passoAtual + 1);
  }, 700);
}
function parar() {
  clearInterval(timer);
  timer = null;
  const btn = $("#btn-tocar");
  btn.classList.remove("tocando");
  btn.setAttribute("aria-label", "Tocar");
}

$("#passo").addEventListener("input", (e) => { parar(); jaTocou = true; irPara(Number(e.target.value)); });
$$("[data-passo]").forEach((b) => b.addEventListener("click", () => {
  const a = b.dataset.passo;
  if (a === "tocar") return tocar();
  parar();
  jaTocou = true;
  if (!lisDados) return;
  irPara({ inicio: 0, voltar: passoAtual - 1, avancar: passoAtual + 1, fim: lisDados.passos.length }[a]);
}));

/* toca sozinho a primeira vez que a secao aparece */
if ("IntersectionObserver" in window && !semMovimento()) {
  const obs = new IntersectionObserver((itens) => {
    if (itens.some((it) => it.isIntersecting) && lisDados && !jaTocou) {
      obs.disconnect();
      setTimeout(tocar, 500);
    }
  }, { threshold: 0.45 });
  obs.observe($(".palco"));
}

/* ================= 2b. A TABELA DA PROGRAMACAO DINAMICA ================= */
const DP_EXEMPLOS = {
  letras: {
    nome: "Letras (exemplo clássico)",
    antigo: "A\nB\nC\nB\nD\nA\nB",
    novo: "B\nD\nC\nA\nB\nA",
  },
  codigo: {
    nome: "Código",
    antigo: "function a() {\n  return 1;\n}\n\nfunction b() {\n  return 2;\n}",
    novo: "function b() {\n  return 2;\n}\n\nfunction c() {\n  return 3;\n}",
  },
};
let dp = null;
let dpPasso = 0;
let dpTimer = null;
let dpJaTocou = false;

const dpTotal = () => (dp ? dp.passos.length + dp.caminho.length : 0);
const dpCurto = (t) => (t.trim() === "" ? "(vazia)" : t.trim().length > 22 ? t.trim().slice(0, 21) + "…" : t.trim());

async function dpMontar() {
  dpParar();
  const btn = $("#dp-btn-montar");
  btn.disabled = true;
  status("#dp-status", "Montando…");
  try {
    dp = await api("/api/tabela", { antigo: $("#dp-antigo").value, novo: $("#dp-novo").value });
    $("#dp-passo").max = dpTotal();
    status("#dp-status", "");
    dpIrPara(dpTotal());
  } catch (e) {
    status("#dp-status", `Não deu para montar a tabela: ${e.message}`, true);
  } finally {
    btn.disabled = false;
  }
}

function dpIrPara(p) {
  if (!dp) return;
  dpPasso = Math.max(0, Math.min(dpTotal(), p));
  $("#dp-passo").value = dpPasso;
  dpDesenhar();
}

function dpDesenhar() {
  const { antigo: a, novo: b, tabela: T, passos, caminho } = dp;
  const n = a.length, m = b.length;
  const nFill = Math.min(dpPasso, passos.length);
  const nPath = Math.max(0, dpPasso - passos.length);
  const fillCompleto = nFill === passos.length;
  const chave = (i, j) => i + "," + j;

  const prontas = new Set(passos.slice(0, nFill).map((p) => chave(p.i, p.j)));
  const atual = nPath === 0 && nFill > 0 ? passos[nFill - 1] : null;
  const fontes = new Set(atual ? atual.de.map(([i, j]) => chave(i, j)) : []);
  const caminhoAte = new Map(caminho.slice(0, nPath).map((c) => [chave(c.i, c.j), c]));
  const pos = fillCompleto ? (nPath === 0 ? [0, 0] : caminho[nPath - 1].para) : null;
  const SETA = { "=": "↘", "-": "↓", "+": "→" };
  const CLASSE = { "=": "c-igual", "-": "c-rem", "+": "c-ins" };

  const curtos = [...a, ...b].every((t) => t.trim().length <= 3);
  const linhas = [`<table class="dp${curtos ? " curtos" : ""}"><thead><tr><th class="canto">antigo ↓<br>novo →</th>`];
  for (let j = 0; j < m; j++) {
    linhas.push(`<th scope="col" title="${esc(b[j])}"><span class="ln">${j + 1}</span><code>${esc(dpCurto(b[j]))}</code></th>`);
  }
  linhas.push(`<th scope="col"><span class="ln">fim</span></th></tr></thead><tbody>`);
  for (let i = 0; i <= n; i++) {
    linhas.push(i < n
      ? `<tr><th scope="row" title="${esc(a[i])}"><span class="ln">${i + 1}</span><code>${esc(dpCurto(a[i]))}</code></th>`
      : `<tr><th scope="row"><span class="ln">fim</span></th>`);
    for (let j = 0; j <= m; j++) {
      const k = chave(i, j);
      const base = i === n || j === m;
      const cls = [];
      let conteudo = "";
      if (base) { cls.push("base"); conteudo = T[i][j]; }
      else if (prontas.has(k)) { cls.push("pronta"); conteudo = T[i][j]; }
      if (fontes.has(k)) cls.push("fonte");
      if (atual && atual.i === i && atual.j === j) cls.push("atual");
      const c = caminhoAte.get(k);
      if (c) { cls.push(CLASSE[c.acao]); conteudo = `${T[i][j]}<i>${SETA[c.acao]}</i>`; }
      if (pos && pos[0] === i && pos[1] === j) cls.push("pos");
      linhas.push(`<td class="${cls.join(" ")}">${conteudo}</td>`);
    }
    linhas.push("</tr>");
  }
  linhas.push("</tbody></table>");
  $("#dp-tabela").innerHTML = linhas.join("");

  /* rotulo do controle */
  $("#dp-rotulo").textContent = dpPasso === 0 ? "Início"
    : nPath === 0 ? `Preenchendo: célula ${nFill} de ${passos.length}`
    : `Caminho: passo ${nPath} de ${caminho.length}`;

  /* explicacao do passo atual */
  const cd = (t) => `<code>${esc(dpCurto(t))}</code>`;
  let texto;
  if (n === 0 && m === 0) {
    texto = "Os dois arquivos estão vazios: não há nada a casar.";
  } else if (dpPasso === 0) {
    texto = "A borda já está pronta (valor 0): sem linhas de um dos lados, nada casa. Toque em play para preencher o resto, do canto de baixo à direita para o de cima à esquerda.";
  } else if (nPath === 0) {
    const { i, j, valor, regra } = atual;
    texto = regra === "igual"
      ? `Antigo ${i + 1} ${cd(a[i])} e novo ${j + 1} ${cd(b[j])} são iguais: 1 + diagonal (${T[i + 1][j + 1]}) = <b>${valor}</b>.`
      : `Antigo ${i + 1} ${cd(a[i])} e novo ${j + 1} ${cd(b[j])} são diferentes: o maior entre baixo (${T[i + 1][j]}) e direita (${T[i][j + 1]}) = <b>${valor}</b>.`;
  } else {
    const c = caminho[nPath - 1];
    const { i, j } = c;
    if (c.acao === "=") texto = `Linhas iguais ${cd(c.texto)}: casam, e o caminho anda na diagonal.`;
    else if (c.acao === "-") texto = j === m
      ? `O novo acabou: o que sobra do antigo é removido (${cd(c.texto)}).`
      : `Diferentes. Baixo vale ${T[i + 1][j]} e direita vale ${T[i][j + 1]}: baixo é maior ou igual, então remove ${cd(c.texto)} do antigo.`;
    else texto = i === n
      ? `O antigo acabou: o que sobra do novo é inserido (${cd(c.texto)}).`
      : `Diferentes. Baixo vale ${T[i + 1][j]} e direita vale ${T[i][j + 1]}: a direita é maior, então insere ${cd(c.texto)} do novo.`;
    if (nPath === caminho.length) {
      const rem = caminho.filter((x) => x.acao === "-").length;
      const ins = caminho.filter((x) => x.acao === "+").length;
      texto += ` <b>Fim:</b> ${dp.tamanho_lcs} linhas casam, ${rem} removidas e ${ins} inseridas.`;
    }
  }
  $("#dp-legenda").innerHTML = texto;

  /* diff produzido ate agora */
  const feitas = caminho.slice(0, nPath);
  $("#dp-diff").innerHTML = feitas.length
    ? feitas.map((c) => `<tr class="${c.acao === "-" ? "rem" : c.acao === "+" ? "ins" : ""}"><td class="s">${c.acao === "=" ? " " : c.acao}</td><td><code>${esc(c.texto)}</code></td></tr>`).join("")
    : `<tr><td class="vazio-dp">O diff aparece aqui, uma linha por passo do caminho.</td></tr>`;
}

function dpTocar() {
  if (dpTimer) return dpParar();
  if (!dp || !dpTotal()) return;
  if (!dpJaTocou || dpPasso >= dpTotal()) dpIrPara(0);
  dpJaTocou = true;
  const btn = $("#dp-btn-tocar");
  btn.classList.add("tocando");
  btn.setAttribute("aria-label", "Pausar");
  const proximo = () => {
    if (dpPasso >= dpTotal()) return dpParar();
    dpIrPara(dpPasso + 1);
    dpTimer = setTimeout(proximo, (dpPasso < dp.passos.length ? 130 : 520) / Number($("#dp-velocidade").value));
  };
  dpTimer = setTimeout(proximo, 300 / Number($("#dp-velocidade").value));
}
function dpParar() {
  clearTimeout(dpTimer);
  dpTimer = null;
  const btn = $("#dp-btn-tocar");
  btn.classList.remove("tocando");
  btn.setAttribute("aria-label", "Tocar");
}

function dpEscolher(id) {
  $$("#dp-exemplos button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.id === id)));
  if (id === "livre") {
    $("#dp-antigo").closest("details").open = true;
    $("#dp-antigo").focus();
  } else {
    $("#dp-antigo").value = DP_EXEMPLOS[id].antigo;
    $("#dp-novo").value = DP_EXEMPLOS[id].novo;
    dpMontar();
  }
}

function dpIniciar() {
  $("#dp-exemplos").innerHTML = Object.entries(DP_EXEMPLOS)
    .map(([id, e]) => `<button type="button" data-id="${id}" aria-pressed="false">${esc(e.nome)}</button>`).join("")
    + `<button type="button" data-id="livre" aria-pressed="false">Texto livre</button>`;
  $$("#dp-exemplos button").forEach((b) => b.addEventListener("click", () => dpEscolher(b.dataset.id)));
  for (const id of ["#dp-antigo", "#dp-novo"]) {
    $(id).addEventListener("input", () => $$("#dp-exemplos button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.id === "livre"))));
  }
  $("#dp-btn-montar").addEventListener("click", dpMontar);
  $("#dp-passo").addEventListener("input", (e) => { dpParar(); dpJaTocou = true; dpIrPara(Number(e.target.value)); });
  $$("[data-dp]").forEach((b) => b.addEventListener("click", () => {
    const a = b.dataset.dp;
    if (a === "tocar") return dpTocar();
    dpParar();
    dpJaTocou = true;
    dpIrPara({ inicio: 0, voltar: dpPasso - 1, avancar: dpPasso + 1, fim: dpTotal() }[a]);
  }));
  dpEscolher("letras");

  /* toca sozinho a primeira vez que a tabela aparece */
  if ("IntersectionObserver" in window && !semMovimento()) {
    const obs = new IntersectionObserver((itens) => {
      if (itens.some((it) => it.isIntersecting) && dp && !dpJaTocou) {
        obs.disconnect();
        setTimeout(dpTocar, 500);
      }
    }, { threshold: 0.45 });
    obs.observe($(".dp-palco"));
  }
}

/* ================= 3. VELOCIDADE ================= */
const CORES = ["#ff9f0a", "#30d158", "#8e8e93"];

function inclinacao(pontos, campo) {
  const xs = [], ys = [];
  for (const p of pontos) if (p[campo] > 0) { xs.push(Math.log10(p.linhas)); ys.push(Math.log10(p[campo])); }
  const n = xs.length;
  if (n < 2) return null;
  // ajusta so a metade final da serie: o comeco e dominado por custos fixos
  const ini = Math.max(0, Math.floor(n / 2) - (n % 2 === 0 ? 1 : 0));
  const X = xs.slice(ini), Y = ys.slice(ini);
  const mx = X.reduce((a, b) => a + b) / X.length, my = Y.reduce((a, b) => a + b) / Y.length;
  let num = 0, den = 0;
  X.forEach((x, k) => { num += (x - mx) * (Y[k] - my); den += (x - mx) ** 2; });
  return den ? num / den : null;
}

function graficoLog(el, series, campo) {
  const W = 560, H = 340, m = { e: 58, d: 34, t: 10, b: 40 };
  const pts = series.flatMap((s) => s.pontos.filter((p) => p[campo] > 0));
  if (!pts.length) { el.innerHTML = `<div class="vazio">Sem medição ainda. Clique em Medir agora.</div>`; return; }
  const lx = pts.map((p) => Math.log10(p.linhas)), ly = pts.map((p) => Math.log10(p[campo]));
  const x0 = Math.floor(Math.min(...lx)), x1 = Math.ceil(Math.max(...lx));
  const y0 = Math.floor(Math.min(...ly)), y1 = Math.ceil(Math.max(...ly));
  const X = (v) => m.e + ((Math.log10(v) - x0) / (x1 - x0 || 1)) * (W - m.e - m.d);
  const Y = (v) => H - m.b - ((Math.log10(v) - y0) / (y1 - y0 || 1)) * (H - m.t - m.b);
  const g = [];
  for (let e = x0; e <= x1; e++) {
    const v = 10 ** e;
    g.push(`<text x="${X(v)}" y="${H - m.b + 20}" text-anchor="middle">${fmt(v)}</text>`);
  }
  for (let e = y0; e <= y1; e++) {
    const v = 10 ** e;
    g.push(`<line class="grade" x1="${m.e}" x2="${W - m.d}" y1="${Y(v)}" y2="${Y(v)}"/>`);
    g.push(`<text x="${m.e - 10}" y="${Y(v) + 4}" text-anchor="end">${v < 1 ? fmt(v, 2) : fmt(v)}</text>`);
  }
  g.push(`<text x="${(W + m.e) / 2}" y="${H - 4}" text-anchor="middle">linhas do arquivo</text>`);
  const linhas = series.map((s, i) => {
    const ps = s.pontos.filter((p) => p[campo] > 0);
    const d = ps.map((p, k) => `${k ? "L" : "M"}${X(p.linhas).toFixed(1)},${Y(p[campo]).toFixed(1)}`).join("");
    const pontos = ps.map((p) => `<circle cx="${X(p.linhas)}" cy="${Y(p[campo])}" r="4" fill="${CORES[i]}"><title>${esc(s.nome)}: ${fmt(p.linhas)} linhas, ${fmt(p[campo], 1)}</title></circle>`).join("");
    return `<path d="${d}" fill="none" stroke="${CORES[i]}" stroke-width="2.5" stroke-linejoin="round"/>${pontos}`;
  }).join("");
  const leg = series.map((s, i) => {
    const k = inclinacao(s.pontos, campo);
    const nome = esc(s.nome.replace(" (sem linhas unicas)", " (sem linhas únicas)"));
    return `<span style="--c:${CORES[i]}">${nome}${k == null ? "" : `, inclinação <b>${fmt(k, 2)}</b>`}</span>`;
  }).join("");
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Gráfico log-log">${g.join("")}${linhas}</svg><div class="leg">${leg}</div>`;
}

function renderBench(r) {
  graficoLog($("#graf-tempo"), r.series, "ms");
  graficoLog($("#graf-mem"), r.series, "kb");
  const linhas = r.series.flatMap((s) => s.pontos.map((p) => `<tr><td>${esc(s.nome)}</td><td class="num">${fmt(p.linhas)}</td><td class="num">${fmt(p.ms, 2)}</td><td class="num">${p.kb == null ? "" : fmt(p.kb, 1)}</td></tr>`));
  tabelaPreguicosa("#tabela-bench", `<tr><th>Série</th><th class="num">Linhas</th><th class="num">Tempo (ms)</th><th class="num">Memória (KB)</th></tr>${linhas.join("")}`);
  status("#status-bench", `Medição ${r.modo === "completo" ? "completa" : "rápida"} em Python ${r.python}, ${r.maquina}, com ${Math.round(r.taxa_de_edicao * 100)}% das linhas editadas.`);
}

$$(".btn-bench").forEach((b) => b.addEventListener("click", async () => {
  $$(".btn-bench").forEach((x) => (x.disabled = true));
  status("#status-bench", "Medindo. A tabela do alinhamento cresce ao quadrado, então os arquivos grandes demoram.");
  try {
    renderBench(await api("/api/benchmark", { modo: b.dataset.modo }));
  } catch (e) {
    status("#status-bench", `A medição falhou: ${e.message}`, true);
  } finally {
    $$(".btn-bench").forEach((x) => (x.disabled = false));
  }
}));

/* ================= 4. MUNDO REAL ================= */
let repoAtual = null;

function renderRepo(r) {
  repoAtual = r;
  const s = r.resumo;
  if (!s.arquivos) {
    $("#resumo-repo").innerHTML = `<div class="vazio">Nenhum arquivo de texto foi modificado nesses commits. Tente mais commits ou outro repositório.</div>`;
    $("#tabela-repo").innerHTML = "";
    return;
  }
  const pct = (x) => (x ? `${fmt(x.pct, 1)}%` : "Não conferido");
  const fato = (v, texto, destaque = false) => `<div class="fato${destaque ? " destaque" : ""}"><b>${v}</b><p>${texto}</p></div>`;
  $("#resumo-repo").innerHTML = [
    fato(fmt(s.arquivos), `arquivos modificados em ${fmt(r.commits)} commits analisados.`),
    fato(fmt(s.patience_com_menos_blocos), `vezes em que o patience mostrou a mudança em menos blocos.`, true),
    fato(fmt(s.patience_com_mais_blocos), `vezes em que ele mostrou em mais blocos.`),
    fato(`${fmt(s.ms_alinhamento / s.ms_patience, 1)}×`, `mais rápido que o alinhamento: ${fmt(s.ms_patience / 1000, 1)} s contra ${fmt(s.ms_alinhamento / 1000, 1)} s.`),
    fato(pct(s.confere_git_minimal), `do alinhamento igual ao <code>git diff --minimal</code>.`),
    fato(pct(s.confere_git_patience), `do patience igual ao <code>git diff --patience</code>.`),
  ].join("");

  const tot = (m) => m.removidas + m.inseridas;
  const dif = r.arquivos
    .filter((x) => x.alinhamento.blocos_de_mudanca !== x.patience.blocos_de_mudanca
      || x.alinhamento.casamentos_espurios !== x.patience.casamentos_espurios || tot(x.alinhamento) !== tot(x.patience))
    .sort((a, b) => (b.alinhamento.blocos_de_mudanca - b.patience.blocos_de_mudanca) - (a.alinhamento.blocos_de_mudanca - a.patience.blocos_de_mudanca));
  if (!dif.length) {
    $("#tabela-repo").innerHTML = `<tr><td>Os dois diffs saíram iguais em todos os arquivos.</td></tr>`;
    return;
  }
  $("#tabela-repo").innerHTML =
    `<tr><th></th><th class="opc">Commit</th><th>Arquivo</th><th class="num opc">Linhas</th><th class="num">Blocos (ali / pat)</th><th class="num opc">Espúrios (ali / pat)</th><th class="num opc">Mudanças (ali / pat)</th><th class="num opc">ms (ali / pat)</th></tr>` +
    dif.map((x, k) => `<tr>
      <td><button type="button" data-ver="${k}" aria-label="Abrir ${esc(x.arquivo)} na comparação">Abrir</button></td>
      <td class="opc"><code>${esc(x.commit)}</code></td><td class="mono"><code>${esc(x.arquivo)}</code></td><td class="num opc">${fmt(x.linhas)}</td>
      <td class="num">${x.alinhamento.blocos_de_mudanca} / ${x.patience.blocos_de_mudanca}</td>
      <td class="num opc">${x.alinhamento.casamentos_espurios} / ${x.patience.casamentos_espurios}</td>
      <td class="num opc">${tot(x.alinhamento)} / ${tot(x.patience)}</td>
      <td class="num opc">${fmt(x.alinhamento.ms, 1)} / ${fmt(x.patience.ms, 1)}</td></tr>`).join("");
  $$("[data-ver]", $("#tabela-repo")).forEach((b) => b.addEventListener("click", () => verArquivo(dif[Number(b.dataset.ver)])));
}

async function verArquivo(x) {
  status("#status-repo", `Abrindo ${x.arquivo}…`);
  try {
    const r = await api("/api/repositorio/arquivo", { caminho: repoAtual.repositorio, commit: x.commit, arquivo: x.arquivo });
    $("#antigo").value = r.antigo;
    $("#novo").value = r.novo;
    marcarExemplo("livre");
    $("#descricao-exemplo").textContent = `${x.arquivo}, commit ${x.commit}, em ${repoAtual.repositorio}.`;
    status("#status-repo", "");
    $("#problema").scrollIntoView({ behavior: semMovimento() ? "auto" : "smooth" });
    comparar();
  } catch (e) {
    status("#status-repo", `Não deu para abrir: ${e.message}`, true);
  }
}

$("#form-repo").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const btn = $("#btn-repo");
  if (!$("#repo-caminho").value.trim()) {
    status("#status-repo", "Informe a pasta de um repositório git para analisar.", true);
    $("#repo-caminho").focus();
    return;
  }
  btn.disabled = true;
  status("#status-repo", "Analisando os commits. Isso pode levar alguns minutos.");
  try {
    renderRepo(await api("/api/repositorio", {
      caminho: $("#repo-caminho").value,
      commits: Number($("#repo-commits").value) || 50,
    }));
    status("#status-repo", "Análise concluída.");
  } catch (e) {
    status("#status-repo", `A análise falhou: ${e.message}`, true);
  } finally {
    btn.disabled = false;
  }
});

/* ================= inicio ================= */
async function iniciar() {
  prepararEntradas();
  prepararNav();
  try {
    exemplos = await api("/api/exemplos");
  } catch (e) {
    status("#status-comparar", "O servidor não respondeu. Rode python3 servidor.py e recarregue a página.", true);
    return;
  }
  const curto = { frete: "Troca de função", mover: "Função movida" };
  $("#exemplos").innerHTML = exemplos.map((e) => `<button type="button" data-id="${e.id}" aria-pressed="false">${esc(curto[e.id] || e.nome)}</button>`).join("")
    + `<button type="button" data-id="livre" aria-pressed="false">Texto livre</button>`;
  $$("#exemplos button").forEach((b) => b.addEventListener("click", () => carregarExemplo(b.dataset.id)));
  desenharHero(exemplos[0]);
  carregarExemplo(exemplos[0].id);
  dpIniciar();

  try {
    const salvos = await api("/api/resultados");
    const bench = salvos.filter((s) => s.tipo === "benchmark");
    const repos = salvos.filter((s) => s.tipo === "repositorio");
    const opcoes = (lista) => `<option value="">Nenhum</option>` + lista.map((s, k) => `<option value="${k}">${esc(s.nome)}</option>`).join("");
    $("#bench-salvo").innerHTML = opcoes(bench);
    $("#repo-salvo").innerHTML = opcoes(repos);
    $("#bench-salvo").onchange = (e) => e.target.value && renderBench(bench[e.target.value].dados);
    $("#repo-salvo").onchange = (e) => e.target.value && renderRepo(repos[e.target.value].dados);
    if (bench.length) { $("#bench-salvo").value = "0"; renderBench(bench[0].dados); }
    else graficoLog($("#graf-tempo"), [], "ms"), graficoLog($("#graf-mem"), [], "kb");
    if (repos.length) { $("#repo-salvo").value = "0"; renderRepo(repos[0].dados); }
    else $("#resumo-repo").innerHTML = `<div class="vazio">Nenhuma análise salva ainda. Informe a pasta de um repositório abaixo.</div>`;
  } catch (e) { /* sem resultados salvos */ }
}
iniciar();
