import pandas as pd
import json

def limpar_texto(texto):
    """Remove quebras de linha e limpa vazios."""
    if pd.isna(texto) or str(texto).strip() == '--:--':
        return ""
    return str(texto).replace('\n', ' ').replace('\r', '').strip()

def calcular_diferenca_minutos(hora_inicio, hora_fim):
    """Calcula a diferença em minutos entre duas strings de hora (HH:MM)."""
    if not hora_inicio or not hora_fim or ':' not in hora_inicio or ':' not in hora_fim:
        return None
    try:
        h1, m1 = map(int, hora_inicio.split(':'))
        h2, m2 = map(int, hora_fim.split(':'))
        min1 = h1 * 60 + m1
        min2 = h2 * 60 + m2
        return (min2 - min1) % 1440
    except ValueError:
        return None

def processar_espelho_ponto(arquivo):
    print("Iniciando processamento e auditoria do espelho de ponto...")
    
    df = pd.read_excel(arquivo, header=None, dtype=str)
    df = df.fillna("")

    # Identificação de Funcionários
    mascara_funcionarios = df[0].apply(lambda x: str(x).isupper() and len(str(x).split()) > 1 and not str(x).startswith("H.T."))
    df.loc[mascara_funcionarios, 'Funcionario'] = df[0]
    df['Funcionario'] = df['Funcionario'].ffill()

    # Regex corrigida: Agora aceita caracteres acentuados (como o 'á' de 'sáb') e ignora maiúsculas/minúsculas
    is_data = df[0].str.contains(r'^[a-zçáéíóúãõâêô]{3}\s\d{2}/\d{2}', case=False, na=False, regex=True)
    is_totais = df[5].str.contains('Totais:', na=False) 
    
    df_relevante = df[is_data | is_totais].copy()

    if df_relevante.empty:
        print("Erro: Nenhum registro válido encontrado.")
        return

    funcionarios_json = []

    for nome_funcionario, grupo in df_relevante.groupby('Funcionario', sort=False):
        registros_lista = []
        resumo = {"dias_registrados": 0, "horas_trabalhadas_total": "00:00", "horas_extras_total": "00:00"}

        for _, row in grupo.iterrows():
            col_5 = limpar_texto(row[5])
            
            # Tratativa da linha de Totais
            if col_5 == "Totais:":
                resumo["horas_trabalhadas_total"] = limpar_texto(row[6])
                resumo["horas_extras_total"] = limpar_texto(row[9])
                continue

            # Extração dos dados do dia
            data_bruta = limpar_texto(row[0])
            partes = data_bruta.split(' ')
            dia_semana = partes[0].capitalize() if len(partes) == 2 else ""
            data_iso = f"2025-{partes[1].split('/')[1]}-{partes[1].split('/')[0]}" if len(partes) == 2 else data_bruta
            
            jornada = limpar_texto(row[1])
            e1, s1, e2, s2 = limpar_texto(row[2]), limpar_texto(row[3]), limpar_texto(row[4]), limpar_texto(row[5])
            
            # ==========================================
            # MOTOR DE AUDITORIA (AS VALIDAÇÕES DE RH)
            # ==========================================
            alertas = []
            
            batidas = [b for b in [e1, s1, e2, s2] if b]
            qtd_batidas = len(batidas)
            is_folga = "FOLGA" in jornada.upper()

            if is_folga and qtd_batidas > 0:
                alertas.append("Marcação indevida em dia de folga")

            if not is_folga:
                if qtd_batidas < 4:
                    alertas.append(f"Batidas incompletas ({qtd_batidas}/4 registradas)")
                
                if any(len(b.split()) > 1 for b in batidas):
                    alertas.append("Múltiplas batidas aglomeradas detectadas (>4)")

                # Validação de Intervalo Intrajornada formatado em Horas e Minutos
                if s1 and e2:
                    intervalo_min = calcular_diferenca_minutos(s1, e2)
                    if intervalo_min is not None:
                        if intervalo_min < 55 or intervalo_min > 65:
                            
                            # A mágica da conversão de UX aqui:
                            horas_intra = intervalo_min // 60
                            minutos_intra = intervalo_min % 60
                            
                            if horas_intra > 0:
                                tempo_str = f"{horas_intra}h {minutos_intra:02d}min"
                            else:
                                tempo_str = f"{minutos_intra}min"
                                
                            alertas.append(f"Intervalo intrajornada fora do padrão ({tempo_str})")

            status_auditoria = " | ".join(alertas) if alertas else "sem pendências"
            # ==========================================

            registros_lista.append({
                "data": data_iso,
                "dia_semana": dia_semana,
                "jornada": jornada,
                "entrada_1": e1,
                "saida_1": s1,
                "entrada_2": e2,
                "saida_2": s2,
                "horas_trabalhadas": limpar_texto(row[6]),
                "horas_extras": limpar_texto(row[9]),
                "descontos_atrasos": limpar_texto(row[12]),
                "observacoes": limpar_texto(row[13]),
                "alertas_auditoria": status_auditoria
            })

        resumo["dias_registrados"] = len(registros_lista)

        funcionarios_json.append({
            "funcionario": limpar_texto(nome_funcionario),
            "registros": registros_lista,
            "resumo": resumo
        })

    saida = {
        "metadata": {
            "arquivo_origem": arquivo,
            "mes_referencia": "2025-05",
            "total_funcionarios": len(funcionarios_json)
        },
        "funcionarios": funcionarios_json
    }

    with open("espelho_ponto_auditado.json", "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, indent=2)

    print("Sucesso! Arquivo JSON gerado com motor de auditoria de RH ativo.")

# Execução
arquivo_excel = "Copy of Relatório de Espelho de Ponto_MAX_31Maio.xlsx"
processar_espelho_ponto(arquivo_excel)