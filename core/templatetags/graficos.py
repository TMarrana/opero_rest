"""
Gráficos gerados no servidor (Fase 15): sem biblioteca de BI e sem Node.
Uma série por gráfico, por isso sem legenda: o título diz o que é. O HTML
já traz tudo (valores em `data-*`, `title` e `aria-label`, e a tabela ao
lado); static/js/graficos.js acrescenta a dica que segue o rato, a mira da
linha, o realce da barra e as setas do teclado. Sem JS, fica a dica nativa.
Linguagem dos gráficos do ui-catalogue (Charts and Graphs): barras finas
arredondadas, grelha discreta com valores redondos, um resumo por baixo.
"""
from decimal import Decimal

from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

from core.formatos import euros, numero, preco

register = template.Library()

LARGURA, ALTURA = 480, 150
DIAS_SEMANA = ("Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom")


def _passo_redondo(bruto):
    """O passo da grelha arredondado a 1, 2, 2,5 ou 5 × 10ⁿ."""
    if bruto <= 0:
        return Decimal(1)
    ordem = Decimal(10) ** (len(str(int(bruto))) - 1) if bruto >= 1 else Decimal("0.1")
    for m in (1, 2, Decimal("2.5"), 5, 10):
        if bruto <= m * ordem:
            return m * ordem
    return 10 * ordem


def _euros_curto(valor):
    """Valor de eixo: sem cêntimos, e em milhares a partir de 10 000 (12 mil €)."""
    if valor >= 10000:
        return f"{numero(valor / 1000)} mil €"
    return f"{numero(valor.quantize(Decimal(1)))} €"


MESES = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")


def _colunas(pontos, rotulo, resumo, aria_dica):
    """O gráfico de colunas: `pontos` são dicionários com `valor` (Decimal),
    `rotulo` (o da dica, «Qua 18/11») e `eixo` (o texto por baixo, ou None).
    Cada coluna tem no máximo 24px, cantos de cima arredondados, e assenta na
    base; a grelha tem três ou quatro linhas com valores redondos. `resumo`
    são tuplos (rótulo, valor, nota) para a linha de números por baixo."""
    maximo = max(p["valor"] for p in pontos)
    passo = _passo_redondo(maximo / 3) if maximo > 0 else Decimal(1)
    topo = passo
    while topo < maximo:
        topo += passo
    n = len(pontos)

    grelha = []
    marca = Decimal(0)
    while marca <= topo:
        grelha.append(
            f'<div class="grafico-grelha" style="bottom: {float(marca / topo * 100):.2f}%">'
            f'<span class="grafico-eixo-y">{escape(_euros_curto(marca))}</span></div>'
        )
        marca += passo

    colunas, eixo = [], []
    for i, p in enumerate(pontos):
        altura = float(p["valor"] / topo * 100) if p["valor"] > 0 else 0
        valor_txt = euros(p["valor"])
        colunas.append(
            f'<div class="grafico-coluna" role="listitem" data-rotulo="{escape(p["rotulo"])}" data-valor="{escape(valor_txt)}" '
            f'title="{escape(p["rotulo"])}: {escape(valor_txt)}" aria-label="{escape(p["rotulo"])}: {escape(valor_txt)}">'
            f'<span class="grafico-barra" style="height: {altura:.2f}%; --i: {i}"></span></div>'
        )
        if p.get("eixo"):
            # Com muitas colunas, as das pontas encostam à borda; com poucas
            # (os meses), cada nome fica ao centro da sua coluna.
            if i == 0 and n > 12:
                posicao = "left: 0"
            elif i == n - 1 and n > 12:
                posicao = "right: 0"
            else:
                posicao = f"left: {(i + 0.5) / n * 100:.2f}%; transform: translateX(-50%)"
            eixo.append(f'<span class="absolute whitespace-nowrap" style="{posicao}">{escape(p["eixo"])}</span>')

    return "".join(
        [
            '<div class="grafico" data-grafico="barras">',
            '<div class="grafico-area">',
            "".join(grelha),
            f'<div class="grafico-barras" role="list" tabindex="0" aria-label="{escape(rotulo)}. {aria_dica}">',
            "".join(colunas),
            "</div></div>",
            f'<div class="grafico-eixo-x">{"".join(eixo)}</div>',
            '<dl class="grafico-resumo">',
            "".join(
                f'<div><dt>{escape(r)}</dt><dd>{escape(v)}</dd>'
                f'{f"<dd class=grafico-resumo-nota>{escape(nota)}</dd>" if nota else ""}</div>'
                for r, v, nota in resumo
            ),
            "</dl></div>",
        ]
    )


