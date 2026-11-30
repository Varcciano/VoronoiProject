#com_tempo_infinito_tudo_eh_possivel
from array import array
from collections import deque
from functools import lru_cache
from math import inf


RODADAS = 6
CANDIDATOS_POR_JOGADA = 16
LIMITE_LISTA_REDUZIDA = 64


@lru_cache(maxsize=1)
def _matriz_distancias(adjacencia):
    n = len(adjacencia)
    matriz = []
    for origem in range(n):
        distancias = [n] * n
        distancias[origem] = 0
        fila = deque([origem])
        faltam = n - 1
        while faltam:
            atual = fila.popleft()
            distancia = distancias[atual] + 1
            for vizinho in adjacencia[atual]:
                if distancias[vizinho] == n:
                    distancias[vizinho] = distancia
                    fila.append(vizinho)
                    faltam -= 1
        matriz.append(array("I", distancias))
    return matriz


def _incluir_centro(distancias, novo_centro):
    return [a if a < b else b for a, b in zip(distancias, novo_centro)]


class _Busca:
    def __init__(self, matriz, pesos):
        self.matriz = matriz
        self.pesos = pesos
        self.influencia = [None] * len(pesos)
        n = len(pesos)
        self.lista_reduzida = n > LIMITE_LISTA_REDUZIDA
        if n <= CANDIDATOS_POR_JOGADA:
            self.largura = CANDIDATOS_POR_JOGADA
        else:
            self.largura = max(4, min(10, 10 * LIMITE_LISTA_REDUZIDA // n))

    def prioridade(self, jogada):
        saldo, vertice = jogada
        if self.influencia[vertice] is None:
            self.influencia[vertice] = sum(
                peso / (1 + distancia)
                for peso, distancia in zip(self.pesos, self.matriz[vertice])
            )
        return saldo, self.influencia[vertice], -vertice

    def pontuar_jogadas(self, livres, minhas, adversario):
        saldo = 0
        disputados = []
        for i, (minha, outra, peso) in enumerate(zip(minhas, adversario, self.pesos)):
            if minha < outra:
                saldo += peso
            elif minha > outra:
                saldo -= peso
                disputados.append((i, outra, peso, 2 * peso))
            else:
                disputados.append((i, outra, 0, peso))

        # Um novo centro só pode mudar a posse do que ainda não conquistamos.
        for vertice in livres:
            distancias = self.matriz[vertice]
            ganho = 0
            for i, limite, empate, conquista in disputados:
                distancia = distancias[i]
                if distancia < limite:
                    ganho += conquista
                elif distancia == limite:
                    ganho += empate
            yield saldo + ganho, vertice

    def ordenar(self, livres, minhas, adversario):
        return [
            vertice
            for _, vertice in sorted(
                self.pontuar_jogadas(livres, minhas, adversario),
                key=self.prioridade,
                reverse=True,
            )
        ]

    def valor(self, livres, minhas, adversario, restantes, alfa, beta):
        melhor = -inf
        if restantes == 1:
            for saldo, _ in self.pontuar_jogadas(livres, minhas, adversario):
                melhor = max(melhor, saldo)
                if melhor >= beta:
                    break
            return melhor

        candidatos = self.ordenar(livres, minhas, adversario)[:self.largura]
        for vertice in candidatos:
            proximos_livres = [v for v in livres if v != vertice]
            novas_distancias = _incluir_centro(minhas, self.matriz[vertice])
            # Negamax: a visão do próximo jogador inverte os times e o saldo.
            valor = -self.valor(
                proximos_livres, adversario, novas_distancias, restantes - 1, -beta, -alfa,
            )
            melhor = max(melhor, valor)
            alfa = max(alfa, melhor)
            if alfa >= beta:
                break
        return melhor

    def escolher(self, livres, minhas, adversario, restantes):
        if restantes == 1:
            _, vertice = max(
                self.pontuar_jogadas(livres, minhas, adversario),
                key=lambda jogada: jogada[0],
            )
            return vertice

        ordem = self.ordenar(livres, minhas, adversario)
        candidatos = ordem
        if restantes > 2 or self.lista_reduzida:
            candidatos = ordem[:CANDIDATOS_POR_JOGADA]
        if self.lista_reduzida and restantes > 2:
            rivais = ordem if minhas == adversario else self.ordenar(livres, adversario, minhas)
            # A lista reduz os lances simulados. Todos os pesos entram no placar.
            livres = list(dict.fromkeys(ordem[:32] + rivais[:32]))

        melhor, saldo_melhor = candidatos[0], -inf
        for vertice in candidatos:
            proximos_livres = [v for v in livres if v != vertice]
            novas_distancias = _incluir_centro(minhas, self.matriz[vertice])
            saldo = -self.valor(
                proximos_livres, adversario, novas_distancias, restantes - 1, -inf, -saldo_melhor,
            )
            if saldo > saldo_melhor:
                melhor, saldo_melhor = vertice, saldo
        return melhor


def com_tempo_infinito_tudo_eh_possivel(grafo):
    """Escolhe um vértice livre num grafo simples e conexo."""
    vertices = list(grafo)
    times = [grafo.nodes[v]["time"] for v in vertices]
    livres = [i for i, time in enumerate(times) if time == 0]
    if not livres:
        raise ValueError("O grafo não tem vértices livres.")
    if len(livres) == 1:
        return vertices[livres[0]]

    indices = {vertice: i for i, vertice in enumerate(vertices)}
    adjacencia = tuple(
        tuple(indices[vizinho] for vizinho in grafo[vertice])
        for vertice in vertices
    )
    matriz = _matriz_distancias(adjacencia)
    pesos = [grafo.nodes[v]["peso"] for v in vertices]

    n = len(vertices)
    # n representa a distância de um time que ainda não colocou centro.
    distancias = {1: [n] * n, 2: [n] * n}
    for i, time in enumerate(times):
        if time:
            distancias[time] = _incluir_centro(distancias[time], matriz[i])

    restantes = min(len(livres), max(1, RODADAS - (n - len(livres))))
    busca = _Busca(matriz, pesos)
    escolha = busca.escolher(livres, distancias[1], distancias[2], restantes)
    return vertices[escolha]


estrategia = com_tempo_infinito_tudo_eh_possivel
