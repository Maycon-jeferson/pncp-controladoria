"""Transforma os CSVs brutos do PNCP em uma fato e quatro dimensões.

Execute com `python -m src.montar_tabelas`. Tabelas Silver e Gold são gravadas
sob `data/processed/`; os CSVs Bronze em `data/raw/` permanecem intactos.
"""

import pandas as pd
from src import config, limpeza

# Tabelas de apoio (estao no anexo do enunciado, secao 7)
MODALIDADES = {4: "Concorrência - Eletrônica", 5: "Concorrência - Presencial", 6: "Pregão - Eletrônico",
               7: "Pregão - Presencial", 8: "Dispensa", 9: "Inexigibilidade", 12: "Credenciamento"}
REGIAO = {"AC": "Norte", "AM": "Norte", "AP": "Norte", "PA": "Norte", "RO": "Norte", "RR": "Norte", "TO": "Norte",
          "AL": "Nordeste", "BA": "Nordeste", "CE": "Nordeste", "MA": "Nordeste", "PB": "Nordeste", "PE": "Nordeste",
          "PI": "Nordeste", "RN": "Nordeste", "SE": "Nordeste", "DF": "Centro-Oeste", "GO": "Centro-Oeste",
          "MS": "Centro-Oeste", "MT": "Centro-Oeste", "ES": "Sudeste", "MG": "Sudeste", "RJ": "Sudeste", "SP": "Sudeste",
          "PR": "Sul", "RS": "Sul", "SC": "Sul"}
PODER = {"E": "Executivo", "L": "Legislativo", "J": "Judiciário", "N": "Não informado"}


def ler(nome):
    """PRONTA. Le o CSV TUDO COMO TEXTO (dtype=str): assim o CNPJ nao perde o zero da esquerda e nada vira NaN sozinho."""
    return pd.read_csv(config.PASTA_RAW / f"{nome}.csv", dtype=str, keep_default_na=False)