@register.simple_tag
def barras_por_dia(linhas, campo="total", rotulo="Vendas por dia"):
    """Colunas verticais, uma por dia. `linhas` são dicionários com `dia` e o
    valor em `campo` (como as de `sales.reports.por_dia`). Por baixo, o total,
    a média dos dias com vendas e o melhor dia."""
    valores = [(l["dia"], Decimal(l.get(campo) or 0)) for l in linhas]
    if not valores:
        return ""
    n = len(valores)
    pontos = [
        {
            "valor": v,
            "rotulo": f"{DIAS_SEMANA[d.weekday()]} {d:%d/%m}",
            "eixo": f"{d:%d/%m}" if i in (0, n - 1) or (n > 10 and d.day in (8, 15, 22)) else None,
        }
        for i, (d, v) in enumerate(valores)
    ]
    com_vendas = [(d, v) for d, v in valores if v > 0]
    total = sum((v for _, v in valores), Decimal(0))
    resumo = [("Total", euros(total), "")]
    if com_vendas:
        media = (total / len(com_vendas)).quantize(Decimal("0.01"))
        melhor_dia, melhor = max(com_vendas, key=lambda dv: dv[1])
        resumo.append(("Média por dia", euros(media), f"{len(com_vendas)} dia{'s' if len(com_vendas) != 1 else ''} com vendas"))
        resumo.append(("Melhor dia", euros(melhor), f"{DIAS_SEMANA[melhor_dia.weekday()]} {melhor_dia:%d/%m}"))
    return mark_safe(_colunas(pontos, rotulo, resumo, "Use as setas para ler cada dia."))


def _nome_mes(mes):
    return f"{MESES[mes.month - 1]}/{mes:%y}"


@register.simple_tag
def barras_por_mes(meses, rotulo="Vendas por mês"):
    """Colunas por mês (`sales.reports.por_mes`), com botões para ver os
    últimos 3 meses, os últimos 12 ou tudo (como os gráficos do ui-catalogue).
    Cada intervalo é um gráfico já pronto no HTML; o Alpine só mostra um."""
    if not meses:
        return ""
    n = len(meses)
    opcoes = [("3", "3 meses", 3)] if n > 3 else []
    if n > 12:
        opcoes.append(("12", "12 meses", 12))
    opcoes.append(("tudo", "Tudo", n))
    escolhido = "12" if n > 12 else "tudo"

    paineis = []
    for chave, _, k in opcoes:
        parte = meses[-k:]
        m = len(parte)
        # Com muitos meses, só janeiro e as pontas levam nome no eixo.
        pontos = [
            {
                "valor": v,
                "rotulo": f"{MESES[mes.month - 1]} de {mes:%Y}",
                "eixo": _nome_mes(mes) if m <= 12 or i in (0, m - 1) or mes.month == 1 else None,
            }
            for i, (mes, v) in enumerate(parte)
        ]
        total = sum((v for _, v in parte), Decimal(0))
        com_vendas = [(mes, v) for mes, v in parte if v > 0]
        resumo = [("Total", euros(total), f"{m} {'mês' if m == 1 else 'meses'}")]
        if com_vendas:
            melhor_mes, melhor = max(com_vendas, key=lambda mv: mv[1])
            resumo.append(("Média por mês", euros((total / len(com_vendas)).quantize(Decimal("0.01"))), ""))
            resumo.append(("Melhor mês", euros(melhor), f"{MESES[melhor_mes.month - 1]} de {melhor_mes:%Y}"))
        paineis.append(
            f'<div x-show="intervalo === \'{chave}\'"{"" if chave == escolhido else " x-cloak"}>'
            f'{_colunas(pontos, rotulo, resumo, "Use as setas para ler cada mês.")}</div>'
        )

    botoes = "".join(
        f'<button type="button" class="segmento" x-on:click="intervalo = \'{chave}\'" '
        f'x-bind:aria-pressed="intervalo === \'{chave}\'" aria-pressed="{"true" if chave == escolhido else "false"}">{nome}</button>'
        for chave, nome, _ in opcoes
    )
    return mark_safe(
        f'<div x-data="{{ intervalo: \'{escolhido}\' }}">'
        + (f'<div class="segmentos" role="group" aria-label="Intervalo">{botoes}</div>' if len(opcoes) > 1 else "")
        + f'<div class="mt-4">{"".join(paineis)}</div></div>'
    )


