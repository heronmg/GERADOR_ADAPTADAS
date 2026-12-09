# -*- coding: utf-8 -*-
import base64
import json
import os
import shutil
import subprocess
import tempfile
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from .bncc_catalogo import BNCC_CATALOGO, DISCIPLINA_PROFILES
from .gemini_service import generate_adapted_activity
from .perfis_inclusao import NIVEIS_APOIO, PERFIS_DEFICIENCIA
from .templates_latex import (
    build_config_cabecalho,
    render_atividade_tex,
    render_gabarito_mediacao_tex,
)

app = FastAPI(title="Gerador de Atividades Adaptadas e Inclusivas — BNCC (6º ao 9º Ano)")

BASE_DIR = os.path.dirname(__file__)
STATIC_DIR = os.path.join(BASE_DIR, "static")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

PRESET_SCHOOLS = {
    "FPS": {
        "nome": "EMEF Prof. Francisco de Paula Santos",
        "logo": "FPS.png",
    },
    "HELO": {
        "nome": "EMEF Profª Heloisa de Castro Encarnação Pinto Barboza",
        "logo": "HELO.png",
    },
    "JOAQUIM": {
        "nome": "EMEF Prof. Joaquim de Campos",
        "logo": "JOAQUIM.png",
    },
    "ANA": {
        "nome": "EMEIEF Profª Ana de Barros Sernigói",
        "logo": "ANA.png",
    },
}


@app.get("/", response_class=HTMLResponse)
def index():
    with open(os.path.join(STATIC_DIR, "index.html"), "r", encoding="utf-8") as f:
        return f.read()


@app.get("/api/health")
def health():
    has_server_key = bool(os.environ.get("GEMINI_API_KEY", "").strip())
    return {"status": "ok", "has_server_key": has_server_key}


@app.get("/api/catalogo")
def get_catalogo():
    return {
        "profiles": DISCIPLINA_PROFILES,
        "bncc": BNCC_CATALOGO,
        "perfis_deficiencia": PERFIS_DEFICIENCIA,
        "niveis_apoio": NIVEIS_APOIO,
    }


@app.get("/assets/{filename}")
def get_asset(filename: str):
    safe_name = os.path.basename(filename)
    path = os.path.join(ASSETS_DIR, safe_name)
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Arquivo não encontrado.")
    return FileResponse(path)


