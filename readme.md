# 📊 RH Analytics AI - Auditoria de Espelho de Ponto

Este projeto é um pipeline de dados e um painel web interativo desenvolvido para automatizar a auditoria de espelhos de ponto (arquivos `.xlsx`). Ele aplica regras de negócio de RH (CLT) usando Pandas e gera análises comportamentais automatizadas através da inteligência artificial do Google Gemini.

## 🚀 Funcionalidades

1. **Extração de Dados Sujos:** Lê planilhas de ponto complexas e extrai os dados sem depender de formatação perfeita.
2. **Motor de Auditoria (Regras CLT):**
   - Identifica batidas incompletas (menos de 4 marcações).
   - Valida o intervalo intrajornada (alerta se for menor que 55min ou maior que 65min).
   - Detecta marcações indevidas em dias de "FOLGA".
   - Mapeia atestados, atrasos e descontos.
3. **Filtro Inteligente de Tokens:** Separa os funcionários "perfeitos" dos "problemáticos" para otimizar o custo de uso da API da IA.
4. **Análise de IA (Gemini):** Gera um parecer executivo sobre o cenário da equipe e sugere ações práticas para o RH.
5. **Dashboard Visual:** Interface limpa e responsiva focada na experiência do usuário.

---

## 🛠️ Tecnologias Utilizadas

- **Python 3.10+** - Linguagem base.
- **Streamlit** - Framework para o frontend web (Dashboard).
- **Pandas** - Motor de processamento de dados e regras de negócio.
- **Google Generative AI** - SDK de integração com a LLM Gemini.
- **OpenPyXL** - Engine para leitura de arquivos Excel.

---

## ⚙️ Como Configurar e Executar o Projeto

Siga os passos abaixo para rodar a aplicação em um ambiente isolado, garantindo que todas as dependências funcionem corretamente.

### 1. Clonar/Acessar o Repositório
Abra o seu terminal e navegue até a pasta do projeto:
```bash
cd caminho/para/o/projeto-integrador
```

### 2. Criar e Ativar o Ambiente Virtual (Venv)
Crie uma "bolha" isolada para o projeto para não conflitar com o Python do seu sistema:

**No Mac/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**No Windows (CMD/PowerShell):**
```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Instalar as Dependências e Gerar o Requirements
Com o ambiente ativado, instale as bibliotecas necessárias:
```bash
pip install streamlit pandas openpyxl google-generativeai
```

**Boas Práticas:** Para garantir que a aplicação rode em qualquer lugar com as mesmas versões que você validou, congele as dependências gerando o arquivo `requirements.txt`:
```bash
pip freeze > requirements.txt
```

### 4. Configurar a Chave de API (Segurança)
A aplicação precisa de uma chave do Google Gemini para funcionar. **Nunca envie esta chave para o Git.**

1. Crie uma pasta oculta chamada `.streamlit` na raiz do projeto.
2. Dentro dela, crie um arquivo chamado `secrets.toml`.
3. Adicione a sua chave no arquivo com a seguinte estrutura:

```toml
# Arquivo: .streamlit/secrets.toml
GEMINI_API_KEY = "COLE_SUA_CHAVE_REAL_AQUI"
```

### 5. Executar a Aplicação Web
Com tudo configurado, rode o comando abaixo para levantar o servidor do Streamlit:
```bash
streamlit run app_rh.py
```

O seu navegador padrão abrirá automaticamente na página `http://localhost:8501`. Basta fazer o upload da planilha Excel e ver a análise acontecer.

---

## 📂 Estrutura de Arquivos

```text
projeto-integrador/
│
├── app_rh.py             # Frontend Streamlit e integração com a IA (Gemini).
├── motor_dados.py        # Backend Pandas: limpeza, processamento e auditoria de regras.
├── requirements.txt      # Lista de bibliotecas e versões congeladas do projeto.
├── README.md             # Este manual de instruções.
└── .streamlit/
    └── secrets.toml      # (NÃO COMMITAR) Chaves de segurança da API.
```