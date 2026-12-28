"""Tira segredo de qualquer texto antes dele virar mensagem.

Motivo (28/12/2026): um timeout de rede foi enviado cru no Telegram e levou
junto o endereço da API — que carrega o token do bot. Texto de erro é a via
mais comum de vazamento, porque ninguém escreve o segredo de propósito.

Não adivinha o que "parece" segredo: mascara os valores que o robô conhece (as
variáveis de ambiente) e o trecho da URL do Telegram onde o token mora.
"""
import os
import re

OCULTO = "<oculto>"

# variáveis que, se aparecerem num texto, têm que sumir
VARIAVEIS = ("TELEGRAM_BOT_TOKEN", "CRON_SECRET", "BANCO_MCP_TOKEN",
             "LLM_API_KEY", "DATABASE_URL", "GOOGLE_SERVICE_ACCOUNT_JSON")

_URL_TELEGRAM = re.compile(r"/bot[^/\s]+/")


def segredos_do_ambiente() -> list:
    return [os.environ.get(v) for v in VARIAVEIS]


def sem_segredos(texto, segredos=None) -> str:
    """`segredos` padrão = os valores das variáveis de ambiente conhecidas."""
    if not texto:
        return ""
    limpo = str(texto)
    for s in (segredos if segredos is not None else segredos_do_ambiente()):
        # valor curto demais mascararia o texto inteiro; ignora
        if s and len(str(s)) >= 8:
            limpo = limpo.replace(str(s), OCULTO)
    return _URL_TELEGRAM.sub(f"/bot{OCULTO}/", limpo)
