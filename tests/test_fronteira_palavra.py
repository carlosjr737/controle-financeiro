"""Padrao de regra casa no COMECO de uma palavra, nao no meio de outra.

29/12/2026, varredura do extrato do ano. O casamento por substring era solto
demais e colava categoria errada em quem so tinha letras em comum:

    regra "SEGURO" (Seguro Carro)  pegava  "PAGSEGURO TECNOLOGIA"
    regra "POSTO"  (Combustivel)   pegava  "ZP*IMPOSTOS"
    regra "DONALD39S"              pegava  "MCDONALD39S"

Sao poucos lancamentos, mas e o erro que mais custa confianca: o dono olha a
DRE, ve imposto somado em combustivel, e para de acreditar no resto.

A correcao exige que o padrao comece onde comeca uma palavra (inicio do texto
ou depois de um caractere que nao e letra nem numero). Continua valendo o
casamento no fim ("MCDONALD" pega "MCDONALDS") e depois de separador de
maquininha ("UBER" pega "DL*UBERRIDES").

Contrapartida aceita: um padrao generico deixa de pegar nome composto em que
ele aparece colado ("POSTO" nao pega mais "RODOPOSTO DA SERRA"). Quem quiser
esse nome cria a regra dele — que e o certo, porque a regra generica tambem
pegava IMPOSTOS.
"""
from controle_financeiro.normalizacao import normalizar_estabelecimento as norm
from controle_financeiro.classificador import casa_padrao


def chave(texto):
    return norm(texto)


def test_nao_casa_no_meio_de_outra_palavra():
    assert not casa_padrao("SEGURO", chave("Pix enviado para Pagseguro Tecnologia"))
    assert not casa_padrao("POSTO", chave("ZP*IMPOSTOS"))
    assert not casa_padrao("DONALD39S", chave("MCDONALD39S"))


def test_casa_no_comeco_do_texto():
    assert casa_padrao("MCDONALD", chave("MCDONALD39S"))
    assert casa_padrao("SUPER", chave("SUPERMERCADO E PADARIA"))


def test_casa_depois_de_espaco_ou_simbolo():
    assert casa_padrao("UBER", chave("DL*UBERRIDES"))
    assert casa_padrao("GUTIERREZ", chave("SUPER NOSSO GUTIERREZ F"))
    assert casa_padrao("CLAUDE", chave("ANTHROPIC* CLAUDE SUB"))


def test_padrao_generico_nao_pega_nome_composto():
    """Contrapartida documentada: quem quiser esse nome cria a regra dele."""
    assert not casa_padrao("POSTO", chave("RODOPOSTO DA SERRA"))
    assert casa_padrao("RODOPOSTO", chave("RODOPOSTO DA SERRA"))


def test_classificador_nao_manda_imposto_pra_combustivel():
    from controle_financeiro.db import criar_engine, criar_sessao, Base
    from controle_financeiro.models import Categoria, Regra
    from controle_financeiro.classificador import Classificador
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); s = criar_sessao(e)
    comb = Categoria(nome="Combustivel"); s.add(comb); s.flush()
    s.add(Regra(padrao="POSTO", categoria_id=comb.id, prioridade=150,
                origem="planilha"))
    s.commit()
    c = Classificador(s)
    assert c.classificar("POSTO DA PRACA").categoria_nome == "Combustivel"
    assert c.classificar("ZP*IMPOSTOS").categoria_nome is None
