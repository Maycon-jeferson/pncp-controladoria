"""Funções de limpeza e testes de exemplo para os dados brutos do PNCP."""

from datetime import date, datetime
from math import isfinite

# Marcadores que indicam ausência em campos textuais.
NULOS = {
    "N/A", "NULL", "NONE", "NAN", "-", "0", "SEM INFORMAÇÃO", "SEM INFORMACAO",
    "NÃO INFORMADO", "NAO INFORMADO", "NÃO SE APLICA", "NAO SE APLICA",
}

FORMATOS_DATA = [
    "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d", "%Y%m%d",
]


def remover_invisiveis(texto):
    """Remove caracteres invisíveis de largura zero e BOM."""
    for caractere in ["\u200b", "\u200c", "\u200d", "\ufeff"]:
        texto = texto.replace(caractere, "")
    return texto


def consertar_acento(texto):
    """Corrige texto UTF-8 que foi interpretado como Latin-1, quando possível."""
    try:
        return texto.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return texto


def tirar_espacos(texto):
    """Remove espaços das pontas e reduz espaços internos repetidos."""
    return " ".join(texto.split())


def eh_nulo(texto, zero_eh_nulo=True):
    """Reconhece vazio e marcadores de ausência; o zero depende do tipo do campo."""
    if texto is None:
        return True
    chave = tirar_espacos(str(texto)).upper()
    if chave == "":
        return True
    if chave == "0":
        return zero_eh_nulo
    return chave in NULOS


def limpar_texto(texto, zero_eh_nulo=True):
    """Remove invisíveis, corrige mojibake, normaliza espaços e converte nulos em None."""
    if texto is None:
        return None
    texto = remover_invisiveis(str(texto))
    texto = consertar_acento(texto)
    texto = tirar_espacos(texto)
    if eh_nulo(texto, zero_eh_nulo=zero_eh_nulo):
        return None
    return texto


def padronizar_nome(texto):
    """Limpa e padroniza texto em maiúsculas, com espaço ao redor de hífens."""
    texto = limpar_texto(texto)
    if texto is None:
        return None
    return tirar_espacos(texto.upper().replace("-", " - "))


def limpar_documento(texto, tipo_pessoa=None):
    """Remove máscara e restaura zeros à esquerda conforme o tipo conhecido.

    PJ tem 14 dígitos e PF tem 11. PE é preservado em maiúsculas. Para tipo
    ausente, comprimentos acima de 11 indicam CNPJ; os demais indicam CPF.
    Letras e símbolos alheios a máscaras são rejeitados para não fabricar IDs.
    """
    texto = limpar_texto(texto)
    if texto is None:
        return None
    tipo = str(tipo_pessoa or "").strip().upper()
    if tipo == "PE":
        return texto.upper()
    if any(not (c.isdigit() or c.isspace() or c in ".-/()") for c in texto):
        return None
    digitos = "".join(c for c in texto if c.isdigit())
    if not digitos:
        return None
    if tipo == "PJ":
        tamanho = 14
    elif tipo == "PF":
        tamanho = 11
    else:
        tamanho = 14 if len(digitos) > 11 else 11
    if len(digitos) > tamanho:
        return None
    return digitos.zfill(tamanho)


def _grupos_milhar_validos(texto, separador):
    """Valida um inteiro com grupos de milhar de três dígitos."""
    grupos = texto.split(separador)
    return (
        bool(grupos)
        and grupos[0].isdigit()
        and 1 <= len(grupos[0]) <= 3
        and all(grupo.isdigit() and len(grupo) == 3 for grupo in grupos[1:])
    )


