# -*- coding: utf-8 -*-
import hashlib
import random
import re
from typing import Dict, List


def _upper_preserving_latex(text: str) -> str:
    """Converte texto visível para CAIXA ALTA preservando blocos $...$ e comandos LaTeX (\\comando{...})."""
    # Divide em blocos matemáticos ($...$ ou $$...$$) e comandos LaTeX (\cmd)
    tokens = re.split(
        r"(\$\$.*?\$\$|(?<!\\)\$.*?(?<!\\)\$|\\rule\{[^}]*\}\{[^}]*\}|\\(?:vspace|hspace)\{[^}]*\}|\\[A-Za-z@]+\*?(?:\[[^\]]*\])?)",
        text,
        flags=re.DOTALL,
    )
    result = []
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("$") or tok.startswith("\\"):
            result.append(tok)
        else:
            result.append(tok.upper())
    return "".join(result)


def sanitize_latex_text(text: str, caixa_alta: bool = False) -> str:
    """Sanitiza texto para pdflatex com proteção para lacunas, underscores, símbolos Unicode, negrito **...** e CAIXA ALTA."""
    if not text:
        return ""
    s = str(text).strip()

    # 1. Protege valores monetários R$
    s = re.sub(r"(?<!\\)R\s*\$", r"R\\$", s)

    # 2. Mapeamento Unicode seguro para pdflatex (latin1 / T1)
    unicode_map = {
        "×": r"\times ",
        "÷": r"\div ",
        "−": "-",
        "–": "--",
        "—": "---",
        "“": "``",
        "”": "''",
        "‘": "`",
        "’": "'",
        "…": r"\ldots ",
        "²": "^2",
        "³": "^3",
        "°": r"^\circ ",
        "≤": r"\leq ",
        "≥": r"\geq ",
        "≠": r"\neq ",
        "≈": r"\approx ",
        "π": r"\pi ",
        "→": r"\rightarrow ",
        "←": r"\leftarrow ",
        "↔": r"\leftrightarrow ",
        "⇒": r"\Rightarrow ",
        "•": "-",
        "€": "EUR ",
        # IPA fonético
        "ʃ": "ch",
        "ʒ": "j",
        "ʎ": "lh",
        "ɲ": "nh",
        "ɾ": "r",
        "ʁ": "rr",
        "ɛ": "é",
        "ɔ": "ó",
        "ə": "e",
        "ɐ": "a",
        "ɪ": "i",
        "ʊ": "u",
        "æ": "ae",
        "ʌ": "a",
        "θ": "th",
        "ð": "dh",
        "ŋ": "ng",
        "ˈ": "'",
        "ˌ": ",",
        "ː": ":",
    }
    for ch, rep in unicode_map.items():
        s = s.replace(ch, rep)

    s = "".join(c for c in s if ord(c) <= 255)

    # 3. Balanceia $ soltos
    dollars = list(re.finditer(r"(?<!\\)\$", s))
    if len(dollars) % 2 == 1:
        pos = dollars[-1].start()
        s = s[:pos] + s[pos + 1 :]

    # 4. Divide preservando blocos matemáticos válidos
    parts = re.split(r"(\$\$.*?\$\$|(?<!\\)\$.*?(?<!\\)\$)", s, flags=re.DOTALL)
    brace_arg = r"\{(?:[^{}]|\{[^{}]*\})*\}"
    opt_arg = r"(?:\s*\[[^\]]*\])?"
    math_token_re = re.compile(
        rf"(?:[A-Za-z0-9)\]]+(?:\s*\^\s*(?:{brace_arg}|\\[A-Za-z]+|[A-Za-z0-9+\-]+)|\s*_\s*(?:{brace_arg}|[0-9]+))+"
        rf"|\\(?:d?frac|sqrt|times|div|cdot|pi|pm|leq|geq|neq|approx|angle|triangle|overline|widehat|sin|cos|tan|rightarrow|leftarrow|leftrightarrow|Rightarrow)\b{opt_arg}(?:\s*{brace_arg})*)"
    )

    def _blank_rule(m: re.Match) -> str:
        width = min(3.8, max(2.2, len(m.group(0)) * 0.35))
        return f"\\rule{{{width:.1f}cm}}{{0.5pt}}"

    out = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            out.append(part)
        else:
            p = re.sub(r"(?<!\\)%", r"\\%", part)
            p = re.sub(r"(?<!\\)&", r"\\&", p)
            p = re.sub(r"(?<!\\)#", r"\\#", p)
            # Converte **texto** em \textbf{texto} (ótimo para TDAH)
            p = re.sub(r"\*\*([^*]+?)\*\*", r"\\textbf{\1}", p)
            # Lacunas com 2+ underscores viram linha de preenchimento larga
            p = re.sub(r"(?<!\\)_{2,}", _blank_rule, p)
            # Envolve tokens matemáticos legítimos
            p = math_token_re.sub(lambda m: f"${m.group(0)}$", p)
            # Escapa qualquer _ ou ^ solto fora de $...$
            subparts = re.split(r"((?<!\\)\$.*?(?<!\\)\$)", p, flags=re.DOTALL)
            fixed_sub = []
            for sidx, sp in enumerate(subparts):
                if sidx % 2 == 1:
                    fixed_sub.append(sp)
                else:
                    sp = re.sub(r"(?<!\\)_", r"\\_", sp)
                    sp = re.sub(r"(?<!\\)\^", r"\\^{}", sp)
                    fixed_sub.append(sp)
            joined = "".join(fixed_sub)
            if caixa_alta:
                joined = _upper_preserving_latex(joined)
            out.append(joined)
    return "".join(out)


