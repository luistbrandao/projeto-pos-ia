import streamlit as st
import google.generativeai as genai
import json
from motor_dados import processar_espelho_ponto

# ==========================================
# 1. CONFIGURAÇÃO DE SEGURANÇA E API
# ==========================================
try:
    CHAVE_API = st.secrets["GEMINI_API_KEY"]
    genai.configure(api_key=CHAVE_API)
except FileNotFoundError:
    st.error("⚠️ Arquivo de segredos não encontrado. Crie .streamlit/secrets.toml com sua GEMINI_API_KEY.")
    st.stop()
except KeyError:
    st.error("⚠️ Chave 'GEMINI_API_KEY' não encontrada dentro do secrets.toml.")
    st.stop()

# ==========================================
# 2. INTEGRAÇÃO COM IA (Gemini 1.5 Flash)
# ==========================================
def consultar_gemini(dados_processados):
    """
    Filtra os dados de forma inteligente: separa quem está OK de quem tem problemas 
    para dar visão geral à LLM sem gastar tokens à toa.
    """
    funcionarios_com_problema = []
    funcionarios_perfeitos = []

    # O filtro correto que entra na raiz dos registros de cada funcionário
    for f in dados_processados:
        registros = f.get('registros', [])
        
        tem_alerta = any(r.get('alertas_auditoria', 'sem pendências') != 'sem pendências' for r in registros)
        tem_desconto = any(r.get('descontos_atrasos', '') not in ['', '00:00'] for r in registros)
        
        if tem_alerta or tem_desconto:
            funcionarios_com_problema.append(f)
        else:
            funcionarios_perfeitos.append(f['funcionario'])

    if not funcionarios_com_problema:
        return f"✅ **Análise concluída:** Todos os {len(dados_processados)} colaboradores fecharam a folha em total conformidade."

    # Criamos um "pacote" focado para a LLM entender o cenário da empresa
    dados_para_ia = {
        "visao_geral": {
            "total_colaboradores": len(dados_processados),
            "qtd_sem_pendencias": len(funcionarios_perfeitos),
            "nomes_sem_pendencias": funcionarios_perfeitos
        },
        "detalhamento_anomalias": funcionarios_com_problema
    }

    payload_ia = json.dumps(dados_para_ia, ensure_ascii=False, indent=2)

    prompt = f"""
    Você é um Consultor Sênior de Recursos Humanos especialista em CLT analisando um espelho de ponto mensal.
    Abaixo está um JSON contendo a visão geral da equipe e o detalhamento APENAS dos colaboradores que apresentaram anomalias (atrasos, batidas incompletas, etc).

    DADOS:
    {payload_ia}

    Sua tarefa:
    1. Escreva um resumo executivo direto ao ponto sobre o cenário da equipe (quantos estão corretos vs quantos apresentaram falhas).
    2. Destaque os colaboradores com os casos mais críticos (maior número de alertas ou descontos de horas).
    3. Sugira uma ação prática e individual para o RH tomar em relação a essas anomalias para cada colaborador com problemas.
    
    Restrições:
    - Não invente dados. Baseie-se APENAS no JSON fornecido.
    - Responda em formato Markdown estruturado.
    - Mantenha um tom profissional, analítico e imparcial.
    """

    try:
        model = genai.GenerativeModel('gemini-flash-latest')
        response = model.generate_content(prompt)
        return response.text
        
    except Exception as e:
        return f"❌ **Falha na comunicação com o Gemini:** Não foi possível gerar a análise. Erro técnico: {str(e)}"

# ==========================================
# 3. INTERFACE WEB (Frontend)
# ==========================================
st.set_page_config(page_title="RH Analytics - IA", layout="wide")

st.title("📊 Painel Inteligente de Apuração de Ponto")
st.write("Auditoria de Excel com Motor Pandas + Análise Comportamental via Google Gemini.")

arquivo_upload = st.file_uploader("Selecione o arquivo Excel (.xlsx)", type=["xlsx"])

if arquivo_upload is not None:
    # Passo 1: Processamento Determinístico
    with st.spinner("Estruturando dados e auditando regras de negócio..."):
        try:
            resultado_motor = processar_espelho_ponto(arquivo_upload)
            dados_finais = resultado_motor["funcionarios"] 
        except Exception as e:
            st.error(f"Erro ao processar a planilha. Verifique o formato. Detalhe: {e}")
            st.stop()
        
    # Passo 2: Processamento Generativo
    with st.spinner("Analisando anomalias com Inteligência Artificial (Gemini)..."):
        analise_ia = consultar_gemini(dados_finais)
        
    st.success("Análise de folha concluída!")
    
    st.header("🤖 Parecer do Analista IA (Gemini)")
    with st.container(border=True):
        st.markdown(analise_ia)
    
    st.markdown("---")
    st.header("📋 Resumo Operacional por Funcionário")
    
    cols = st.columns(3)
    for index, func in enumerate(dados_finais):
        col = cols[index % 3]
        with col:
            with st.container(border=True):
                st.subheader(func['funcionario'].title())
                
                resumo = func['resumo']
                st.write(f"**H. Trabalhadas:** {resumo['horas_trabalhadas_total']}")
                st.write(f"**H. Extras:** {resumo['horas_extras_total']}")
                
                # Mapeamento de Datas para Descontos/Atrasos
                descontos_com_data = []
                for r in func['registros']:
                    if r['descontos_atrasos'] not in ['', '00:00']:
                        # Formata 2025-05-10 para 10/05
                        partes_data = r['data'].split('-')
                        data_curta = f"{partes_data[2]}/{partes_data[1]}" if len(partes_data) == 3 else r['data']
                        descontos_com_data.append(f"{data_curta} ({r['descontos_atrasos']})")
                
                if descontos_com_data:
                    st.error(f"⚠️ **Descontos/Atrasos:** {', '.join(descontos_com_data)}")
                
                # Mapeamento de Datas para Alertas de Ponto
                alertas_mapeados = {}
                for r in func['registros']:
                    if r['alertas_auditoria'] != "sem pendências":
                        partes_data = r['data'].split('-')
                        data_curta = f"{partes_data[2]}/{partes_data[1]}" if len(partes_data) == 3 else r['data']
                        
                        # Separa caso o mesmo dia tenha mais de um erro (ex: batida incompleta + intrajornada)
                        alertas_do_dia = r['alertas_auditoria'].split(' | ')
                        for alerta in alertas_do_dia:
                            if alerta not in alertas_mapeados:
                                alertas_mapeados[alerta] = []
                            alertas_mapeados[alerta].append(data_curta)
                
                if alertas_mapeados:
                    st.warning("🚨 **Alertas:**")
                    for tipo_alerta, datas in alertas_mapeados.items():
                        st.write(f"- {tipo_alerta}: **{', '.join(datas)}**")
                else:
                    st.success("✅ Sem pendências de batida")