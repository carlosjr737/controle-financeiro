"""O nome da pessoa nao pode ser comido pelo prefixo do banco.

29/12/2026: o dono olhou a fila e disse que o sistema nao estava puxando o nome
todo do prestador. O sistema puxava: a descricao no extrato vem inteira, "Pix
enviado para <nome completo>". Quem cortava era a LISTA, em 26 caracteres — e
"Pix enviado para " ocupa 17. Sobravam nove letras do nome.

Isso aconteceu com todo Pix, sempre no mesmo ponto, e levou o dono a vetar uma
regra por achar que o nome real era o pedaco que ele via.

Nomes aqui sao ficticios de proposito: o repo e publico.
"""
from controle_financeiro.apresentacao import nome_para_tela
from controle_financeiro.db import criar_engine, criar_sessao, Base
from controle_financeiro.models import Transacao
from controle_financeiro.consultas import pendentes_texto


def test_pix_mostra_o_nome_da_pessoa_e_nao_o_prefixo():
    # antes a linha parava em "Pix enviado para Mariana Fi"
    assert nome_para_tela("Pix enviado para Mariana Figueiredo Alves") == "Mariana Figueiredo Alves"


def test_pagamento_mostra_o_fornecedor():
    assert nome_para_tela("Pagamento para SEGURADORA SAUDE S A") == "SEGURADORA SAUDE S A"


def test_nome_sem_prefixo_fica_como_esta():
    assert nome_para_tela("SORVETERIA DO LARGO") == "SORVETERIA DO LARGO"


def test_nome_longo_demais_avisa_que_foi_cortado():
    saida = nome_para_tela("Pix enviado para Joana Aparecida dos Santos Pereira", limite=26)
    assert len(saida) <= 26
    assert saida.startswith("Joana Aparecida")
    assert saida.endswith("…")


def test_descricao_que_e_so_prefixo_nao_vira_linha_sem_nome():
    assert nome_para_tela("Pix enviado para") == "Pix enviado para"


def test_prefixo_no_meio_do_nome_nao_e_removido():
    # so corta o comeco: uma loja chamada assim continua inteira
    assert nome_para_tela("CASA PAGAMENTO PARA TODOS", limite=40) == "CASA PAGAMENTO PARA TODOS"


def test_fila_do_telegram_mostra_o_sobrenome():
    """O teste que importa: a lista que o dono le."""
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); s = criar_sessao(e)
    s.add(Transacao(estabelecimento="Pix enviado para Mariana Figueiredo Alves",
                    valor=540.0, data="2026-12-14", mes_competencia="2026-12",
                    status_classificacao="pendente", confianca=0.0))
    s.commit()
    txt = pendentes_texto(s, "2026-12")
    assert "Figueiredo" in txt      # antes a linha parava em "Mariana Fi"


def test_pagamento_de_fatura_fica_inteiro():
    """Achado ao rodar a funcao nos 3.297 lancamentos reais: aqui o "de" faz
    parte do sentido. Tirar o prefixo deixaria a linha como "FATURA"."""
    assert nome_para_tela("PAGAMENTO DE FATURA") == "PAGAMENTO DE FATURA"


def test_artigo_solto_depois_do_prefixo_nao_vira_nome():
    """Mesmo achado: "...enviada para A CONTA INVESTIMENTO" sobrava como
    "A CONTA INVESTIMENTO"."""
    assert (nome_para_tela("TRANSFERÊNCIA ENVIADA PARA A CONTA INVESTIMENTO")
            == "CONTA INVESTIMENTO")
    assert (nome_para_tela("TRANSFERÊNCIA RECEBIDA DA CONTA INVESTIMENTO")
            == "CONTA INVESTIMENTO")


def test_nenhuma_descricao_real_fica_sem_nome():
    """Varredura nos formatos que o banco usa: nenhuma linha pode acabar vazia."""
    formatos = ["PIX ENVIADO PARA FULANO DE TAL", "PIX RECEBIDO DE CICLANO",
                "PIX DEVOLVIDO PARA BELTRANO", "PAGAMENTO PARA EMPRESA X",
                "PAGAMENTO DE FATURA", "PAGAMENTO RECEBIDO",
                "TRANSFERÊNCIA ENVIADA PARA A CONTA INVESTIMENTO",
                "TED ENVIADA PARA EMPRESA Y", "DEPOSITO RECEBIDO DE ALGUEM",
                "SUPERMERCADO DO BAIRRO", "IFD*LANCHONETE"]
    for f in formatos:
        assert nome_para_tela(f).strip(), f
