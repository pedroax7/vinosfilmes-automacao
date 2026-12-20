"""
CONFIGURAÇÕES DA PÁGINA
=======================
Este é o único arquivo que você precisa editar no dia a dia.
Mude os textos entre aspas e salve. Não mexa nos nomes à esquerda do "=".
"""

# ---------------------------------------------------------------
# Sua página
# ---------------------------------------------------------------
NOME_DA_PAGINA = "Sua Página de Cinema"   # aparece no rodapé do card
ARROBA = "@suapagina"                      # aparece no rodapé do card

# Tom das legendas. Escreva do jeito que você explicaria para um amigo.
TOM = (
    "Informativo e direto, mas com personalidade de quem ama cinema. "
    "Pode ter um toque leve de humor, sem forçar. Nada de sensacionalismo "
    "ou clickbait. Fala com o público brasileiro."
)

# Exemplos de legendas que você gosta (suas ou de páginas que te inspiram).
# A IA usa só como referência de ESTILO, nunca copia. Cole entre as aspas triplas.
EXEMPLOS_DE_ESTILO = """
"""

# ---------------------------------------------------------------
# Cores do card (formato hexadecimal, ex: "#E50914")
# ---------------------------------------------------------------
COR_DESTAQUE = "#F5C518"   # cor da etiqueta e detalhes (amarelo "claquete")
COR_FUNDO_1 = "#0B0B0F"    # degradê do fundo: cor de cima
COR_FUNDO_2 = "#1C1C28"    # degradê do fundo: cor de baixo
COR_TEXTO = "#FFFFFF"

# ---------------------------------------------------------------
# Horários (horário de Brasília) em que a automação te manda um
# post para aprovar. 5 horários = cerca de 5 posts por dia.
# Obs.: o GitHub pode atrasar alguns minutos.
# ---------------------------------------------------------------
FUSO = "America/Sao_Paulo"
HORARIOS = ["09:00", "12:00", "15:00", "18:00", "21:00"]

# ---------------------------------------------------------------
# Fontes de notícias (feeds RSS). Pode adicionar ou remover linhas.
# ---------------------------------------------------------------
FONTES = {
    "Deadline": "https://deadline.com/feed/",
    "The Hollywood Reporter": "https://www.hollywoodreporter.com/feed/",
    "Variety": "https://variety.com/feed/",
    "IndieWire": "https://www.indiewire.com/feed/",
    "TheWrap": "https://www.thewrap.com/feed/",
    "Collider": "https://collider.com/feed/",
}

# Só considera notícias publicadas nas últimas X horas
IDADE_MAXIMA_HORAS = 30

# Assuntos que a página cobre (a IA usa para escolher as notícias)
ASSUNTOS = (
    "Cinema em primeiro lugar: lançamentos, trailers, elencos, bilheteria, "
    "festivais, premiações (Oscar, Globo de Ouro etc.), diretores, sequências "
    "e franquias. Séries só quando forem muito grandes ou ligadas a filmes. "
    "Dê preferência ao que o público brasileiro mais vai querer saber e "
    "comentar. Evite notícias só de bastidores de negócios (contratos de "
    "agência, executivos trocando de cargo) a menos que sejam enormes."
)

# ---------------------------------------------------------------
# Inteligência artificial
# ---------------------------------------------------------------
MODELO_CLAUDE = "claude-opus-5-5"