@register.simple_tag
def mapa_calor(mapa, rotulo="Vendas por dia da semana e hora"):
    """Mapa de calor dia da semana × hora (`sales.reports.mapa_semana`): uma
    só cor, do claro ao escuro. Cada célula tem a dica (dia, hora e valor) e o
    teclado percorre a grelha com as setas. Por baixo, a escala «Menos · Mais»."""
    if not mapa:
        return ""
    maximo = max((c["valor"] for l in mapa["linhas"] for c in l["celulas"]), default=Decimal(0))
    cabeca = "".join(f'<th scope="col" class="grafico-mapa-hora">{h:02d}</th>' for h in mapa["horas"])
    corpo = []
    for linha in mapa["linhas"]:
        celulas = []
        for c in linha["celulas"]:
            v = c["valor"]
            # Uma célula com vendas nunca fica quase branca: 15 % no mínimo.
            nivel = 0.15 + 0.85 * float(v / maximo) if v > 0 and maximo > 0 else 0
            estilo = f' style="--nivel: {nivel:.2f}"' if nivel else ""
            dica = f'{linha["dia"]} · {c["hora"]:02d}:00–{(c["hora"] + 1) % 24:02d}:00'
            celulas.append(
                f'<td class="grafico-celula{"" if nivel else " grafico-celula-vazia"}"{estilo} '
                f'data-rotulo="{escape(dica)}" data-valor="{escape(euros(v))}" title="{escape(dica)}: {escape(euros(v))}">'
                f'<span class="sr-only">{escape(dica)}: {escape(euros(v))}</span></td>'
            )
        corpo.append(
            f'<tr><th scope="row" class="grafico-mapa-dia">{escape(linha["dia"])}</th>{"".join(celulas)}'
            f'<td class="grafico-mapa-total">{escape(euros(linha["total"]))}</td></tr>'
        )
    escala = "".join(f'<span class="grafico-celula-escala" style="--nivel: {n}"></span>' for n in (0.15, 0.36, 0.58, 0.79, 1))
    return mark_safe(
        '<div class="grafico" data-grafico="mapa">'
        f'<div class="overflow-x-auto" tabindex="0" aria-label="{escape(rotulo)}. Use as setas para ler cada hora.">'
        '<table class="grafico-mapa">'
        f'<thead><tr><th><span class="sr-only">Dia</span></th>{cabeca}<th scope="col" class="grafico-mapa-hora pl-3 text-right">Total</th></tr></thead>'
        f'<tbody>{"".join(corpo)}</tbody></table></div>'
        f'<div class="mt-3 flex items-center justify-end gap-1.5 text-xs text-ardosia">Menos{escala}Mais</div>'
        "</div>"
    )