def converter_numero(texto):
    """Converte número textual usando a regra de separadores do projeto.

    Um separador isolado é decimal; repetição válida em grupos de três é milhar.
    Com ponto e vírgula, o último separador é decimal. Aceita R$, espaços,
    sinais negativos no início/fim e negativos entre parênteses.
    """
    texto = limpar_texto(texto, zero_eh_nulo=False)
    if texto is None:
        return None
    texto = "".join(texto.replace("R$", "").replace("$", "").split())
    texto = texto.replace("−", "-")

    negativo = False
    if texto.startswith("(") and texto.endswith(")"):
        negativo = True
        texto = texto[1:-1]
        if texto.startswith(("-", "+")) or texto.endswith("-"):
            return None
    elif texto.startswith("-") or texto.endswith("-"):
        negativo = True
        texto = texto[1:] if texto.startswith("-") else texto[:-1]
    elif texto.startswith("+"):
        texto = texto[1:]

    if not texto or not any(c.isdigit() for c in texto):
        return None
    if any(not (c.isdigit() or c in ".,") for c in texto):
        return None

    if "." in texto and "," in texto:
        decimal_sep = "." if texto.rfind(".") > texto.rfind(",") else ","
        milhar_sep = "," if decimal_sep == "." else "."
        if texto.count(decimal_sep) != 1:
            return None
        inteiro, decimal = texto.rsplit(decimal_sep, 1)
        if not decimal.isdigit() or not _grupos_milhar_validos(inteiro, milhar_sep):
            return None
        texto = inteiro.replace(milhar_sep, "") + "." + decimal
    elif "." in texto or "," in texto:
        separador = "." if "." in texto else ","
        if texto.count(separador) == 1:
            inteiro, decimal = texto.split(separador)
            if not inteiro.isdigit() or not decimal.isdigit():
                return None
            texto = inteiro + "." + decimal
        else:
            if not _grupos_milhar_validos(texto, separador):
                return None
            texto = texto.replace(separador, "")

    try:
        numero = float(texto)
    except (ValueError, OverflowError):
        return None
    if not isfinite(numero):
        return None
    return -numero if negativo else numero


def converter_data(texto):
    """Converte os formatos de data conhecidos; devolve date ou None.

    Horas após a data são descartadas. Só são aceitos anos de 2000 a 2030.
    """
    texto = limpar_texto(texto)
    if texto is None:
        return None
    texto = texto[:10]
    for formato in FORMATOS_DATA:
        try:
            data_convertida = datetime.strptime(texto, formato).date()
        except ValueError:
            continue
        if 2000 <= data_convertida.year <= 2030:
            return data_convertida
        return None
    return None


def corrigir_data_resultado(data_publicacao, data_resultado):
    """Anula resultado anterior à publicação; mantém resultado no mesmo dia."""
    if data_resultado is None:
        return None
    if data_publicacao is not None and data_resultado < data_publicacao:
        return None
    return data_resultado


