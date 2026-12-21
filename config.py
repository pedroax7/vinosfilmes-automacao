"""
CONFIGURAÇÕES DA PÁGINA
=======================
Mude os textos entre aspas e salve. Não mexa nos nomes à esquerda do "=".
O jeito de escrever (tom, assuntos, exemplos) fica no arquivo ESTILO.md.
"""

# ---------------------------------------------------------------
# Sua página (aparece no rodapé do card)
# ---------------------------------------------------------------
NOME_DA_PAGINA = "Vinos Filmes"
ARROBA = "@vinosfilmes"

# ---------------------------------------------------------------
# Cores do card (formato hexadecimal, ex: "#E50914")
# ---------------------------------------------------------------
COR_DESTAQUE = "#FFEC00"   # amarelo da logo (etiqueta e detalhes)
COR_FUNDO_1 = "#0B0B0F"    # degradê do fundo: cor de cima
COR_FUNDO_2 = "#1C1C28"    # degradê do fundo: cor de baixo
COR_TEXTO = "#FFFFFF"

# ---------------------------------------------------------------
# Quantos posts o Claude prepara por dia
# ---------------------------------------------------------------
POSTS_POR_DIA = 5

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