@register.simple_tag
def sparkline(pontos, formato="euros", rotulo="Tendência"):
    """Uma linha pequena de tendência, para um cartão ou uma célula: `pontos`
    são tuplos (dia, valor); os None ficam de fora. Sem eixos nem texto: o
    número grande está ao lado. Passar o rato mostra o dia e o valor."""
    pontos = [(d, Decimal(v)) for d, v in pontos if v is not None]
    if len(pontos) < 2:
        return ""
    largura, altura, folga = 200, 40, 4
    valores = [v for _, v in pontos]
    vmin, vmax = min(valores), max(valores)
    amplitude = (vmax - vmin) or Decimal(1)
    n = len(pontos)

    def xy(i, v):
        return folga + i / (n - 1) * (largura - 2 * folga), folga + float((vmax - v) / amplitude) * (altura - 2 * folga)

    pts = [xy(i, v) for i, (_, v) in enumerate(pontos)]
    caminho = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
    area = f"{caminho} L{pts[-1][0]:.1f},{altura} L{pts[0][0]:.1f},{altura} Z"
    fmt = {"euros": euros, "numero": numero}.get(formato, euros)
    marcas = []
    for i, ((x, y), (d, v)) in enumerate(zip(pts, pontos)):
        ultimo = i == n - 1
        marcas.append(
            f'<g class="grafico-ponto" data-x="{x:.1f}" data-y="{y:.1f}" data-valor="{escape(fmt(v))}" '
            f'data-rotulo="{DIAS_SEMANA[d.weekday()]} {d:%d/%m}">'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3 if ultimo else 0}" class="grafico-marca fill-floresta stroke-superficie" stroke-width="1.5"/></g>'
        )
    return mark_safe(
        '<div class="grafico grafico-spark" data-grafico="linha">'
        f'<svg viewBox="0 0 {largura} {altura}" class="grafico-svg block h-10 w-full overflow-visible" role="img" tabindex="0" '
        f'aria-label="{escape(rotulo)}: de {escape(fmt(valores[0]))} a {escape(fmt(valores[-1]))}. Use as setas para ler cada dia.">'
        f'<path d="{area}" class="grafico-area-linha fill-floresta" fill-opacity="0.08"/>'
        f'<path d="{caminho}" pathLength="1" fill="none" class="grafico-traco stroke-floresta" stroke-width="1.5" '
        'stroke-linejoin="round" stroke-linecap="round"/>'
        f'<line class="grafico-mira stroke-carvao" x1="0" x2="0" y1="0" y2="{altura}" stroke-width="1" '
        'vector-effect="non-scaling-stroke" stroke-opacity="0.3"/>'
        f'{"".join(marcas)}</svg></div>'
    )


@register.filter
def medida(valor, formato):
    """Um valor da Análise no formato da sua linha (`core.exports`)."""
    from attendance.templatetags.ponto import horas

    if valor is None:
        return "—"
    if formato == "euros":
        return euros(valor)
    if formato == "horas":
        return horas(valor)
    if formato == "pct":
        return f"{Decimal(valor).quantize(Decimal('0.1'))} %".replace(".", ",")
    return numero(valor)


