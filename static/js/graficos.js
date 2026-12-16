/* Camada interativa dos gráficos (core/templatetags/graficos.py).
   O HTML já traz os valores; aqui acrescenta-se, sem bibliotecas:
   - barras: a coluna sob o rato fica realçada, as outras esbatem, e a dica
     segue-a (valor primeiro, a data por baixo);
   - linha: uma mira vertical que salta para a receção mais próxima do rato;
   - teclado: com o gráfico em foco, as setas, Home e End percorrem os pontos,
     e um anúncio para leitores de ecrã lê o valor;
   - números [data-contar]: contam até ao valor quando aparecem no ecrã.
   Sem JS fica a dica nativa (title) e a tabela com os números. */
(function () {
  "use strict";

  var semMovimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function criar(tag, classe, pai) {
    var el = document.createElement(tag);
    if (classe) el.className = classe;
    if (pai) pai.appendChild(el);
    return el;
  }

  // A dica e o anúncio: uma de cada por gráfico. Texto sempre por textContent.
  function prepararDica(grafico) {
    var dica = criar("div", "grafico-dica", grafico);
    dica.setAttribute("aria-hidden", "true");
    var valor = criar("strong", "grafico-dica-valor", dica);
    var rotulo = criar("span", "grafico-dica-rotulo", dica);
    var anuncio = criar("div", "sr-only", grafico);
    anuncio.setAttribute("aria-live", "polite");
    return {
      mostrar: function (v, r, x, y, porTeclado) {
        valor.textContent = v;
        rotulo.textContent = r;
        dica.classList.add("visivel");
        // Centrada no ponto, mas sem sair do cartão.
        var largura = dica.offsetWidth, max = grafico.clientWidth;
        var esquerda = Math.min(Math.max(x - largura / 2, 0), Math.max(max - largura, 0));
        dica.style.left = esquerda + "px";
        dica.style.top = y + "px";
        if (porTeclado) anuncio.textContent = r + ": " + v;
      },
      esconder: function () {
        dica.classList.remove("visivel");
      },
    };
  }

  function teclado(alvo, total, mover) {
    alvo.addEventListener("keydown", function (e) {
      var atual = alvo._indice == null ? -1 : alvo._indice;
      var novo = null;
      if (e.key === "ArrowRight" || e.key === "ArrowUp") novo = Math.min(atual + 1, total - 1);
      else if (e.key === "ArrowLeft" || e.key === "ArrowDown") novo = Math.max(atual - 1, 0);
      else if (e.key === "Home") novo = 0;
      else if (e.key === "End") novo = total - 1;
      if (novo === null) return;
      e.preventDefault();
      mover(novo, true);
    });
  }

  function barras(grafico) {
    var lista = grafico.querySelector(".grafico-barras");
    var colunas = Array.prototype.slice.call(grafico.querySelectorAll(".grafico-coluna"));
    if (!lista || !colunas.length) return;
    colunas.forEach(function (c) { c.removeAttribute("title"); });
    var dica = prepararDica(grafico);

    function ativar(i, porTeclado) {
      lista._indice = i;
      colunas.forEach(function (c, j) { c.classList.toggle("ativa", j === i); });
      lista.classList.add("tem-ativa");
      var c = colunas[i], barra = c.firstElementChild;
      var g = grafico.getBoundingClientRect(), r = c.getBoundingClientRect();
      // Pela altura final da barra (o style), não pelo retângulo: durante a
      // animação de entrada a barra ainda está a crescer.
      var topo = r.bottom - (r.height * (parseFloat(barra.style.height) || 0)) / 100 - g.top;
      dica.mostrar(c.dataset.valor, c.dataset.rotulo, r.left - g.left + r.width / 2, topo - 8, porTeclado);
    }
    function limpar() {
      lista._indice = null;
      lista.classList.remove("tem-ativa");
      colunas.forEach(function (c) { c.classList.remove("ativa"); });
      dica.esconder();
    }

    lista.addEventListener("pointermove", function (e) {
      var c = e.target.closest(".grafico-coluna");
      if (c) ativar(colunas.indexOf(c), false);
    });
    lista.addEventListener("pointerleave", function () { if (document.activeElement !== lista) limpar(); });
    lista.addEventListener("blur", limpar);
    teclado(lista, colunas.length, ativar);
  }

  function linha(grafico) {
    var svg = grafico.querySelector("svg");
    var pontos = Array.prototype.slice.call(grafico.querySelectorAll(".grafico-ponto"));
    var mira = grafico.querySelector(".grafico-mira");
    if (!svg || !pontos.length) return;
    pontos.forEach(function (p) {
      var t = p.querySelector("title");
      if (t) t.remove();
    });
    var xs = pontos.map(function (p) { return parseFloat(p.dataset.x); });
    var dica = prepararDica(grafico);

    function ativar(i, porTeclado) {
      svg._indice = i;
      var p = pontos[i];
      pontos.forEach(function (q, j) { q.classList.toggle("ativo", j === i); });
      mira.setAttribute("x1", p.dataset.x);
      mira.setAttribute("x2", p.dataset.x);
      grafico.classList.add("mira-visivel");
      var g = grafico.getBoundingClientRect(), m = p.querySelector(".grafico-marca").getBoundingClientRect();
      dica.mostrar(p.dataset.valor, p.dataset.rotulo, m.left - g.left + m.width / 2, m.top - g.top - 10, porTeclado);
    }
    function limpar() {
      svg._indice = null;
      grafico.classList.remove("mira-visivel");
      pontos.forEach(function (q) { q.classList.remove("ativo"); });
      dica.esconder();
    }

    // A mira encontra o X: a receção mais próxima do rato, sem ter de acertar no ponto.
    svg.addEventListener("pointermove", function (e) {
      var ctm = svg.getScreenCTM();
      if (!ctm) return;
      var pt = svg.createSVGPoint();
      pt.x = e.clientX;
      pt.y = e.clientY;
      var x = pt.matrixTransform(ctm.inverse()).x;
      var melhor = 0;
      xs.forEach(function (v, i) { if (Math.abs(v - x) < Math.abs(xs[melhor] - x)) melhor = i; });
      ativar(melhor, false);
    });
    svg.addEventListener("pointerleave", function () { if (document.activeElement !== svg) limpar(); });
    svg.addEventListener("blur", limpar);
    teclado(svg, pontos.length, ativar);
  }

  // Mapa de calor: a célula sob o rato ganha um contorno e a dica; com o
  // mapa em foco, as setas andam pelas horas (←→) e pelos dias (↑↓).
  function mapa(grafico) {
    var caixa = grafico.querySelector("[tabindex]");
    var linhas = Array.prototype.slice.call(grafico.querySelectorAll("tbody tr")).map(function (tr) {
      return Array.prototype.slice.call(tr.querySelectorAll(".grafico-celula"));
    });
    if (!caixa || !linhas.length || !linhas[0].length) return;
    linhas.forEach(function (l) { l.forEach(function (c) { c.removeAttribute("title"); }); });
    var dica = prepararDica(grafico);
    var atual = null;

    function ativar(lin, col, porTeclado) {
      if (atual) atual.classList.remove("ativa");
      atual = linhas[lin][col];
      atual.classList.add("ativa");
      caixa._pos = [lin, col];
      // Com as setas, só a tabela anda na horizontal (scrollIntoView mexia
      // também nos contentores da página).
      if (porTeclado) {
        var cx = caixa.getBoundingClientRect(), cr = atual.getBoundingClientRect();
        if (cr.left < cx.left) caixa.scrollLeft -= cx.left - cr.left + 8;
        else if (cr.right > cx.right) caixa.scrollLeft += cr.right - cx.right + 8;
      }
      var g = grafico.getBoundingClientRect(), r = atual.getBoundingClientRect();
      dica.mostrar(atual.dataset.valor, atual.dataset.rotulo, r.left - g.left + r.width / 2, r.top - g.top - 6, porTeclado);
    }
    function limpar() {
      if (atual) atual.classList.remove("ativa");
      atual = null;
      caixa._pos = null;
      dica.esconder();
    }
    caixa.addEventListener("pointermove", function (e) {
      var c = e.target.closest(".grafico-celula");
      if (!c) return;
      linhas.forEach(function (l, i) {
        var j = l.indexOf(c);
        if (j >= 0) ativar(i, j, false);
      });
    });
    caixa.addEventListener("pointerleave", function () { if (document.activeElement !== caixa) limpar(); });
    caixa.addEventListener("blur", limpar);
    caixa.addEventListener("keydown", function (e) {
      var p = caixa._pos || [0, -1];
      var lin = p[0], col = p[1];
      var colunas = linhas[0].length;
      if (e.key === "ArrowRight") col = Math.min(col + 1, colunas - 1);
      else if (e.key === "ArrowLeft") col = Math.max(col - 1, 0);
      else if (e.key === "ArrowDown") lin = Math.min(lin + 1, linhas.length - 1);
      else if (e.key === "ArrowUp") lin = Math.max(lin - 1, 0);
      else if (e.key === "Home") col = 0;
      else if (e.key === "End") col = colunas - 1;
      else return;
      e.preventDefault();
      ativar(lin, Math.max(col, 0), true);
    });
  }

  // Números que contam até ao valor. No fim volta o texto do servidor, para o
  // formato ficar exatamente o mesmo (1 234,50 €).
  function formatar(valor, casas) {
    var partes = Math.abs(valor).toFixed(casas).split(".");
    partes[0] = partes[0].replace(/\B(?=(\d{3})+(?!\d))/g, " ");
    return (valor < 0 ? "-" : "") + partes.join(",");
  }

  function contar(el) {
    var final = el.textContent;
    var alvo = parseFloat(el.dataset.contar);
    if (!isFinite(alvo) || semMovimento) return;
    var casas = (el.dataset.contar.split(".")[1] || "").length ? 2 : 0;
    var sufixo = /€\s*$/.test(final) ? " €" : "";
    var inicio = null, duracao = 900;
    el.style.minWidth = el.offsetWidth + "px";
    // Rede de segurança: se o browser não chegar a animar (separador em
    // segundo plano, poupança de energia), o valor certo volta na mesma.
    function acabar() {
      el.textContent = final;
      el.style.minWidth = "";
    }
    setTimeout(acabar, duracao + 300);
    function passo(t) {
      if (inicio === null) inicio = t;
      var k = Math.min((t - inicio) / duracao, 1);
      var suave = 1 - Math.pow(1 - k, 3);
      el.textContent = formatar(alvo * suave, casas) + sufixo;
      if (k < 1) requestAnimationFrame(passo);
      else acabar();
    }
    requestAnimationFrame(passo);
  }

  function iniciar(raiz) {
    raiz.querySelectorAll("[data-grafico]").forEach(function (g) {
      if (g.dataset.pronto) return;
      g.dataset.pronto = "1";
      if (g.dataset.grafico === "barras") barras(g);
      else if (g.dataset.grafico === "linha") linha(g);
      else if (g.dataset.grafico === "mapa") mapa(g);
    });
    var numeros = raiz.querySelectorAll("[data-contar]:not([data-contado])");
    if (!numeros.length) return;
    if (!("IntersectionObserver" in window)) return;
    var obs = new IntersectionObserver(function (entradas) {
      entradas.forEach(function (e) {
        if (!e.isIntersecting) return;
        obs.unobserve(e.target);
        contar(e.target);
      });
    });
    numeros.forEach(function (n) {
      n.dataset.contado = "1";
      obs.observe(n);
    });
  }

  document.addEventListener("DOMContentLoaded", function () { iniciar(document); });
  document.addEventListener("htmx:afterSwap", function (e) { iniciar(e.target); });
})();