def clean_visual_latex(visual: str) -> str:
    v = (visual or "").strip()
    if not v:
        return ""
    v = re.sub(r"^\\begin\{center\}\s*", "", v)
    v = re.sub(r"\s*\\end\{center\}$", "", v)
    return v.strip()


def format_paragraphs_latex(text: str, caixa_alta: bool = False) -> str:
    paras = [p.strip() for p in re.split(r"\n\s*\n|\n", text or "") if p.strip()]
    return "\n\n\\vspace{0.18cm}\n".join(sanitize_latex_text(p, caixa_alta=caixa_alta) for p in paras)


def _deterministic_shuffle_indices(n: int, seed_str: str) -> List[int]:
    """Embaralha índices garantindo que nem todos fiquem na mesma posição original (quando n > 1)."""
    idxs = list(range(n))
    if n <= 1:
        return idxs
    seed = int(hashlib.md5(seed_str.encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed)
    for _ in range(10):
        rng.shuffle(idxs)
        if any(idxs[i] != i for i in range(n)):
            break
    return idxs


def _font_preamble(tamanho_fonte: str, tipo_fonte: str, espacamento: str) -> str:
    size_map = {"11pt": "11pt", "12pt": "12pt", "14pt": "14pt", "17pt": "17pt"}
    doc_size = size_map.get(tamanho_fonte, "12pt")

    if tipo_fonte == "serif":
        font_block = r"\usepackage{lmodern}"
    elif tipo_fonte == "espacada":
        font_block = (
            r"\usepackage[scaled=0.98]{helvet}" + "\n"
            r"\renewcommand{\familydefault}{\sfdefault}"
        )
    else:  # sans (padrão inclusivo)
        font_block = (
            r"\usepackage[scaled=0.95]{helvet}" + "\n"
            r"\renewcommand{\familydefault}{\sfdefault}"
        )

    if tipo_fonte == "espacada":
        lead = "1.48"
        parskip = "0.50em"
    elif espacamento == "amplo":
        lead = "1.38"
        parskip = "0.42em"
    else:
        lead = "1.20"
        parskip = "0.28em"

    return (
        f"\\documentclass[{doc_size},a4paper]{{extarticle}}\n"
        r"\usepackage[utf8]{inputenc}" + "\n"
        r"\usepackage[T1]{fontenc}" + "\n"
        r"\usepackage[brazil]{babel}" + "\n"
        f"{font_block}\n"
        r"\usepackage{amsmath,amssymb}" + "\n"
        r"\usepackage{graphicx}" + "\n"
        r"\usepackage{geometry}" + "\n"
        r"\usepackage{enumitem}" + "\n"
        r"\usepackage{xcolor}" + "\n"
        r"\usepackage[most]{tcolorbox}" + "\n"
        r"\usepackage{tikz}" + "\n"
        r"\usetikzlibrary{shapes.geometric,angles,quotes,calc,positioning,arrows.meta}" + "\n"
        r"\usepackage{array}" + "\n"
        r"\usepackage{tabularx}" + "\n"
        r"\usepackage{fancyhdr}" + "\n"
        r"\geometry{a4paper, left=1.7cm, right=1.7cm, top=1.6cm, bottom=1.8cm}" + "\n"
        f"\\linespread{{{lead}}}\n"
        f"\\setlength{{\\parskip}}{{{parskip}}}\n"
        r"\setlength{\parindent}{0pt}" + "\n"
    )


def build_config_cabecalho(
    escola_nome: str,
    logo_filename: str,
    professor_nome: str,
    ano_serie: str,
    disciplina: str,
    titulo_atividade: str,
    instrucoes: str,
    estudante_nome: str = "",
    caixa_alta: bool = False,
) -> str:
    lbl_prof = "PROFESSOR(A):" if caixa_alta else "Professor(a):"
    lbl_disc = "DISCIPLINA:" if caixa_alta else "Disciplina:"
    lbl_ano = "ANO/TURMA:" if caixa_alta else "Ano/Turma:"
    lbl_nome = "NOME:" if caixa_alta else "Nome:"
    lbl_data = "DATA:" if caixa_alta else "Data:"
    lbl_orient = "COMO FAZER ESTA ATIVIDADE:" if caixa_alta else "Orientações:"

    nome_val = (
        sanitize_latex_text(estudante_nome, caixa_alta=caixa_alta)
        if estudante_nome.strip()
        else r"\rule{8.5cm}{0.5pt}"
    )

    tpl = r"""% Cabeçalho acessível gerado automaticamente
\newcommand{\escolaLogo}{__LOGO__}
\newcommand{\nomeEscola}{__ESCOLA__}
\newcommand{\nomeProfessor}{__PROF__}
\newcommand{\anoSerie}{__ANO__}
\newcommand{\nomeDisciplina}{__DISC__}
\newcommand{\tituloAtividade}{__TITULO__}
\newcommand{\textoInstrucoes}{__INSTR__}

\newcommand{\cabecalhoAdaptado}{%
    \begin{tcolorbox}[
        colback=white,
        colframe=corPrimaria,
        boxrule=1.2pt,
        arc=5pt,
        left=8pt, right=8pt, top=6pt, bottom=6pt
    ]
    \begin{minipage}{0.16\textwidth}
        \centering
        \IfFileExists{\escolaLogo}{\includegraphics[width=2.1cm,height=2.1cm,keepaspectratio]{\escolaLogo}}{%
            \begin{tikzpicture}
                \draw[thick, corPrimaria] (0,0) rectangle (1.8,1.8);
                \node at (0.9,0.9) {\small ESCOLA};
            \end{tikzpicture}%
        }
    \end{minipage}%
    \hfill
    \begin{minipage}{0.82\textwidth}
        \textbf{\nomeEscola}\\[3pt]
        \textbf{__LBL_PROF__} \nomeProfessor \quad | \quad \textbf{__LBL_DISC__} \nomeDisciplina\\[3pt]
        \textbf{__LBL_ANO__} \anoSerie \quad | \quad \textbf{__LBL_DATA__} \rule{2.8cm}{0.5pt}\\[5pt]
        \textbf{__LBL_NOME__} __NOME_VAL__
    \end{minipage}
    \end{tcolorbox}

    \vspace{0.25cm}
    \begin{center}
        {\Large \bfseries \color{corPrimaria} \tituloAtividade}
    \end{center}
    \vspace{0.15cm}
    \begin{tcolorbox}[
        colback=corFundoSuave,
        colframe=corPrimaria!50,
        boxrule=0.8pt,
        arc=4pt,
        left=8pt, right=8pt, top=5pt, bottom=5pt
    ]
        \textbf{__LBL_ORIENT__} \textoInstrucoes
    \end{tcolorbox}
    \vspace{0.35cm}
}
"""
    replacements = {
        "__LOGO__": logo_filename,
        "__ESCOLA__": sanitize_latex_text(escola_nome, caixa_alta=caixa_alta),
        "__PROF__": sanitize_latex_text(professor_nome, caixa_alta=caixa_alta),
        "__ANO__": sanitize_latex_text(ano_serie, caixa_alta=caixa_alta),
        "__DISC__": sanitize_latex_text(disciplina, caixa_alta=caixa_alta),
        "__TITULO__": sanitize_latex_text(titulo_atividade, caixa_alta=caixa_alta),
        "__INSTR__": sanitize_latex_text(instrucoes, caixa_alta=caixa_alta),
        "__LBL_PROF__": lbl_prof,
        "__LBL_DISC__": lbl_disc,
        "__LBL_ANO__": lbl_ano,
        "__LBL_NOME__": lbl_nome,
        "__LBL_DATA__": lbl_data,
        "__LBL_ORIENT__": lbl_orient,
        "__NOME_VAL__": nome_val,
    }
    for k, v in replacements.items():
        tpl = tpl.replace(k, v)
    return tpl


def _render_question_body(
    q: dict,
    idx: int,
    caixa_alta: bool = False,
    mostrar_bncc: bool = False,
    mostrar_checklist: bool = True,
) -> str:
    tipo = q.get("tipo", "objetiva_adaptada")
    comando = sanitize_latex_text(q.get("comando_curto", ""), caixa_alta=caixa_alta)
    enunc = sanitize_latex_text(q.get("enunciado", ""), caixa_alta=caixa_alta)
    dica = sanitize_latex_text(q.get("dica", ""), caixa_alta=caixa_alta)
    hab = sanitize_latex_text(q.get("habilidade", ""), caixa_alta=False)
    ref_id = sanitize_latex_text(q.get("texto_ref_id", ""), caixa_alta=caixa_alta)
    visual = clean_visual_latex(q.get("visual_latex", ""))

    lbl_ativ = f"ATIVIDADE {idx}" if caixa_alta else f"Atividade {idx}"
    if comando:
        box_title = f"{lbl_ativ} --- {comando}"
    else:
        box_title = lbl_ativ
    if mostrar_bncc and hab:
        box_title += f" ({hab})"

    lines = [
        r"\begin{tcolorbox}[",
        r"  breakable,",
        r"  colback=white,",
        r"  colframe=corPrimaria!75,",
        r"  colbacktitle=corPrimaria,",
        r"  coltitle=white,",
        r"  fonttitle=\bfseries,",
        f"  title={{{box_title}}},",
        r"  boxrule=1pt,",
        r"  arc=5pt,",
        r"  left=10pt, right=10pt, top=8pt, bottom=8pt",
        r"]",
    ]

    if ref_id:
        lbl_ref = "CONSULTE:" if caixa_alta else "Consulte:"
        lines.append(f"\\textbf{{\\color{{corPrimaria}} {lbl_ref} {ref_id}}}\\\\[4pt]")

    lines.append(f"{enunc}\n")

    if dica:
        lbl_dica = "DICA:" if caixa_alta else "Dica:"
        lines.append(
            r"\vspace{0.18cm}" + "\n"
            r"\begin{tcolorbox}[colback=corDicaBg, colframe=corDicaBorda, boxrule=0.7pt, arc=3pt, left=7pt, right=7pt, top=4pt, bottom=4pt]" + "\n"
            f"\\textbf{{{lbl_dica}}} {dica}\n"
            r"\end{tcolorbox}"
        )

    if visual:
        lines.append(
            "\n\\vspace{0.22cm}\n\\begin{center}\n"
            + visual
            + "\n\\end{center}\n\\vspace{0.18cm}\n"
        )

    # Renderização específica por formato intuitivo
    if tipo == "objetiva_adaptada":
        alts = q.get("alternativas") or []
        if alts:
            lines.append(r"\vspace{0.2cm}")
            lines.append(r"\begin{itemize}[leftmargin=1.1cm, itemsep=8pt, label={\fbox{\rule{0pt}{0.32cm}\hspace{0.32cm}}}]")
            for a in alts:
                lines.append(f"  \\item {sanitize_latex_text(a, caixa_alta=caixa_alta)}")
            lines.append(r"\end{itemize}")

    elif tipo == "ligar_colunas":
        pares = q.get("pares_ligar") or []
        if pares:
            n = len(pares)
            perm = _deterministic_shuffle_indices(n, f"{idx}-{enunc[:30]}")
            lbl_instr_lig = (
                "TRACE UMA LINHA LIGANDO CADA BOLINHA DA ESQUERDA À RESPOSTA CERTA NA DIREITA:"
                if caixa_alta
                else "Trace uma linha ligando cada bolinha da esquerda à resposta certa na direita:"
            )
            lines.append(f"\n\\vspace{{0.18cm}}\n{{\\small \\color{{corPrimaria}} \\textbf{{{lbl_instr_lig}}}}}\n\\vspace{{0.25cm}}\n")
            lines.append(r"\renewcommand{\arraystretch}{1.85}")
            lines.append(r"\begin{tabularx}{\linewidth}{@{} >{\raggedright\arraybackslash}p{0.38\linewidth} c p{0.14\linewidth} c >{\raggedright\arraybackslash}X @{}}")
            for i in range(n):
                esq = sanitize_latex_text(pares[i].get("esquerda", ""), caixa_alta=caixa_alta)
                dir_txt = sanitize_latex_text(pares[perm[i]].get("direita", ""), caixa_alta=caixa_alta)
                lines.append(
                    f"  \\fbox{{\\parbox[c]{{0.94\\linewidth}}{{\\strut {esq}}}}} & "
                    f"{{\\Large $\\bullet$}} & & {{\\Large $\\bullet$}} & "
                    f"\\fbox{{\\parbox[c]{{0.94\\linewidth}}{{\\strut {dir_txt}}}}} \\\\[6pt]"
                )
            lines.append(r"\end{tabularx}")
            lines.append(r"\renewcommand{\arraystretch}{1.0}")

    elif tipo == "completar_banco":
        banco = q.get("banco_palavras") or []
        frases = q.get("frases_lacunas") or []
        if banco:
            lbl_banco = "BANCO DE PALAVRAS:" if caixa_alta else "Banco de Palavras:"
            badges = " \\quad ".join(
                f"\\fbox{{\\strut\\;\\textbf{{{sanitize_latex_text(w, caixa_alta=caixa_alta)}}}\\;}}"
                for w in banco
            )
            lines.append(
                "\n\\vspace{0.2cm}\n"
                r"\begin{tcolorbox}[colback=corFundoSuave, colframe=corPrimaria!60, boxrule=0.8pt, arc=4pt, left=8pt, right=8pt, top=6pt, bottom=6pt]" + "\n"
                f"\\textbf{{{lbl_banco}}}\\\\[6pt]\n"
                f"\\centering {badges}\n"
                r"\end{tcolorbox}"
            )
        if frases:
            lines.append(r"\vspace{0.2cm}")
            lines.append(r"\begin{enumerate}[label=\textbf{\alph*)}, leftmargin=0.9cm, itemsep=10pt]")
            for fr in frases:
                lines.append(f"  \\item {sanitize_latex_text(fr, caixa_alta=caixa_alta)}")
            lines.append(r"\end{enumerate}")

    elif tipo == "vf_visual":
        afirms = q.get("afirmacoes_vf") or []
        if afirms:
            lbl_v = "V"
            lbl_f = "F"
            lines.append(r"\vspace{0.2cm}")
            lines.append(r"\begin{enumerate}[label=\textbf{\arabic*.}, leftmargin=0.8cm, itemsep=10pt]")
            for af in afirms:
                txt = sanitize_latex_text(af.get("afirmacao", ""), caixa_alta=caixa_alta)
                lines.append(
                    f"  \\item {txt}\\\\[4pt]\n"
                    f"  \\fbox{{\\rule{{0pt}}{{0.32cm}}\\hspace{{0.32cm}}}}\\;\\textbf{{{lbl_v} (VERDADEIRO)}} \\qquad "
                    f"\\fbox{{\\rule{{0pt}}{{0.32cm}}\\hspace{{0.32cm}}}}\\;\\textbf{{{lbl_f} (FALSO)}}"
                    if caixa_alta else
                    f"  \\item {txt}\\\\[4pt]\n"
                    f"  \\fbox{{\\rule{{0pt}}{{0.32cm}}\\hspace{{0.32cm}}}}\\;\\textbf{{{lbl_v} (Verdadeiro)}} \\qquad "
                    f"\\fbox{{\\rule{{0pt}}{{0.32cm}}\\hspace{{0.32cm}}}}\\;\\textbf{{{lbl_f} (Falso)}}"
                )
            lines.append(r"\end{enumerate}")

    elif tipo == "ordenar_passos":
        passos = q.get("passos_ordenar") or []
        if passos:
            lbl_ord = (
                "ESCREVA OS NÚMEROS (1, 2, 3...) NOS QUADRADINHOS NA ORDEM CERTA:"
                if caixa_alta
                else "Escreva os números (1, 2, 3...) nos quadradinhos na ordem certa:"
            )
            lines.append(f"\n\\vspace{{0.15cm}}\n{{\\small \\color{{corPrimaria}} \\textbf{{{lbl_ord}}}}}\n")
            lines.append(r"\begin{itemize}[leftmargin=1.4cm, itemsep=10pt, label={\fbox{\rule{0pt}{0.45cm}\hspace{0.55cm}}}]")
            for ps in passos:
                lines.append(f"  \\item {sanitize_latex_text(ps, caixa_alta=caixa_alta)}")
            lines.append(r"\end{itemize}")

    else:  # aberta_guiada
        esp_des = float(q.get("espaco_desenho_cm") or 0.0)
        n_linhas = max(1, min(6, int(q.get("linhas_resposta") or 3)))
        if esp_des > 0.5:
            lbl_des = (
                "ESPAÇO PARA DESENHO, ESQUEMA OU CÁLCULO:"
                if caixa_alta
                else "Espaço para desenho, esquema ou cálculo:"
            )
            lines.append(
                f"\n\\vspace{{0.2cm}}\n{{\\small \\color{{corPrimaria}} \\textbf{{{lbl_des}}}}}\n"
                r"\begin{tcolorbox}[colback=white, colframe=corPrimaria!45, boxrule=0.8pt, arc=4pt]" + "\n"
                f"\\vspace{{{min(6.0, esp_des):.1f}cm}}\n"
                r"\end{tcolorbox}"
            )
        lines.append(r"\vspace{0.2cm}")
        for _ in range(n_linhas):
            lines.append(r"\vspace{0.75cm}\noindent\rule{\linewidth}{0.5pt}\\")

    if mostrar_checklist:
        lbl_chk = "JÁ FIZ ESTA ATIVIDADE!" if caixa_alta else "Já fiz esta atividade!"
        lines.append(
            "\n\\vspace{0.25cm}\n\\hfill "
            f"{{\\small \\color{{corPrimaria}} \\fbox{{\\rule{{0pt}}{{0.26cm}}\\hspace{{0.26cm}}}}\\;\\textbf{{{lbl_chk}}}}}"
        )

    lines.append(r"\end{tcolorbox}")
    lines.append(r"\vspace{0.35cm}")
    return "\n".join(lines)


def render_atividade_tex(
    questions: List[dict],
    textos_base: List[dict],
    tamanho_fonte: str = "12pt",
    tipo_fonte: str = "sans",
    caixa_alta: bool = False,
    espacamento: str = "amplo",
    mostrar_bncc: bool = False,
    mostrar_checklist: bool = True,
) -> str:
    preamble = _font_preamble(tamanho_fonte, tipo_fonte, espacamento)
    colors = (
        r"\definecolor{corPrimaria}{HTML}{1E40AF}" + "\n"
        r"\definecolor{corFundoSuave}{HTML}{EFF6FF}" + "\n"
        r"\definecolor{corDicaBg}{HTML}{FEFCE8}" + "\n"
        r"\definecolor{corDicaBorda}{HTML}{CA8A04}" + "\n"
        r"\pagestyle{fancy}" + "\n"
        r"\fancyhf{}" + "\n"
        r"\rfoot{\small Página \thepage}" + "\n"
        r"\renewcommand{\headrulewidth}{0pt}" + "\n"
        r"\input{config_cabecalho.tex}" + "\n"
        r"\begin{document}" + "\n"
        r"\cabecalhoAdaptado" + "\n"
    )

    body = []
    if textos_base:
        for tb in textos_base:
            tid = sanitize_latex_text(tb.get("id", "Texto"), caixa_alta=caixa_alta)
            tit = sanitize_latex_text(tb.get("titulo", ""), caixa_alta=caixa_alta)
            gen = sanitize_latex_text(tb.get("genero", ""), caixa_alta=caixa_alta)
            cont = format_paragraphs_latex(tb.get("conteudo", ""), caixa_alta=caixa_alta)
            fnt = sanitize_latex_text(tb.get("fonte", ""), caixa_alta=caixa_alta)
            header = f"{tid}: {tit}" if tit else tid
            if gen:
                header += f" ({gen})"
            body.append(
                r"\begin{tcolorbox}[breakable, colback=corFundoSuave, colframe=corPrimaria!70, colbacktitle=corPrimaria!85, coltitle=white, fonttitle=\bfseries, "
                f"title={{{header}}}, boxrule=0.9pt, arc=5pt, left=10pt, right=10pt, top=8pt, bottom=8pt]\n"
                f"{cont}\n"
                + (f"\n\\vspace{{0.15cm}}\n\\hfill{{\\footnotesize \\textit{{{fnt}}}}}" if fnt else "")
                + "\n\\end{tcolorbox}\n\\vspace{0.35cm}\n"
            )

    for idx, q in enumerate(questions, 1):
        body.append(
            _render_question_body(
                q,
                idx=idx,
                caixa_alta=caixa_alta,
                mostrar_bncc=mostrar_bncc,
                mostrar_checklist=mostrar_checklist,
            )
        )

    return preamble + colors + "\n".join(body) + "\n\\end{document}\n"


def render_gabarito_mediacao_tex(
    questions: List[dict],
    orientacoes_mediacao_geral: List[str],
    perfil_nome: str,
    nivel_nome: str,
    disciplina: str,
    ano_serie: str,
    titulo_atividade: str,
) -> str:
    preamble = _font_preamble("11pt", "sans", "normal")
    header = (
        r"\definecolor{corPrimaria}{HTML}{0F766E}" + "\n"
        r"\definecolor{corFundoSuave}{HTML}{F0FDFA}" + "\n"
        r"\pagestyle{fancy}" + "\n"
        r"\fancyhf{}" + "\n"
        r"\rfoot{\small Guia do Professor --- Página \thepage}" + "\n"
        r"\renewcommand{\headrulewidth}{0pt}" + "\n"
        r"\begin{document}" + "\n"
        r"\begin{tcolorbox}[colback=corPrimaria, colframe=corPrimaria, coltext=white, arc=5pt]" + "\n"
        f"{{\\Large \\bfseries Guia de Mediação e Gabarito Adaptado}}\\\\[4pt]\n"
        f"\\textbf{{Atividade:}} {sanitize_latex_text(titulo_atividade)} \\quad | \\quad "
        f"\\textbf{{Disciplina:}} {sanitize_latex_text(disciplina)} ({sanitize_latex_text(ano_serie)})\\\\[2pt]\n"
        f"\\textbf{{Perfil:}} {sanitize_latex_text(perfil_nome)} \\quad | \\quad "
        f"\\textbf{{Nível:}} {sanitize_latex_text(nivel_nome)}\n"
        r"\end{tcolorbox}" + "\n"
        r"\vspace{0.25cm}" + "\n"
    )

    sections = []
    if orientacoes_mediacao_geral:
        items_str = "\n".join(
            f"  \\item {sanitize_latex_text(o)}" for o in orientacoes_mediacao_geral if o
        )
        sections.append(
            r"\begin{tcolorbox}[breakable, colback=corFundoSuave, colframe=corPrimaria!70, title={\textbf{Orientações Gerais de Mediação (AEE / PEI)}}, fonttitle=\bfseries, coltitle=white, colbacktitle=corPrimaria!85, arc=4pt]" + "\n"
            r"\begin{itemize}[leftmargin=0.6cm, itemsep=4pt]" + "\n"
            f"{items_str}\n"
            r"\end{itemize}" + "\n"
            r"\end{tcolorbox}" + "\n"
            r"\vspace{0.25cm}" + "\n"
        )

    tipo_labels = {
        "objetiva_adaptada": "Objetiva Adaptada",
        "ligar_colunas": "Ligar Colunas",
        "completar_banco": "Completar com Banco de Palavras",
        "vf_visual": "Verdadeiro ou Falso Visual",
        "ordenar_passos": "Ordenar / Sequenciar Passos",
        "aberta_guiada": "Aberta Guiada",
    }

    for idx, q in enumerate(questions, 1):
        tipo = tipo_labels.get(q.get("tipo", ""), q.get("tipo", ""))
        hab = sanitize_latex_text(q.get("habilidade", ""))
        gab = sanitize_latex_text(q.get("gabarito", ""))
        med = sanitize_latex_text(q.get("mediacao_professor", ""))

        extra = ""
        if q.get("tipo") == "ligar_colunas" and q.get("pares_ligar"):
            pares_str = "; ".join(
                f"\\textbf{{{sanitize_latex_text(p.get('esquerda', ''))}}} $\\rightarrow$ {sanitize_latex_text(p.get('direita', ''))}"
                for p in q["pares_ligar"]
            )
            extra = f"\\textbf{{Pares corretos:}} {pares_str}\\\\[3pt]\n"
        elif q.get("tipo") == "vf_visual" and q.get("afirmacoes_vf"):
            vf_str = "; ".join(
                f"{i+1}) \\textbf{{{'V' if a.get('correta') else 'F'}}}"
                for i, a in enumerate(q["afirmacoes_vf"])
            )
            extra = f"\\textbf{{Sequência V/F:}} {vf_str}\\\\[3pt]\n"

        sections.append(
            r"\begin{tcolorbox}[breakable, colback=white, colframe=corPrimaria!55, arc=4pt, left=8pt, right=8pt, top=6pt, bottom=6pt]" + "\n"
            f"\\textbf{{\\color{{corPrimaria}} Atividade {idx}}} --- {sanitize_latex_text(tipo)}"
            + (f" \\hfill {{\\small \\textbf{{{hab}}}}}" if hab else "")
            + "\\\\[4pt]\n"
            + extra
            + f"\\textbf{{Gabarito:}} {gab}\\\\[3pt]\n"
            + (f"\\textbf{{Mediação sugerida:}} {med}" if med else "")
            + "\n\\end{tcolorbox}\n\\vspace{0.18cm}\n"
        )

    return preamble + header + "\n".join(sections) + "\n\\end{document}\n"
