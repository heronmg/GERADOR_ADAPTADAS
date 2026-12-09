# Gerador de Atividades Adaptadas e Inclusivas — BNCC (6º ao 9º Ano)

Aplicação web em **FastAPI + LaTeX + Gemini** para criar atividades e avaliações adaptadas (AEE / PEI / Educação Inclusiva) para todas as **8 disciplinas do Ensino Fundamental II (6º ao 9º Ano)**, baseadas no essencial de cada habilidade da **BNCC** e nas coleções **PNLD 2024 (Editora Moderna)**.

## Recursos de Inclusão e Acessibilidade
- **Perfis pedagógicos dedicados**: Deficiência Intelectual (DI), TEA (Autismo), TDAH, Deficiência Múltipla e Adaptação Geral.
- **Níveis de apoio configuráveis**: Nível 1 (Apoio Máximo), Nível 2 (Apoio Moderado) e Nível 3 (Apoio Leve).
- **Formatos intuitivos**: Objetiva Adaptada (2 ou 3 alternativas), Ligar Colunas, Completar com Banco de Palavras, Verdadeiro ou Falso Visual, Ordenar/Sequenciar Passos e Aberta Guiada.
- **Tipografia acessível configurável**: Sem Serifa (Bastão), Com Serifa ou Alta Legibilidade Espaçada; tamanhos `11pt`, `12pt`, `14pt` ou `17pt`; opção **Normal** ou **TUDO EM CAIXA ALTA**; espaçamento amplo e checklist de progresso por questão.
- **Saída em PDF**: `Atividade_Adaptada.pdf` (folha do estudante) + `Gabarito_Guia_Professor.pdf` (gabarito comentado com dicas de mediação pedagógica).

## Deploy no Render (via GitHub + Docker)
1. Crie um repositório novo no GitHub e suba o conteúdo deste projeto.
2. No Render, clique em **New + → Web Service** e selecione o repositório.
3. Em **Runtime**, escolha **Docker**.
4. Em **Environment Variables**, adicione `GEMINI_API_KEY` (opcional: também aceita informar na tela).
5. Em **Health Check Path**, informe `/api/health` e clique em **Create Web Service**.
