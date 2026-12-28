from dataclasses import dataclass
from typing import Callable, Optional
from controle_financeiro.models import Regra, Categoria
from controle_financeiro.normalizacao import normalizar_estabelecimento

@dataclass
class Resultado:
    categoria_nome: Optional[str]
    confianca: float
    origem: str          # "regra" | "substring" | "fallback" | "pendente"
    motivo: str = ""

class Classificador:
    MIN_SUBSTRING = 4        # menos que isso casa com qualquer coisa
    PRIORIDADE_ESCRITA = 150  # daqui pra cima, foi gente que escreveu

    def __init__(self, sessao, fallback: Optional[Callable[[str, list], Optional[str]]] = None):
        self.sessao = sessao
        self.fallback = fallback

    def _nome(self, categoria_id) -> Optional[str]:
        cat = self.sessao.get(Categoria, categoria_id)
        return cat.nome if cat else None

    def classificar(self, estabelecimento: str) -> Resultado:
        chave = normalizar_estabelecimento(estabelecimento)

        # 1) regra exata
        regra = (self.sessao.query(Regra).filter_by(padrao=chave)
                 .order_by(Regra.prioridade.desc()).first())
        if regra:
            return Resultado(self._nome(regra.categoria_id), 1.0, "regra",
                             f"match exato '{chave}'")

        # 2) substring: vence o padrao MAIS ESPECIFICO, nao o primeiro que
        # aparecer. Antes a ordem do banco decidia a categoria — foi assim que
        # o pagamento do plano de saude virou Ifood. Padrao curto nao vale:
        # casa com quase tudo e so gera ruido.
        candidatos = [r for r in self.sessao.query(Regra).all()
                      if r.padrao and len(r.padrao) >= self.MIN_SUBSTRING
                      and r.padrao in chave]
        if candidatos:
            melhor = max(candidatos,
                         key=lambda r: (len(r.padrao), r.prioridade or 0))
            # Regra que uma PESSOA escreveu (aba ou correção pelo botão) vale
            # como certeza e tira o lançamento da fila. Regra aprendida sozinha
            # do histórico continua sendo palpite, e fica pra conferir.
            escrita = (melhor.prioridade or 0) >= self.PRIORIDADE_ESCRITA
            return Resultado(self._nome(melhor.categoria_id),
                             1.0 if escrita else 0.7, "substring",
                             f"padrao '{melhor.padrao}' contido em '{chave}'")

        # 3) fallback injetavel (LLM no Plano 3)
        if self.fallback:
            cats = [c.nome for c in self.sessao.query(Categoria).all()]
            nome = self.fallback(chave, cats)
            if nome:
                return Resultado(nome, 0.5, "fallback", "sugerido pelo fallback")

        return Resultado(None, 0.0, "pendente", "sem regra nem fallback")
