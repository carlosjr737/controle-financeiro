"""Nenhuma mensagem do robo pode carregar segredo.

28/12: um timeout de rede virou mensagem no Telegram com o endereco da API
dentro — e o endereco da API do Telegram carrega o token do bot. Texto de erro
nunca pode ir cru pro chat.

A limpeza nao adivinha o que "parece" segredo: ela mascara os valores que o
robo conhece (as variaveis de ambiente) e o trecho de URL do Telegram, que e
onde o token aparece. Os valores dos testes sao palavras comuns de proposito —
este repositorio e publico.
"""
from controle_financeiro.sanitizar import sem_segredos


def test_mascara_o_valor_que_conhece():
    limpo = sem_segredos("falhou com abracadabra no meio", segredos=["abracadabra"])
    assert "abracadabra" not in limpo
    assert "falhou com" in limpo


def test_mascara_dentro_da_url_do_telegram_mesmo_sem_conhecer_o_valor():
    erro = ("HTTPSConnectionPool(host='api.telegram.org', port=443): Max retries "
            "exceeded with url: /botQUALQUERCOISA/sendMessage "
            "(Caused by ConnectTimeoutError)")
    limpo = sem_segredos(erro)
    assert "QUALQUERCOISA" not in limpo
    assert "ConnectTimeoutError" in limpo     # o diagnostico continua legivel
    assert "api.telegram.org" in limpo


def test_varios_segredos_de_uma_vez():
    limpo = sem_segredos("a=primeirovalor b=segundovalor",
                         segredos=["primeirovalor", "segundovalor"])
    assert "primeirovalor" not in limpo and "segundovalor" not in limpo


def test_valor_curto_nao_mascara_porque_apagaria_o_texto():
    """Guarda deliberada: um segredo de 2 ou 3 letras (ou uma variavel mal
    preenchida) mascararia pedaco de qualquer palavra da mensagem."""
    assert sem_segredos("comprei pao na padaria", segredos=["pao"]) == \
        "comprei pao na padaria"


def test_ignora_segredo_vazio_pra_nao_mascarar_tudo():
    assert sem_segredos("texto normal", segredos=["", None]) == "texto normal"


def test_texto_normal_passa_intacto():
    texto = "Gastos de hoje (3): R$ 240\n  - IFOOD R$ 120 (Ifood)"
    assert sem_segredos(texto) == texto


def test_valor_data_e_conta_nao_viram_mascara():
    texto = "2026-12-03 · Pix enviado para Fulano R$ 198 — conta 01467035-4"
    assert sem_segredos(texto) == texto


def test_aguenta_vazio_e_none():
    assert sem_segredos("") == ""
    assert sem_segredos(None) == ""


def test_o_envio_do_telegram_limpa_antes_de_mandar(monkeypatch):
    """Teste de fiacao: a limpeza tem que estar no caminho real de saida,
    nao so disponivel pra quem lembrar de chamar."""
    import deploy.telegram_envio as envio
    enviados = []

    class _FakeRequests:
        @staticmethod
        def post(url, json=None, timeout=None):
            enviados.append(json)

    monkeypatch.setitem(__import__("sys").modules, "requests", _FakeRequests)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "segredodobotbemcomprido")
    envio._api("sendMessage", {"chat_id": 1,
                               "text": "falhou: segredodobotbemcomprido"})
    assert enviados and "segredodobotbemcomprido" not in enviados[0]["text"]
