# -*- coding: utf-8 -*-
"""O que uma entrada de dinheiro do DK e — e o que o valor NAO prova.

O extrato so traz "Pix recebido de Dk Studio", a data e o valor. Nada ali diz
se aquilo e salario, reembolso de um custo pago na conta pessoal, ou
distribuicao de lucro. Quem decidia isso era palpite por tamanho ("passou de
dez mil, entao e lucro") — e foi assim que uma devolucao, dinheiro que entrou e
voltou no mesmo dia, virou "Distribuicao de Lucro" na DRE e inflou a receita do
mes.

A regra aqui e outra: o valor so classifica quando ele PROVA, isto e, quando
cai numa faixa que o dono conferiu e deixou escrita. Fora de todas as faixas o
lancamento fica PENDENTE e o robo pergunta no Telegram. Errar uma faixa para
menos custa uma pergunta a mais; nunca um numero errado na DRE.

As faixas NAO moram aqui. Salario de familia e valor de fornecedor sao dado
privado e este repositorio e publico: elas vivem na aba "Valores DK" da
planilha, que so quem tem acesso a ela le. Este modulo recebe as faixas prontas
e nao conhece nenhum numero — por isso da pra testar com valores inventados.

Precedencia: vence a PRIMEIRA faixa que casa, na ordem em que a aba lista. A
faixa mais ampla (o teto do reembolso) vai por ultimo, senao ela engole as
especificas que vem antes.
"""
from dataclasses import dataclass

CENTAVO = 0.005


@dataclass(frozen=True)
class Faixa:
    """Uma linha da aba "Valores DK": de quanto a quanto, e o que e.

    Valor unico se escreve com `de` igual a `ate`.
    """
    de: float
    ate: float
    categoria: str
    nota: str = ""

    def pega(self, valor: float) -> bool:
        return (self.de - CENTAVO) <= valor <= (self.ate + CENTAVO)


def eh_do_dk(descricao: str | None) -> bool:
    """A escola aparece no extrato com mais de uma razao social.

    O que todas tem em comum e o nome fantasia, entao e por ele que da pra
    reconhecer as tres de uma vez.
    """
    return "dk studio" in (descricao or "").strip().lower()


def classificar_entrada_dk(valor: float,
                           faixas: "tuple[Faixa, ...] | list[Faixa]"
                           ) -> "tuple[str | None, str]":
    """Devolve (categoria, motivo). Categoria None quer dizer PERGUNTE.

    `valor` pode vir negativo: entrada e gravada com sinal trocado.
    """
    v = abs(valor)
    for f in faixas:
        if f.pega(v):
            alvo = (f"valor fixo de {f.nota}" if f.de == f.ate
                    else f"faixa de {f.nota}")
            return f.categoria, alvo or "faixa conferida pelo dono"

    if not faixas:
        return None, ("nao ha faixa nenhuma conferida para o DK: enquanto a aba "
                      "'Valores DK' estiver vazia o robo pergunta tudo")

    maior = max(f.ate for f in faixas)
    return None, (f"entrada do DK fora de todas as faixas conferidas (a maior "
                  f"vai ate {maior:,.2f}): pode ser distribuicao de lucro ou "
                  f"reembolso grande — so o dono sabe")
