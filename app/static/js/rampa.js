/* arq-calc: calculadora de rampa.
   Envia o modo e os dois valores para POST /api/rampa e desenha a rampa em
   corte, na proporção real, com cotas e as linhas de referência da norma. */

"use strict";

(() => {
  const { telaEstreita, debounce, criarCliente, svg, definirErro, trocarTexto, animar, MENSAGEM_SEM_SERVIDOR } = ArqCalc;

  const CAMPOS = ["inclinacao", "comprimento", "altura"];
  const ENTRADAS_DO_MODO = {
    inclinacao: ["comprimento", "altura"],
    comprimento: ["inclinacao", "altura"],
    altura: ["inclinacao", "comprimento"],
  };

  const form = document.getElementById("form-rampa");
  const desenho = document.getElementById("desenho-rampa");
  const camadas = document.getElementById("rampa-camadas");
  const situacao = document.getElementById("situacao-rampa");
  const carimbo = document.getElementById("carimbo-rampa");
  const referencias = JSON.parse(desenho.dataset.referencias);
  const inclinacaoMaxima = Number(desenho.dataset.maxima);
  const enviar = criarCliente("/api/rampa");

  // Área útil do desenho (viewBox 640 x 360)
  const AREA = { x: 44, base: 270, larguraMax: 430, alturaMax: 220 };
  let estadoAnterior = null;
  let rotulos = {};

  function modoAtual() {
    return form.querySelector('input[name="modo"]:checked').value;
  }

  function aplicarModo() {
    const modo = modoAtual();
    for (const campo of CAMPOS) {
      const bloco = form.querySelector(`[data-campo="${campo}"]`);
      const visivel = ENTRADAS_DO_MODO[modo].includes(campo);
      bloco.hidden = !visivel;
      if (!visivel) definirErro(campo, null);
    }
  }

  async function atualizar() {
    const modo = modoAtual();
    const corpo = { modo };
    for (const campo of ENTRADAS_DO_MODO[modo]) corpo[campo] = document.getElementById(campo).value;

    let dados;
    try {
      dados = await enviar(corpo);
    } catch (erro) {
      if (erro.name === "AbortError") return;
      mostrarSituacao(`<p class="aviso">${MENSAGEM_SEM_SERVIDOR}</p>`);
      return;
    }
    if (!dados) return;

    if (!dados.ok) {
      const erros = dados.erros || {};
      for (const campo of ENTRADAS_DO_MODO[modo]) {
        // Campo ainda vazio não é erro: é só um convite para preencher.
        const vazio = document.getElementById(campo).value.trim() === "";
        definirErro(campo, vazio ? null : erros[campo]);
      }
      limparResultados();
      const algumPreenchido = ENTRADAS_DO_MODO[modo].some((c) => document.getElementById(c).value.trim() !== "");
      mostrarSituacao(
        erros.geral
          ? `<p class="aviso">${escapar(erros.geral)}</p>`
          : algumPreenchido
            ? `<p class="vazio">Falta um valor válido. Confira os campos para calcular ${rotuloAlvo(modo)}.</p>`
            : `<p class="vazio">Informe dois valores para calcular o terceiro e verificar a rampa.</p>`
      );
      prepararDesenho(null, modo);
      return;
    }

    for (const campo of CAMPOS) definirErro(campo, null);
    preencherCarimbo(dados);
    preencherSituacao(dados);
    prepararDesenho(dados, modo);
  }

  function rotuloAlvo(modo) {
    return { inclinacao: "a inclinação", comprimento: "o comprimento", altura: "a altura" }[modo];
  }

  // ------------------------------------------------------------ carimbo e situação

  function preencherCarimbo(dados) {
    const saidas = {
      inclinacao: dados.valores.inclinacao.texto,
      razao: dados.razao,
      graus: dados.graus.texto,
      comprimento: dados.valores.comprimento.texto,
      altura: dados.valores.altura.texto,
      situacao: dados.verificacao.situacao,
    };
    for (const [chave, texto] of Object.entries(saidas)) {
      trocarTexto(carimbo.querySelector(`[data-saida="${chave}"]`), texto);
    }
    const selo = carimbo.querySelector('[data-saida="situacao"]');
    selo.className = dados.verificacao.conforme ? "conforme" : "nao-conforme";
  }

  function limparResultados() {
    for (const el of carimbo.querySelectorAll("[data-saida]")) {
      el.textContent = "—";
      el.className = el.classList.contains("valor") ? "valor" : "";
    }
  }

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
    const v = dados.verificacao;
    const ajuste = v.ajuste ? `<p><strong>Para ficar conforme:</strong> ${escapar(v.ajuste)}</p>` : "";
    mostrarSituacao(
      `<p><span class="selo ${v.conforme ? "conforme" : "nao-conforme"}">${v.situacao}</span></p>` +
        `<p><strong>Regra aplicada:</strong> ${escapar(v.regra)}.</p>` +
        `<p>${escapar(v.explicacao)}</p>` +
        ajuste +
        `<p class="ajuda">A verificação considera um único segmento, sem patamares, largura ou corrimãos.</p>`
    );
  }

  // ------------------------------------------------------------ desenho

  function prepararDesenho(dados, modo) {
    if (!dados) {
      estadoAnterior = null;
      desenhar(null);
      return;
    }
    rotulos = {
      modo,
      comprimento: dados.valores.comprimento.texto,
      altura: dados.valores.altura.texto,
      inclinacao: `${dados.valores.inclinacao.texto} (${dados.razao})`,
      graus: dados.graus.texto,
      conforme: dados.verificacao.conforme,
    };
    const novo = { c: dados.valores.comprimento.valor, h: dados.valores.altura.valor };
    animar("rampa", estadoAnterior, novo, desenhar);
    estadoAnterior = novo;
  }

  function cota45(x, y) {
    return svg("line", { x1: x - 5, y1: y + 5, x2: x + 5, y2: y - 5, class: "d-cota" });
  }

  function desenhar(estado) {
    camadas.replaceChildren();

    if (!estado) {
      desenho.setAttribute("viewBox", telaEstreita.matches ? "0 150 500 200" : "0 150 640 200");
      const ax = AREA.x;
      const ab = AREA.base;
      const bx = ax + (telaEstreita.matches ? 400 : AREA.larguraMax);
      const cy = ab - AREA.larguraMax * 0.07;
      camadas.append(
        svg("path", { d: `M${ax} ${ab} L${bx} ${ab} L${bx} ${cy} Z`, class: "d-lote-vazio" }),
        svg("text", { x: ax, y: ab + 44, class: "d-texto-vazio" }, "Informe dois valores para desenhar a rampa.")
      );
      return;
    }

    const { c, h } = estado;
    const estreita = telaEstreita.matches;
    const larguraMax = estreita ? 290 : AREA.larguraMax;
    const larguraFolha = estreita ? 500 : 640;
    const escala = Math.min(larguraMax / c, AREA.alturaMax / h);
    const A = { x: AREA.x, y: AREA.base };
    const B = { x: A.x + c * escala, y: A.y };
    const C = { x: B.x, y: A.y - h * escala };
    const theta = Math.atan2(h, c);
    const calc = rotulos.modo;

    // Linhas de referência da norma, saindo do pé da rampa
    const xFim = B.x + (estreita ? 84 : 96);
    const marcas = [];
    let topo = C.y - (estreita ? 30 : 0);
    for (const ref of referencias) {
      const inclin = ref.valor / 100;
      let xe = xFim;
      let ye = A.y - (xe - A.x) * inclin;
      if (ye < 12) {
        ye = 12;
        xe = A.x + (A.y - 12) / inclin;
      }
      camadas.append(
        svg("line", {
          x1: A.x, y1: A.y, x2: xe, y2: ye,
          class: `d-referencia${ref.valor === inclinacaoMaxima ? " d-referencia-max" : ""}`,
        })
      );
      marcas.push({ x: xe + 6, y: ye, texto: ref.texto });
      topo = Math.min(topo, ye);
    }
    // Afasta os rótulos de referência que ficariam colados
    marcas.sort((a, b) => b.y - a.y);
    for (let i = 1; i < marcas.length; i++) {
      const folga = estreita ? 22 : 16;
      if (marcas[i - 1].y - marcas[i].y < folga) marcas[i].y = marcas[i - 1].y - folga;
    }
    for (const m of marcas) {
      camadas.append(svg("text", { x: m.x, y: m.y + 4, class: "d-texto-sec" }, m.texto));
      topo = Math.min(topo, m.y - 8);
    }

    // Recorta a folha na altura do desenho: a proporção real deixa rampas
    // suaves muito baixas, e o espaço vazio acima não informa nada.
    const yTopo = Math.max(0, Math.min(topo - 34, A.y - 150));
    desenho.setAttribute("viewBox", `0 ${yTopo} ${larguraFolha} ${A.y + (estreita ? 72 : 62) - yTopo}`);

    // Pisos inferior e superior
    camadas.append(
      svg("line", { x1: A.x - 34, y1: A.y, x2: A.x, y2: A.y, class: "d-solo" }),
      svg("line", { x1: C.x, y1: C.y, x2: C.x + 56, y2: C.y, class: "d-solo" })
    );

    // Rampa em corte
    camadas.append(
      svg("path", { d: `M${A.x} ${A.y} L${B.x} ${B.y} L${C.x} ${C.y} Z`, fill: "url(#hachura-corte)" }),
      svg("path", { d: `M${A.x} ${A.y} L${B.x} ${B.y} L${C.x} ${C.y}`, class: "d-rampa-contorno" }),
      svg("line", { x1: A.x, y1: A.y, x2: C.x, y2: C.y, class: `d-rampa-piso${rotulos.conforme ? "" : " nao-conforme"}` })
    );

    // Cota horizontal (comprimento)
    const yc = A.y + (estreita ? 36 : 30);
    const classeC = calc === "comprimento" ? "d-cota d-cota-calc" : "d-cota";
    camadas.append(
      svg("line", { x1: A.x, y1: A.y + 6, x2: A.x, y2: yc + 6, class: "d-cota" }),
      svg("line", { x1: B.x, y1: B.y + 6, x2: B.x, y2: yc + 6, class: "d-cota" }),
      svg("line", { x1: A.x - 6, y1: yc, x2: B.x + 6, y2: yc, class: classeC }),
      cota45(A.x, yc),
      cota45(B.x, yc),
      svg("text", {
        x: (A.x + B.x) / 2, y: yc - 7, "text-anchor": "middle",
        class: `d-texto${calc === "comprimento" ? " d-texto-calc" : ""}`,
      }, rotulos.comprimento)
    );

    // Cota vertical (altura)
    const xv = B.x + 30;
    const classeH = calc === "altura" ? "d-cota d-cota-calc" : "d-cota";
    camadas.append(
      svg("line", { x1: B.x + 6, y1: B.y, x2: xv + 6, y2: B.y, class: "d-cota" }),
      svg("line", { x1: xv, y1: B.y + 6, x2: xv, y2: C.y - 6, class: classeH }),
      cota45(xv, B.y),
      cota45(xv, C.y),
      svg("text", {
        // Em tela estreita o texto sobe para cima da cota, longe dos rótulos da norma
        x: estreita ? xv : xv + 10,
        y: estreita ? C.y - 14 : (B.y + C.y) / 2 + 5,
        "text-anchor": estreita ? "middle" : "start",
        class: `d-texto${calc === "altura" ? " d-texto-calc" : ""}`,
      }, rotulos.altura)
    );

    // Ângulo no pé da rampa
    const raio = Math.min(64, (B.x - A.x) * 0.45);
    const fimArco = { x: A.x + raio * Math.cos(theta), y: A.y - raio * Math.sin(theta) };
    camadas.append(
      svg("path", { d: `M${A.x + raio} ${A.y} A${raio} ${raio} 0 0 0 ${fimArco.x} ${fimArco.y}`, class: "d-arco" })
    );
    // Rótulo do ângulo fora do corpo da rampa, logo acima do piso inclinado
    const dist = raio + 10;
    const gx = A.x + dist * Math.cos(theta) - 10 * Math.sin(theta);
    const gy = A.y - dist * Math.sin(theta) - 10 * Math.cos(theta);
    // Em tela estreita o ângulo fica só no quadro, para não disputar espaço
    if (!estreita) {
      camadas.append(svg("text", { x: gx, y: gy, "text-anchor": "middle", class: "d-texto-sec" }, rotulos.graus));
    }

    // Inclinação escrita ao longo do piso da rampa
    const mx = A.x + (C.x - A.x) * 0.58;
    const my = A.y + (C.y - A.y) * 0.58;
    const graus = (-theta * 180) / Math.PI;
    const deslocamento = 14;
    const tx = mx - deslocamento * Math.sin(theta);
    const ty = my - deslocamento * Math.cos(theta);
    camadas.append(
      svg("text", {
        x: tx, y: ty, "text-anchor": "middle",
        transform: `rotate(${graus} ${tx} ${ty})`,
        class: `d-texto${calc === "inclinacao" ? " d-texto-calc" : ""}`,
      }, `i = ${rotulos.inclinacao}`)
    );
  }

  // ------------------------------------------------------------ início

  const atualizarComAtraso = debounce(atualizar, 250);
  form.addEventListener("input", (e) => {
    if (e.target.name === "modo") {
      aplicarModo();
      atualizar();
      return;
    }
    atualizarComAtraso();
  });
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    atualizar();
  });

  telaEstreita.addEventListener("change", () => desenhar(estadoAnterior));
  aplicarModo();
  desenhar(null);
  if (CAMPOS.some((c) => document.getElementById(c).value)) atualizar();
})();
