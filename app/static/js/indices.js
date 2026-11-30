/* arq-calc: calculadora de índices urbanísticos.
   Envia os campos para POST /api/indices e preenche o quadro de áreas e
   índices com o que a API devolve. */

"use strict";

(() => {
  const { debounce, criarCliente, definirErro, trocarTexto, MENSAGEM_SEM_SERVIDOR } = ArqCalc;

  const CAMPOS = [
    "area_terreno",
    "area_projecao",
    "area_construida",
    "area_permeavel",
    "taxa_ocupacao_max",
    "coeficiente_aproveitamento_max",
    "taxa_permeabilidade_min",
  ];
  const NOMES = {
    taxa_ocupacao: "Taxa de ocupação",
    coeficiente_aproveitamento: "Coeficiente de aproveitamento",
    taxa_permeabilidade: "Taxa de permeabilidade",
  };
  const PREFIXO_LIMITE = {
    taxa_ocupacao: "máx.",
    coeficiente_aproveitamento: "máx.",
    taxa_permeabilidade: "mín.",
  };

  const form = document.getElementById("form-indices");
  const situacao = document.getElementById("situacao-indices");
  const carimbo = document.getElementById("carimbo-indices");
  const enviar = criarCliente("/api/indices");

  function lerCampos() {
    const dados = {};
    for (const campo of CAMPOS) dados[campo] = document.getElementById(campo).value;
    return dados;
  }

  async function atualizar() {
    let dados;
    try {
      dados = await enviar(lerCampos());
    } catch (erro) {
      if (erro.name === "AbortError") return;
      mostrarSituacao(`<p class="aviso">${MENSAGEM_SEM_SERVIDOR}</p>`);
      return;
    }
    if (!dados) return;
    if (dados.erros && dados.erros.geral) {
      mostrarSituacao(`<p class="aviso">${dados.erros.geral}</p>`);
      return;
    }

    for (const campo of CAMPOS) definirErro(campo, dados.erros[campo]);
    preencherCarimbo(dados);
    preencherSituacao(dados);
  }

  // ------------------------------------------------------------ carimbo

  function preencherCarimbo(dados) {
    for (const [nome, indice] of Object.entries(dados.indices)) {
      const celula = carimbo.querySelector(`[data-indice="${nome}"]`);
      if (celula) {
        trocarTexto(celula.querySelector(".valor"), indice.texto || "—");
        const limite = celula.querySelector(".limite");
        const s = indice.situacao;
        if (s) {
          limite.textContent = `${s.dentro ? "Dentro" : "Fora"}, ${PREFIXO_LIMITE[nome]} ${formatarLimite(nome, s.limite)}`;
          limite.className = `limite ${s.dentro ? "dentro" : "fora"}`;
        } else {
          limite.textContent = "";
          limite.className = "limite";
        }
      }
      const texto = carimbo.querySelector(`[data-indice-texto="${nome}"]`);
      if (texto) trocarTexto(texto, indice.texto || "—");
    }
    for (const el of carimbo.querySelectorAll("[data-area]")) {
      const area = dados.areas[el.dataset.area];
      trocarTexto(el, area ? area.texto : "—");
    }
  }

  // O limite volta como número cru; reaproveita o texto que a pessoa digitou.
  function formatarLimite(nome, valor) {
    const campo = {
      taxa_ocupacao: "taxa_ocupacao_max",
      coeficiente_aproveitamento: "coeficiente_aproveitamento_max",
      taxa_permeabilidade: "taxa_permeabilidade_min",
    }[nome];
    const digitado = document.getElementById(campo).value.trim();
    const unidade = nome === "coeficiente_aproveitamento" ? "" : " %";
    return `${digitado || valor}${unidade}`;
  }

  // ------------------------------------------------------------ situação

  let ultimaSituacao = "";

  function mostrarSituacao(html) {
    if (html === ultimaSituacao) return;
    ultimaSituacao = html;
    situacao.innerHTML = html;
  }

  function escapar(texto) {
    const div = document.createElement("div");
    div.textContent = texto;
    return div.innerHTML;
  }

  function preencherSituacao(dados) {
    const linhas = [];
    for (const [nome, rotulo] of Object.entries(NOMES)) {
      const indice = dados.indices[nome];
      if (!indice.texto) continue;
      const s = indice.situacao;
      const detalhe = s
        ? `<span class="mensagem ${s.dentro ? "dentro" : "fora"}">${escapar(s.mensagem)}</span>`
        : "Sem limite informado. Preencha o campo em <em>Limites da zona</em> para conferir.";
      linhas.push(
        `<div class="linha-situacao"><dt>${rotulo}</dt><dd>${detalhe}</dd></div>`
      );
    }

    const avisos = (dados.avisos || []).map((a) => `<p class="aviso">${escapar(a)}</p>`).join("");
    let html;
    if (linhas.length) {
      html = `<dl>${linhas.join("")}</dl>${avisos}`;
    } else if (Object.keys(dados.erros).length) {
      html = `<p class="vazio">Corrija os campos marcados para ver os índices.</p>${avisos}`;
    } else if (dados.areas.area_terreno) {
      html = `<p class="vazio">Terreno anotado. Agora informe a área de projeção, a construída ou a permeável.</p>`;
    } else {
      html = `<p class="vazio">Comece pela área do terreno. Cada índice aparece aqui assim que os campos dele estiverem preenchidos.</p>`;
    }
    mostrarSituacao(html);
  }

  // ------------------------------------------------------------ início

  const atualizarComAtraso = debounce(atualizar, 250);
  form.addEventListener("input", atualizarComAtraso);
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    atualizar();
  });

  if (CAMPOS.some((c) => document.getElementById(c).value)) atualizar();
})();