def gerar_silver():
    compras, itens, resultados = ler("compras"), ler("itens"), ler("resultados")
    print(f"Linhas lidas: compras={len(compras)}  itens={len(itens)}  resultados={len(resultados)}   (prova real: 2042 / 7077 / 15896)")

    # =========================================================================================
    # ETAPA 1 - LIMPAR OS 3 ARQUIVOS  (use as funcoes do src/limpeza.py com .map)
    # =========================================================================================
    # --- compras.csv ---
    # .map(funcao) aplica a funcao em cada linha da coluna.   Regra 10: o CNPJ do orgao e de pessoa juridica ("PJ")
    # o segundo argumento de limpar_documento e o tipo de pessoa; aqui e sempre "PJ"
    compras["cnpj_orgao"] = compras["cnpj_orgao"].map(lambda v: limpeza.limpar_documento(v, "PJ"))
    # o nome do orgao deve ser padronizado (maiusculas etc.): passe a funcao limpeza.padronizar_nome (sem parenteses)
    compras["nome_orgao"] = compras["razao_social_orgao"].map(limpeza.padronizar_nome)
    compras["uf_sigla"] = compras["uf_sigla"].map(limpeza.padronizar_nome)
    compras["uf_nome"] = compras["uf_nome"].map(limpeza.padronizar_nome)
    # Regra 11: o arquivo nao traz a regiao; busque no dicionario REGIAO pela sigla da UF
    # .map(REGIAO) troca cada sigla (ex.: "DF") pela regiao ("Centro-Oeste")
    compras["regiao"] = compras["uf_sigla"].map(REGIAO)
    compras["poder"] = compras["poder_id"].map(PODER).fillna("Não informado")
    compras["modalidade_id"] = pd.to_numeric(compras["modalidade_id"], errors="coerce").astype("Int64")
    # Regra 9: o nome da modalidade vem do codigo (modalidade_id), nao do texto do arquivo
    # use .map(MODALIDADES) na coluna modalidade_id
    compras["nome_modalidade"] = compras["modalidade_id"].map(MODALIDADES)
    # converta a data de publicacao com a sua funcao limpeza.converter_data
    compras["data_publicacao"] = compras["data_publicacao"].map(limpeza.converter_data)
    compras["objeto_compra"] = compras["objeto_compra"].map(limpeza.limpar_texto)

    # --- itens.csv ---
    itens["descricao_item"] = itens["descricao"].map(limpeza.padronizar_nome)
    itens["material_ou_servico"] = itens["material_ou_servico"].map(limpeza.limpar_texto)
    # Regra 12: numeros em texto -> numero. use limpeza.converter_numero
    for coluna in ["quantidade", "valor_unitario_estimado"]:
        itens[coluna] = itens[coluna].map(limpeza.converter_numero)
    # "sigiloso" vem como texto "True"/"False". compare o texto em minusculas (.str.lower()) com "true"
    itens["sigiloso"] = itens["sigiloso"].str.lower() == "true"
    itens["numero_item"] = itens["numero_item"].astype(int)

    # --- resultados.csv ---
    resultados["numero_item"] = resultados["numero_item"].astype(int)
    resultados["nome_fornecedor"] = resultados["nome_fornecedor"].map(limpeza.padronizar_nome)
    resultados["porte"] = resultados["porte"].map(limpeza.limpar_texto)
    # O CNPJ/CPF do fornecedor depende do tipo da pessoa, que esta na coluna tipo_pessoa (PJ, PF ou PE)
    # passe o tipo da linha (a variavel tipo) como segundo argumento
    resultados["ni_fornecedor"] = [limpeza.limpar_documento(ni, tipo)
                                   for ni, tipo in zip(resultados["ni_fornecedor"], resultados["tipo_pessoa"])]
    for coluna in ["quantidade_homologada", "valor_unitario_homologado"]:
        resultados[coluna] = resultados[coluna].map(limpeza.converter_numero)
    resultados["data_resultado"] = resultados["data_resultado"].map(limpeza.converter_data)
    cancelamento_limpo = resultados["data_cancelamento"].map(limpeza.limpar_texto)
    resultados["cancelado"] = cancelamento_limpo.notna()
    resultados["data_cancelamento"] = cancelamento_limpo.map(limpeza.converter_data)

    # SILVER: uma cópia limpa de cada tabela de origem, antes da seleção de resultados.
    config.PASTA_SILVER.mkdir(parents=True, exist_ok=True)
    for nome, tabela in [("compras_limpas", compras), ("itens_limpos", itens), ("resultados_limpos", resultados)]:
        tabela.to_csv(config.PASTA_SILVER / f"{nome}.csv", index=False, encoding="utf-8")
    return {"compras": compras, "itens": itens, "resultados": resultados}


def _ler_silver():
    """Lê Silver e restaura tipos de trabalho sem alterar as chaves como texto."""
    compras = pd.read_csv(config.PASTA_SILVER / "compras_limpas.csv", dtype=str, keep_default_na=False)
    itens = pd.read_csv(config.PASTA_SILVER / "itens_limpos.csv", dtype=str, keep_default_na=False)
    resultados = pd.read_csv(config.PASTA_SILVER / "resultados_limpos.csv", dtype=str, keep_default_na=False)

    compras["modalidade_id"] = pd.to_numeric(compras["modalidade_id"], errors="coerce").astype("Int64")
    compras["data_publicacao"] = compras["data_publicacao"].map(limpeza.converter_data)

    itens["numero_item"] = pd.to_numeric(itens["numero_item"], errors="raise").astype(int)
    for coluna in ["quantidade", "valor_unitario_estimado"]:
        itens[coluna] = itens[coluna].map(limpeza.converter_numero)
    itens["sigiloso"] = itens["sigiloso"].str.strip().str.lower().eq("true")

    resultados["numero_item"] = pd.to_numeric(resultados["numero_item"], errors="raise").astype(int)
    for coluna in ["quantidade_homologada", "valor_unitario_homologado"]:
        resultados[coluna] = resultados[coluna].map(limpeza.converter_numero)
    resultados["data_resultado"] = resultados["data_resultado"].map(limpeza.converter_data)
    resultados["data_cancelamento"] = resultados["data_cancelamento"].map(limpeza.converter_data)
    resultados["cancelado"] = resultados["cancelado"].str.strip().str.lower().eq("true")
    return compras, itens, resultados


