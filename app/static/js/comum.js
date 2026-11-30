/* arq-calc: utilitários compartilhados.
   A interface não calcula índices nem rampas: ela envia os campos para a API
   e desenha o que volta. */

"use strict";

const ArqCalc = (() => {
  const SVG_NS = "http://www.w3.org/2000/svg";
  const reduzirMovimento = window.matchMedia("(prefers-reduced-motion: reduce)");
  // Mesmo ponto de quebra do CSS em que a letra do desenho aumenta
  const telaEstreita = window.matchMedia("(max-width: 520px)");

  /** Atrasa a execução até a pessoa parar de digitar. */
  function debounce(funcao, espera = 250) {
    let temporizador;
    return (...args) => {
      clearTimeout(temporizador);
      temporizador = setTimeout(() => funcao(...args), espera);
    };
  }

  /**
   * Envia JSON para a API. Respostas antigas que chegam depois de uma mais
   * nova são descartadas, para o desenho não "voltar no tempo".
   */
  function criarCliente(url) {
    let ultima = 0;
    let controle = null;
    return async (corpo) => {
      const numero = ++ultima;
      if (controle) controle.abort();
      controle = new AbortController();
      const resposta = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(corpo),
        signal: controle.signal,
      });
      const dados = await resposta.json();
      if (numero !== ultima) return null;
      return dados;
    };
  }

  /** Cria um elemento SVG com atributos. */
  function svg(nome, atributos = {}, texto) {
    const el = document.createElementNS(SVG_NS, nome);
    for (const [chave, valor] of Object.entries(atributos)) {
      if (valor !== undefined && valor !== null) el.setAttribute(chave, valor);
    }
    if (texto !== undefined) el.textContent = texto;
    return el;
  }

  /** Mostra ou limpa a mensagem de erro de um campo. */
  function definirErro(campo, mensagem) {
    const input = document.getElementById(campo);
    const alvo = document.getElementById(`erro-${campo}`);
    if (!input || !alvo) return;
    if (mensagem) {
      input.setAttribute("aria-invalid", "true");
      alvo.textContent = mensagem;
    } else {
      input.removeAttribute("aria-invalid");
      alvo.textContent = "";
    }
  }

  /** Troca um texto e marca a célula que mudou. */
  function trocarTexto(el, texto) {
    if (!el || el.textContent === texto) return;
    el.textContent = texto;
    const celula = el.closest("td") || el;
    celula.classList.remove("atualizado");
    void celula.offsetWidth; // reinicia a animação
    celula.classList.add("atualizado");
  }

  const quadros = {};

  /**
   * Interpola de um estado numérico a outro e chama `desenhar` a cada quadro.
   * Uma nova animação no mesmo canal cancela a anterior. Com movimento
   * reduzido, desenha direto o estado final.
   */
  function animar(canal, de, para, desenhar, duracao = 220) {
    cancelAnimationFrame(quadros[canal]);
    if (!de || reduzirMovimento.matches) {
      desenhar(para);
      return;
    }
    const inicio = performance.now();
    const suavizar = (t) => 1 - Math.pow(1 - t, 3);
    function quadro(agora) {
      const t = Math.min(1, (agora - inicio) / duracao);
      const k = suavizar(t);
      const atual = {};
      for (const chave of Object.keys(para)) {
        const a = de[chave];
        const b = para[chave];
        atual[chave] = typeof a === "number" && typeof b === "number" ? a + (b - a) * k : b;
      }
      desenhar(atual);
      if (t < 1) quadros[canal] = requestAnimationFrame(quadro);
    }
    quadros[canal] = requestAnimationFrame(quadro);
  }

  const MENSAGEM_SEM_SERVIDOR =
    "Não foi possível falar com o servidor. Confira se o app está rodando com python run.py e tente de novo.";

  return { telaEstreita, debounce, criarCliente, svg, definirErro, trocarTexto, animar, MENSAGEM_SEM_SERVIDOR };
})();