@app.post("/api/generate-adapted")
async def api_generate_adapted(
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("6º Ano"),
    habilidades: str = Form(...),
    perfil_id: str = Form("DI"),
    nivel_apoio_id: str = Form("apoio_moderado"),
    num_alternativas: int = Form(3),
    qtd_objetivas: int = Form(2),
    qtd_ligar: int = Form(1),
    qtd_completar: int = Form(1),
    qtd_vf: int = Form(1),
    qtd_ordenar: int = Form(0),
    qtd_abertas: int = Form(1),
    qtd_textos_base: int = Form(1),
    incluir_dicas: bool = Form(True),
    incluir_visuais: bool = Form(True),
    observacoes: str = Form(""),
    api_key: Optional[str] = Form(None),
):
    key = (api_key or "").strip() or os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise HTTPException(
            status_code=400,
            detail="Informe sua chave da Gemini API (Google AI Studio) ou configure GEMINI_API_KEY no servidor.",
        )

    total = qtd_objetivas + qtd_ligar + qtd_completar + qtd_vf + qtd_ordenar + qtd_abertas
    if not (1 <= total <= 20):
        raise HTTPException(status_code=400, detail="O total de atividades deve ficar entre 1 e 20.")

    try:
        result = generate_adapted_activity(
            api_key=key,
            disciplina=disciplina,
            ano_serie=ano_serie,
            habilidades=habilidades,
            perfil_id=perfil_id,
            nivel_apoio_id=nivel_apoio_id,
            num_alternativas=num_alternativas,
            qtd_objetivas=qtd_objetivas,
            qtd_ligar=qtd_ligar,
            qtd_completar=qtd_completar,
            qtd_vf=qtd_vf,
            qtd_ordenar=qtd_ordenar,
            qtd_abertas=qtd_abertas,
            qtd_textos_base=qtd_textos_base,
            incluir_dicas=incluir_dicas,
            incluir_visuais=incluir_visuais,
            observacoes=observacoes,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar atividade adaptada com Gemini: {str(e)}")


def run_pdflatex(workdir: str, tex_filename: str):
    for _ in range(2):
        proc = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", tex_filename],
            cwd=workdir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        if proc.returncode != 0:
            tail = "\n".join(proc.stdout.splitlines()[-25:])
            raise RuntimeError(f"Falha ao compilar {tex_filename}:\n{tail}")


@app.post("/api/compile-pdfs")
async def api_compile_pdfs(
    escola_preset: str = Form("HELO"),
    escola_nome: str = Form("EMEF Profª Heloisa de Castro Encarnação Pinto Barboza"),
    professor_nome: str = Form("Prof. Heron Gonzalez"),
    estudante_nome: str = Form(""),
    disciplina: str = Form("Matemática"),
    ano_serie: str = Form("6º Ano"),
    titulo_atividade: str = Form("Atividade Adaptada"),
    instrucoes: str = Form("Leia com calma. Faça uma atividade por vez."),
    perfil_id: str = Form("DI"),
    nivel_apoio_id: str = Form("apoio_moderado"),
    tamanho_fonte: str = Form("14pt"),
    tipo_fonte: str = Form("sans"),
    caixa_alta: bool = Form(False),
    espacamento: str = Form("amplo"),
    mostrar_bncc: bool = Form(False),
    mostrar_checklist: bool = Form(True),
    incluir_latex: bool = Form(False),
    orientacoes_mediacao_json: str = Form("[]"),
    textos_json: str = Form("[]"),
    questoes_json: str = Form(...),
    logo_file: Optional[UploadFile] = File(None),
):
    try:
        questoes = json.loads(questoes_json)
        textos_base = json.loads(textos_json or "[]")
        orientacoes_mediacao = json.loads(orientacoes_mediacao_json or "[]")
    except Exception:
        raise HTTPException(status_code=400, detail="JSON de questões, textos ou mediação inválido.")

    if not questoes:
        raise HTTPException(status_code=400, detail="Adicione pelo menos uma atividade.")

    perfil_nome = PERFIS_DEFICIENCIA.get(perfil_id, PERFIS_DEFICIENCIA["DI"])["nome"]
    nivel_nome = NIVEIS_APOIO.get(nivel_apoio_id, NIVEIS_APOIO["apoio_moderado"])["nome"]

    with tempfile.TemporaryDirectory(prefix="bncc_adapt_pdf_") as tmpdir:
        logo_filename = "LOGO_AUSENTE.png"
        if logo_file and logo_file.filename:
            ext = os.path.splitext(logo_file.filename)[1].lower() or ".png"
            logo_filename = f"logo_custom{ext}"
            with open(os.path.join(tmpdir, logo_filename), "wb") as lf:
                lf.write(await logo_file.read())
        elif escola_preset in PRESET_SCHOOLS:
            preset_logo = PRESET_SCHOOLS[escola_preset]["logo"]
            src_logo = os.path.join(ASSETS_DIR, preset_logo)
            if os.path.isfile(src_logo):
                shutil.copy2(src_logo, os.path.join(tmpdir, preset_logo))
                logo_filename = preset_logo

        config_tex = build_config_cabecalho(
            escola_nome=escola_nome,
            logo_filename=logo_filename,
            professor_nome=professor_nome,
            ano_serie=ano_serie,
            disciplina=disciplina,
            titulo_atividade=titulo_atividade,
            instrucoes=instrucoes,
            estudante_nome=estudante_nome,
            caixa_alta=caixa_alta,
        )
        ativ_tex = render_atividade_tex(
            questions=questoes,
            textos_base=textos_base,
            tamanho_fonte=tamanho_fonte,
            tipo_fonte=tipo_fonte,
            caixa_alta=caixa_alta,
            espacamento=espacamento,
            mostrar_bncc=mostrar_bncc,
            mostrar_checklist=mostrar_checklist,
        )
        gab_tex = render_gabarito_mediacao_tex(
            questions=questoes,
            orientacoes_mediacao_geral=orientacoes_mediacao,
            perfil_nome=perfil_nome,
            nivel_nome=nivel_nome,
            disciplina=disciplina,
            ano_serie=ano_serie,
            titulo_atividade=titulo_atividade,
        )

        files_to_write = {
            "config_cabecalho.tex": config_tex,
            "Atividade_Adaptada.tex": ativ_tex,
            "Gabarito_Guia_Professor.tex": gab_tex,
        }
        pdfs_to_build = ["Atividade_Adaptada.tex", "Gabarito_Guia_Professor.tex"]

        for fname, content in files_to_write.items():
            with open(os.path.join(tmpdir, fname), "w", encoding="utf-8") as f:
                f.write(content)

        try:
            for tex_name in pdfs_to_build:
                run_pdflatex(tmpdir, tex_name)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

        output_files = []
        for tex_name in pdfs_to_build:
            pdf_name = tex_name.replace(".tex", ".pdf")
            with open(os.path.join(tmpdir, pdf_name), "rb") as pf:
                output_files.append({
                    "filename": pdf_name,
                    "mime": "application/pdf",
                    "b64": base64.b64encode(pf.read()).decode("ascii"),
                })

        if incluir_latex:
            for tex_name in files_to_write:
                with open(os.path.join(tmpdir, tex_name), "rb") as tf:
                    output_files.append({
                        "filename": tex_name,
                        "mime": "text/plain;charset=utf-8",
                        "b64": base64.b64encode(tf.read()).decode("ascii"),
                    })

        return JSONResponse({"files": output_files})