def gerar_gold():
    """Lê Silver e grava fato, dimensões e resumo das rejeições na camada Gold."""
    compras, itens, resultados = _ler_silver()
    # =========================================================================================
    # ETAPA 2 - UM VENCEDOR POR ITEM  (regra 2)
    # =========================================================================================
    # fique so com os resultados que NAO estao cancelados. O til (~) inverte True/False: ~resultados["cancelado"]
    resultados = resultados[~resultados["cancelado"]].copy()
    # ordem 1 = vencedor. Quando a ordem vem vazia, ela vale 1. preencha os vazios (fillna) com 1
    resultados["ordem"] = pd.to_numeric(resultados["ordem_classificacao_srp"], errors="coerce").fillna(1)
    resultados["sequencial"] = pd.to_numeric(resultados["sequencial_resultado"], errors="coerce").fillna(1)
    # Ordena para o vencedor ficar em primeiro: por item, depois pela ordem, depois pelo sequencial (desempate)
    resultados = resultados.sort_values(["numero_controle_pncp", "numero_item", "ordem", "sequencial"])
    # mantenha so a PRIMEIRA linha de cada item. Metodo: resultados.drop_duplicates([colunas que identificam o item])
    resultados = resultados.drop_duplicates(["numero_controle_pncp", "numero_item"])

    # =========================================================================================
    # ETAPA 3 - JUNTAR OS 3 ARQUIVOS: SO ENTRAM ITENS COM RESULTADO  (regra 3)
    # =========================================================================================
    # merge junta tabelas pelas colunas em comum. how="inner" fica so com o que existe nos DOIS lados.
    # escreva how="inner" na primeira junção (itens que nao tem resultado ficam de fora)
    itens_fato = itens.drop(columns=["valor_total_estimado"])
    resultados_fato = resultados.drop(columns=["valor_total_homologado"])
    compras_fato = compras.drop(columns=["valor_total_estimado", "valor_total_homologado"])
    fato = itens_fato.merge(resultados_fato, on=["numero_controle_pncp", "numero_item"], how="inner")
    fato = fato.merge(compras_fato, on="numero_controle_pncp", how="inner")
    print(f"Itens com resultado, antes de rejeitar: {len(fato)}")

    # =========================================================================================
    # ETAPA 4 - VALORES  (regra 5)
    # =========================================================================================
    # Usa-se a quantidade HOMOLOGADA, tanto no estimado quanto no homologado, para a comparacao ser justa.
    qtd_homologada = fato["quantidade_homologada"]
    # .where(condicao, outro) mantem o valor onde a condicao e verdadeira e usa "outro" onde e falsa.
    # Queremos a quantidade homologada quando nao estiver vazia nem for zero; senao a quantidade do item. Use notna() e != 0. Negativos devem ser rejeitados na etapa 5.
    fato["quantidade"] = qtd_homologada.where(qtd_homologada.notna() & (qtd_homologada != 0), fato["quantidade"])
    # valor total estimado = valor unitario estimado x quantidade (round(2) arredonda em centavos)
    fato["valor_total_estimado"] = (fato["valor_unitario_estimado"] * fato["quantidade"]).round(2)
    fato["valor_total_homologado"] = (fato["valor_unitario_homologado"] * fato["quantidade"]).round(2)

    # =========================================================================================
    # ETAPA 5 - ITENS REJEITADOS  (regra 4)   (nao precisa criar arquivo: so nao entram na fato)
    # =========================================================================================
    est, hom = fato["valor_total_estimado"], fato["valor_total_homologado"]
    # Dica: ~(coluna > 0) e verdadeiro quando o valor e <= 0 OU esta vazio (NaN). Os sinais: | = "ou"
    motivos = [
        ("Quantidade invalida", ~(fato["quantidade"] > 0)),
        # valor unitario ESTIMADO ausente ou <= 0
        ("Estimado unitario invalido", ~(fato["valor_unitario_estimado"] > 0)),
        ("Homologado unitario invalido", ~(fato["valor_unitario_homologado"] > 0)),
        ("Orcamento sigiloso", fato["sigiloso"]),
        # valor total estimado menor que R$ 1 (use est)
        ("Estimado abaixo de R$ 1", est < 1),
        # homologado mais de 1000 vezes o estimado (use hom e est)
        ("Homologado acima de 1000 vezes o estimado", hom > 1000 * est),
        ("Total acima de R$ 1 trilhao", (est > 1e12) | (hom > 1e12)),
    ]
    # PRONTO: conta apenas o primeiro motivo de cada item, na ordem das regras.
    rejeitado = pd.Series(False, index=fato.index)
    contagens_rejeicao = []
    for motivo, condicao in motivos:
        novos = condicao & ~rejeitado
        quantidade_rejeitada = int(novos.sum())
        contagens_rejeicao.append({"motivo": motivo, "itens": quantidade_rejeitada})
        print(f"   {motivo}: {quantidade_rejeitada}")
        rejeitado |= condicao
    print(f"Itens rejeitados (nao entram na fato): {rejeitado.sum()}   (prova real: 99)")
    # fique so com os itens NAO rejeitados (use ~rejeitado)
    fato = fato[~rejeitado].copy()

    # =========================================================================================
    # ETAPA 6 - COMPARAVEL E ECONOMIA  (regra 6)
    # =========================================================================================
    est, hom = fato["valor_total_estimado"], fato["valor_total_homologado"]
    razao = hom / est
    # Comparavel = NAO e Credenciamento (modalidade 12) E a razao homologado/estimado esta entre 0,1 e 10.
    # modalidade diferente de 12; informe os limites 0.1 e 10 em razao.between
    fato["comparavel"] = ((fato["modalidade_id"] != 12) & razao.between(0.1, 10, inclusive="both")).astype(int)
    # Economia = estimado - homologado, so nos itens comparaveis (nos demais fica nulo)
    # estimado menos homologado (use est e hom)
    fato["economia_valor"] = (est - hom).where(fato["comparavel"] == 1).round(2)

    # =========================================================================================
    # ETAPA 7 - CRONOLOGIA  (regra 7)
    # =========================================================================================
    fato["data_homologacao"] = fato["data_resultado"]
    # Homologar ANTES de publicar e impossivel: a data de homologacao vira vazia (o item continua na fato)
    # compare as datas validas: homologacao menor que publicacao.
    # As datas ausentes ficam fora dessa comparacao.
    validas = fato["data_homologacao"].notna() & fato["data_publicacao"].notna()
    antes = pd.Series(False, index=fato.index)
    antes.loc[validas] = fato.loc[validas, "data_homologacao"] < fato.loc[validas, "data_publicacao"]
    # nas linhas "antes", coloque None (vazio) na data de homologacao
    fato.loc[antes, "data_homologacao"] = None
    # ciclo = dias entre a publicacao e a homologacao (so quando as duas datas sao validas)
    # subtrair duas datas da um "intervalo"; o numero de dias esta em .days
    fato["dias_ciclo"] = [(h - p).days if pd.notna(h) and pd.notna(p) else None
                          for h, p in zip(fato["data_homologacao"], fato["data_publicacao"])]

    # =========================================================================================
    # ETAPA 8 - PERFIL DO GASTO  (regra 8)
    # =========================================================================================
    # Se o texto cita obra/construcao/reforma/engenharia, e "Obras e engenharia" (essa regra manda sobre as outras)
    texto = fato["descricao_item"].fillna("") + " " + fato["objeto_compra"].fillna("").str.upper()
    eh_obra = texto.str.contains(r"\b(?:OBRAS?|CONSTRUÇÃO|CONSTRUCAO|REFORMA|ENGENHARIA)\b", regex=True)
    fato["perfil_gasto"] = "Bens"
    # se o campo material_ou_servico comeca com "SERVI" (Servico), o perfil e "Serviços"
    fato.loc[fato["material_ou_servico"].fillna("").str.upper().str.startswith("SERVI"), "perfil_gasto"] = "Serviços"
    # nas linhas eh_obra, o perfil e "Obras e engenharia"
    fato.loc[eh_obra, "perfil_gasto"] = "Obras e engenharia"

    # =========================================================================================
    # ETAPA 9 - AS 4 DIMENSOES, COM CHAVE SUBSTITUTA (sk_)  (secao 4.3 do enunciado)
    # =========================================================================================
    # Cada dimensao tem UMA linha por valor distinto da chave natural, e a coluna sk_ numera as linhas (1, 2, 3...).
    # dim_orgao: e o EXEMPLO pronto. Leia como funciona e repita o raciocinio nas outras tres.
    dim_orgao = fato.drop_duplicates("cnpj_orgao")[["cnpj_orgao", "nome_orgao", "poder"]].reset_index(drop=True)
    dim_orgao.insert(0, "sk_orgao", dim_orgao.index + 1)

    # uma linha por fornecedor: drop_duplicates pela chave natural "ni_fornecedor"
    dim_fornecedor = fato.drop_duplicates("ni_fornecedor")[["ni_fornecedor", "nome_fornecedor", "tipo_pessoa", "porte"]].reset_index(drop=True)
    dim_fornecedor.insert(0, "sk_fornecedor", dim_fornecedor.index + 1)
    # uma linha por modalidade: drop_duplicates pela chave natural "modalidade_id"
    dim_modalidade = fato.drop_duplicates("modalidade_id")[["modalidade_id", "nome_modalidade"]].reset_index(drop=True)
    dim_modalidade.insert(0, "sk_modalidade", dim_modalidade.index + 1)
    # uma linha por UF: drop_duplicates pela chave natural "uf_sigla"
    dim_localidade = fato.drop_duplicates("uf_sigla")[["uf_sigla", "uf_nome", "regiao"]].reset_index(drop=True)
    dim_localidade.insert(0, "sk_localidade", dim_localidade.index + 1)

    # Troca a chave natural (CNPJ, sigla...) pela chave substituta (sk_) dentro da fato.
    # dict(zip(a, b)) monta um dicionario {chave natural: sk}; .map usa esse dicionario para trocar os valores.
    dimensoes = [
        ("orgao", dim_orgao, "cnpj_orgao", "sk_orgao"),
        ("fornecedor", dim_fornecedor, "ni_fornecedor", "sk_fornecedor"),
        ("modalidade", dim_modalidade, "modalidade_id", "sk_modalidade"),
        ("localidade", dim_localidade, "uf_sigla", "sk_localidade"),
    ]
    dimensoes_resultado = {}
    for nome_dim, dim, chave, sk in dimensoes:
        # PRONTO: reserva sk=-1 para chaves ausentes, sem misturar com fornecedores conhecidos.
        dim = dim.dropna(subset=[chave]).copy()
        if fato[chave].isna().any() or not fato[chave].dropna().isin(dim[chave]).all():
            reservado = -1 if chave == "modalidade_id" else ("??" if chave == "uf_sigla" else "NAO-INFORMADO")
            if reservado in dim[chave].values:
                raise ValueError(f"Chave reservada ja utilizada: {chave}")
            linha = {c: "Não informado" for c in dim.columns}
            linha.update({chave: reservado, sk: -1})
            dim.loc[len(dim) if dim.empty else dim.index.max() + 1] = linha
        # fato[sk] recebe a coluna chave trocada pelo dicionario: fato[chave].map(dict(zip(dim[chave], dim[sk])))
        fato[sk] = fato[chave].map(dict(zip(dim[chave], dim[sk])))
        fato[sk] = fato[sk].fillna(-1).astype(int)
        dimensoes_resultado[nome_dim] = dim

    dim_orgao = dimensoes_resultado["orgao"]
    dim_fornecedor = dimensoes_resultado["fornecedor"]
    dim_modalidade = dimensoes_resultado["modalidade"]
    dim_localidade = dimensoes_resultado["localidade"]

    if fato.duplicated(["numero_controle_pncp", "numero_item"]).any():
        raise ValueError("A fato contém mais de uma linha para a chave compra + item.")

    colunas = ["numero_controle_pncp", "numero_item", "sk_orgao", "sk_fornecedor", "sk_modalidade", "sk_localidade",
               "data_publicacao", "data_homologacao", "descricao_item", "perfil_gasto", "quantidade",
               "valor_unitario_estimado", "valor_total_estimado", "valor_unitario_homologado", "valor_total_homologado",
               "comparavel", "economia_valor", "dias_ciclo"]
    fato = fato[colunas]

    # =========================================================================================
    # ETAPA 10 - SALVAR E CONFERIR (pronto)
    # =========================================================================================
    config.PASTA_GOLD.mkdir(parents=True, exist_ok=True)
    for nome, tabela in [("fato_item_contratado", fato), ("dim_orgao", dim_orgao), ("dim_fornecedor", dim_fornecedor),
                         ("dim_modalidade", dim_modalidade), ("dim_localidade", dim_localidade)]:
        tabela.to_csv(config.PASTA_GOLD / f"{nome}.csv", index=False, encoding="utf-8")
    pd.DataFrame(contagens_rejeicao).to_csv(
        config.PASTA_GOLD / "resumo_rejeicoes.csv", index=False, encoding="utf-8"
    )

    comp = fato["comparavel"] == 1
    est_comp = fato.loc[comp, "valor_total_estimado"].sum()
    print("\n=== CONFERENCIA com o anexo 8 do enunciado (prova real) ===")
    print(f"itens na fato ............ {len(fato)}      (6126)")
    print(f"contratacoes distintas ... {fato['numero_controle_pncp'].nunique()}      (1962)")
    print(f"fornecedores ............. {len(dim_fornecedor)}      (2652)")
    print(f"orgaos (CNPJ) ............ {len(dim_orgao)}       (363)")
    print(f"volume homologado ........ R$ {fato['valor_total_homologado'].sum():,.2f}      (8.044.498.805,74 no formato brasileiro)")
    print(f"itens comparaveis ........ {comp.sum()}      (5457)")
    if est_comp > 0:
        economia_pct = 100 * fato.loc[comp, "economia_valor"].sum() / est_comp
        print(f"economia percentual ...... {economia_pct:.2f}%      (14,46%)")
    else:
        print("economia percentual ...... vazio (nenhum item comparável)")
    print(f"ciclo medio / maximo ..... {fato['dias_ciclo'].mean():.1f} / {fato['dias_ciclo'].max():.0f} dias      (48,1 / 611)")
    print(f"itens sem ciclo .......... {fato['dias_ciclo'].isna().sum()}      (230)")
    print("perfil (% do volume) ..... ", (100 * fato.groupby("perfil_gasto")["valor_total_homologado"].sum()
                                         / fato["valor_total_homologado"].sum()).round(1).to_dict(), "    (referência: Obras 60,8 | Serviços 36,6 | Bens 2,6)")
    return {
        "fato": fato,
        "dim_orgao": dim_orgao,
        "dim_fornecedor": dim_fornecedor,
        "dim_modalidade": dim_modalidade,
        "dim_localidade": dim_localidade,
        "rejeicoes": pd.DataFrame(contagens_rejeicao),
    }


def main():
    """Executa Bronze → Silver → Gold em sequência pela linha de comando."""
    gerar_silver()
    return gerar_gold()


if __name__ == "__main__":
    main()