@register.simple_tag
def linha_precos(pontos, unidade="", rotulo="Evolução do preço"):
    """Uma linha de preços no tempo: o x é a data, à escala; cada receção é um
    ponto com a dica (data, preço, fornecedor). `pontos` são tuplos (data,
    preço, fornecedor, ...), por data."""
    if not pontos:
        return ""
    datas = [p[0] for p in pontos]
    precos = [Decimal(p[1]) for p in pontos]
    d0, d1 = min(datas), max(datas)
    vmin, vmax = min(precos), max(precos)
    # Uma folga de 10 % em cima e em baixo, para a linha não colar às bordas.
    folga = (vmax - vmin) * Decimal("0.1") or (vmax * Decimal("0.1")) or Decimal(1)
    vmin, vmax = max(vmin - folga, Decimal(0)), vmax + folga
    # Mais larga do que as barras: ocupa a largura toda do cartão, e assim o
    # texto fica do mesmo tamanho.
    largura, altura = LARGURA * 2, ALTURA + 40
    # Sem texto no SVG: só uma folga em cima e em baixo para o anel dos pontos.
    topo, base = 10, 10
    esquerda, direita = 8, 8
    util_x = largura - esquerda - direita
    util_y = altura - topo - base
    dias = (d1 - d0).days or 1

    def xy(data, preco):
        x = esquerda + ((data - d0).days / dias * util_x if d1 != d0 else util_x / 2)
        y = topo + float((vmax - preco) / (vmax - vmin)) * util_y
        return x, y

    pts = [xy(d, p) for d, p in zip(datas, precos)]
    base_y = altura - base
    partes = [
        '<div class="grafico" data-grafico="linha">',
        f'<svg viewBox="0 0 {largura} {altura}" class="grafico-svg h-auto w-full" role="img" tabindex="0" '
        f'aria-label="{escape(rotulo)}. Use as setas para ler cada receção.">',
        # Grelha discreta a meio e no topo da zona útil; a base é a linha de baixo.
        f'<line x1="0" x2="{largura}" y1="{topo}" y2="{topo}" class="stroke-linha" stroke-width="1" vector-effect="non-scaling-stroke"/>',
        f'<line x1="0" x2="{largura}" y1="{topo + util_y / 2:.1f}" y2="{topo + util_y / 2:.1f}" class="stroke-linha" stroke-width="1" vector-effect="non-scaling-stroke"/>',
        f'<line x1="0" x2="{largura}" y1="{base_y}" y2="{base_y}" class="stroke-neutro-300" stroke-width="1" vector-effect="non-scaling-stroke"/>',
    ]
    # O texto fica em HTML, fora do SVG, para ter o tamanho do resto da página.
    partes.insert(1, f'<p class="font-dados text-xs text-ardosia">{escape(_extremos(precos))}</p>')
    if len(pts) > 1:
        caminho = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
        # A área por baixo da linha: a cor da série a 10 %, uma aguada.
        area = f"{caminho} L{pts[-1][0]:.1f},{base_y} L{pts[0][0]:.1f},{base_y} Z"
        partes.append(f'<path d="{area}" class="grafico-area-linha fill-floresta" fill-opacity="0.1"/>')
        partes.append(
            f'<path d="{caminho}" pathLength="1" fill="none" class="grafico-traco stroke-floresta" stroke-width="2" '
            'stroke-linejoin="round" stroke-linecap="round"/>'
        )
    # A mira: escondida até o rato (ou as setas) escolher um ponto.
    partes.append(
        f'<line class="grafico-mira stroke-carvao" x1="0" x2="0" y1="{topo}" y2="{base_y}" stroke-width="1" '
        'vector-effect="non-scaling-stroke" stroke-opacity="0.35"/>'
    )
    for (x, y), p in zip(pts, pontos):
        dica = f"{p[0]:%d/%m/%Y}: {preco(p[1])}{' / ' + unidade if unidade else ''} · {p[2]}"
        # Anel da cor da superfície à volta do ponto, e área de toque maior.
        partes.append(
            f'<g class="grafico-ponto" data-x="{x:.1f}" data-y="{y:.1f}" '
            f'data-valor="{escape(preco(p[1]) + (" / " + unidade if unidade else ""))}" '
            f'data-rotulo="{escape(f"{p[0]:%d/%m/%Y} · {p[2]}")}"><title>{escape(dica)}</title>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="12" fill="transparent"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="grafico-marca fill-floresta stroke-superficie" stroke-width="2"/></g>'
        )
    partes.append("</svg>")
    datas_html = f'<span class="absolute left-0">{d0:%d/%m/%Y}</span>'
    if d1 != d0:
        datas_html += f'<span class="absolute right-0">{d1:%d/%m/%Y}</span>'
    partes.append(f'<div class="font-dados relative h-4 text-xs text-ardosia">{datas_html}</div></div>')
    return mark_safe("".join(partes))


def _extremos(precos):
    if max(precos) == min(precos):
        return preco(max(precos))
    return f"{preco(max(precos))} máx. · {preco(min(precos))} mín."