# Casos executáveis por `python -m src.limpeza`.
CASOS = [
    ("tirar_espacos", ("  Ana\u00a0  Maria ",), "Ana Maria"),
    ("eh_nulo", ("N/A",), True), ("eh_nulo", (" SEM INFORMAÇÃO ",), True),
    ("eh_nulo", ("",), True), ("eh_nulo", (None,), True),
    ("eh_nulo", ("Ana",), False), ("eh_nulo", ("0", True), True),
    ("eh_nulo", ("0", False), False), ("eh_nulo", ("NÃO SE APLICA",), True),
    ("limpar_texto", ("AquisiÃ§Ã£o de mÃ³veis",), "Aquisição de móveis"),
    ("limpar_texto", ("Aquisição",), "Aquisição"),
    ("limpar_texto", ("  Ministério  da   Saúde  ",), "Ministério da Saúde"),
    ("limpar_texto", ("n/a",), None), ("limpar_texto", ("\u00a0",), None),
    ("limpar_texto", ("0",), None), ("limpar_texto", ("0", False), "0"),
    ("padronizar_nome", ("  Ministério  da   Saúde  ",), "MINISTÉRIO DA SAÚDE"),
    ("padronizar_nome", ("Pregão-Eletrônico",), "PREGÃO - ELETRÔNICO"),
    ("limpar_documento", ("11.222.333/0001-81", "PJ"), "11222333000181"),
    ("limpar_documento", ("11222333000181", None), "11222333000181"),
    ("limpar_documento", ("1222333000181", "PJ"), "01222333000181"),
    ("limpar_documento", ("360305000104", "PJ"), "00360305000104"),
    ("limpar_documento", ("111.444.777-35", "PF"), "11144477735"),
    ("limpar_documento", ("1234567890", "PF"), "01234567890"),
    ("limpar_documento", ("\u00a011222333000181 ", "PJ"), "11222333000181"),
    ("limpar_documento", ("N/A", "PJ"), None), ("limpar_documento", ("-", "PJ"), None),
    ("limpar_documento", ("ABC123", "PE"), "ABC123"),
    ("limpar_documento", ("ABC123", "PJ"), None),
    ("limpar_documento", ("123456789012345", "PJ"), None),
    ("converter_numero", ("R$ 1.234,56",), 1234.56),
    ("converter_numero", ("1,234.56",), 1234.56),
    ("converter_numero", ("1234.56",), 1234.56), ("converter_numero", ("1.234",), 1.234),
    ("converter_numero", ("0,754",), 0.754), ("converter_numero", ("746.815",), 746.815),
    ("converter_numero", ("1.234.567",), 1234567.0),
    ("converter_numero", ("1,234,567",), 1234567.0),
    ("converter_numero", ("12,5",), 12.5),
    ("converter_numero", ("1.234.567,89",), 1234567.89),
    ("converter_numero", ("1,234,567.89",), 1234567.89),
    ("converter_numero", ("R$ -12,50",), -12.5),
    ("converter_numero", ("(1.500,00)",), -1500.0),
    ("converter_numero", ("(250,00)",), -250.0),
    ("converter_numero", ("1.500,00-",), -1500.0),
    ("converter_numero", ("R$\u00a02.000,00",), 2000.0),
    ("converter_numero", ("493231.6000",), 493231.6),
    ("converter_numero", ("0",), 0.0), ("converter_numero", ("N/A",), None),
    ("converter_numero", ("",), None), ("converter_numero", ("1.23.4",), None),
    ("converter_data", ("2025-03-10T08:30:00",), date(2025, 3, 10)),
    ("converter_data", ("10/03/2025",), date(2025, 3, 10)),
    ("converter_data", ("10-03-2025",), date(2025, 3, 10)),
    ("converter_data", ("2025/03/10",), date(2025, 3, 10)),
    ("converter_data", ("20250310",), date(2025, 3, 10)),
    ("converter_data", ("10/03/2025 14:20",), date(2025, 3, 10)),
    ("converter_data", ("10.03.2025",), date(2025, 3, 10)),
    ("converter_data", ("31/02/2025",), None),
    ("converter_data", ("0001-01-01",), None),
    ("converter_data", ("-",), None), ("converter_data", ("",), None),
    ("corrigir_data_resultado", (date(2025, 3, 10), date(2025, 3, 9)), None),
    ("corrigir_data_resultado", (date(2025, 3, 10), date(2025, 3, 10)), date(2025, 3, 10)),
    ("corrigir_data_resultado", (None, date(2025, 3, 10)), date(2025, 3, 10)),
]


def testar():
    """Executa os casos de exemplo e informa se algum resultado divergiu."""
    import sys

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    acertos = 0
    for nome, argumentos, esperado in CASOS:
        try:
            obtido = globals()[nome](*argumentos)
            ok = obtido == esperado
        except Exception as erro:
            obtido, ok = f"erro: {type(erro).__name__}", False
        acertos += ok
        if not ok:
            print(f"✘ {nome}{argumentos} esperado {esperado!r}, obtido {obtido!r}")
    total = len(CASOS)
    print(f"\n{acertos} de {total} exemplos certos" + (" ✔ tudo certo" if acertos == total else " -> confira os casos acima"))
    return acertos == total


if __name__ == "__main__":
    raise SystemExit(0 if testar() else 1)
