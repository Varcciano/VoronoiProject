"""
INTEGRANTES DO GRUPO:
- Daniel França
- Everton Junior
- Marcelo Duque
- Leonardo Gonçalves
- Heitor Samuel
- Leandro Leite

NOME DA ESTRATÉGIA: com_tempo_infinito_tudo_eh_possivel

SÍNTESE DA ESTRATÉGIA: 
Nos decidimos fazer uma estratégia que tente gerar uma previsibilidade das melhores
escolhas adversária, dada uma escolha feita por nós, funciona na mesma ideia de prever quantidade de jogadas
no xadrez so que adaptado ao jogo de diagrama de vertices de voronoi do projeto. Primeiro é feita a busca nos
vertices por meio de BFS, é armazenado em uma matriz, em que cada lista da matriz representa um vertice x e seus
itens representam as distâncias para outros vertices em ordem, se quisermos saber a distância de A para Z, checamos
matriz[A][Z] e vemos o numero que representa sua distância. Após isso parte para a logica principal que consiste em
simular as melhores jogadas que podemos fazer versus as melhores jogadas adversárias, essa simulação é feita com
base em um saldo geral que representa pontos da equipe - pontos do adversário, quão mais positivo o saldo melhor,
daí a simulçao busca analisar as melhores combinações de escolhas de vértices para que fiquemos com o maior saldo
possivel.  
"""
from collections import deque # biblioteca interna do python, deque é basicamente uma fila de duplo sentido, usamos para implementar o BFS.
from math import inf 

TOTAL_DE_CENTROS = 6 # Quantidade de centros disponiveis para escolha ao longo do jogo
LARGURA_RAIZ = 16 # basicamente a quantidade de vertices que testamos na primeira jogada do jogo de cada equipe
LARGURA_INTERNA = 10 # quantidade de vértices que testamos nas jogadas seguintes
# por que limitar? O nome da estrategia não foi escolhida a toa... O codigo demorava demais para rodar
# sem um limite de escolhas e faz total sentido.
# A complexidade é o produtório k=0 até 5 de (n-k)
# no pior caso (40 vértices) daria: 40x39x38x37x36x35 iterações o que da um consideravelmente grande

def busca_em_largura(adjacencia): # Função que realiza a busca em largura (BFS).
    n = len(adjacencia) # adjencia é a lista de vizinhos de determinado vértice 
    matriz = []
    for origem in range(n):
        distancias = [n] * n # n são vertices que ainda não foram alcançados. É meramente representativo.
        distancias[origem] = 0 # inicializamos uma origem com a distancia valendo 0.
        fila = deque([origem]) 
        while fila: # toda a logica principal da BFS, while fila itera enqunato houver elementos na fila.
            atual = fila.popleft() # ja guarda e exclui o elemento da fila
            nova_distancia = distancias[atual] + 1 # guarda a dsitancia para esse elemento
            for vizinho in adjacencia[atual]:
                if distancias[vizinho] == n: # se não há distancia (distancia == n) a distancia se torna a nova distancia
                    distancias[vizinho] = nova_distancia
                    fila.append(vizinho)
        matriz.append(distancias) # vai se formando uma pela matriz de distâncias.
    return matriz


def adicionar_centro(distancias, dist_do_centro): # recebe as distâncias e a distância até o centro mais próximo.
    return [a if a < b else b for a, b in zip(distancias, dist_do_centro)]


class _Busca: # aqui vamos definir como as buscas pelas escolhas vão funcionar.
    def __init__(self, matriz, pesos):
        self.matriz = matriz
        self.pesos = pesos
        self.influencia = [None] * len(pesos) # inicializamos a nossa influencia por padrão com None em cada peso.
        n = len(pesos)
        self.largura = LARGURA_RAIZ if n <= 16 else LARGURA_INTERNA # importante aqui, se o grafo tem até 16 vértices
        # pegamos todos, se não pegamos os 10 melhores vertices.

    def prioridade(self, jogada): # aqui decidimos como é a prioridade das escolhas.
        saldo, vertice = jogada # coletamos o saldo e o vertice analisado
        if self.influencia[vertice] is None: # se n possui influencia
            self.influencia[vertice] = sum(peso / (1 + distancia) for peso, distancia in zip(self.pesos, self.matriz[vertice]))
            # a influencia leva em consideração os vertices com mais pesos proximos.
        return saldo, self.influencia[vertice], -vertice # isso é retornado para uma tupla que vai ter a ordem de ordenação por
    # saldo depois influencia sobre aquele vertice se houver empate de saldo e se houver empate sob a influencia pega o vertice de menor indice.

    def avaliar_jogadas(self, livres, dist_minhas, dist_adversario):
        # essa função avaliar se vale ou n a pena pegar determinado vértice, ela calcula qual seria o saldo
        # se escolhermos ele
        saldo = 0
        disputados = []
        for i, (minha, dist_adv, peso) in enumerate(zip(dist_minhas, dist_adversario, self.pesos)):
            if minha < dist_adv: # fazemos o comparativo com as distancias desse vertice escolhido para os do adversário
                saldo += peso
            elif minha > dist_adv:
                saldo -= peso
                disputados.append((i, dist_adv, peso, 2 * peso))
            else:
                disputados.append((i, dist_adv, 0, peso))

        # Um novo centro só pode mudar a posse do que ainda não conquistamos.
        for vertice in livres:
            distancias = self.matriz[vertice]
            ganho = 0
            for i, limite, ganho_empate, ganho_superou in disputados: # nos avaliamos sempre para cada vertice, a distancia até os vertices do oponente
                # o ganho de saldo se superado e ganho em caso de empate qual será o nosso ganho de saldo.
                # nos percorremos somente vertices que valem a pena serem escolhidos que são so disputados. Se a distancia dele a até
                # centro escolhido for menor, ganhamos, se for no limite entre o nosso e o do adversario é empate e se for maior perdemos.
                # simulamos um voronoi aqui dentro basicamente.
                nova_distancia = distancias[i]
                if nova_distancia < limite:
                    ganho += ganho_superou
                elif nova_distancia == limite:
                    ganho += ganho_empate
            yield saldo + ganho, vertice

    def ordenar_pelos_melhores(self, livres, dist_minhas, dist_adversario): # ordena de forma decrescente pela prioridade
        return [vertice for _, vertice in sorted(self.avaliar_jogadas(livres, dist_minhas, dist_adversario), key=self.prioridade, reverse=True,)]

    def valor(self, livres, dist_minhas, dist_adversario, restantes, minimo_garantido, maximo_aceito):
        melhor = -inf # -inf funciona como o n la de cima, valor inicial que serve pra ser trocado por outro depois. 
        # em valor nos fazemos toda a logica do saldo para entender se estamos ou n em vantagem no jogo
        if restantes == 1: # se falta somente uma jogada quem joga pega a maior pontuação que gera o maior saldo possivel
            for saldo, _ in self.avaliar_jogadas(livres, dist_minhas, dist_adversario):
                melhor = max(melhor, saldo) # melhor deixa de ser infinito e passa a ser o saldo
                if melhor >= maximo_aceito:
                    break
            return melhor

        candidatos = self.ordenar_pelos_melhores(livres, dist_minhas, dist_adversario)[:self.largura]
        # ordena a jogada e fica com a quantidade definida na largura, 16 ou 10
        for vertice in candidatos:
            proximos_livres = [v for v in livres if v != vertice]
            novas_distancias = adicionar_centro(dist_minhas, self.matriz[vertice])
            # aqui simulamos as jogadas, escolhe o vertice central, faz os vertices deixarem de ser livres... 
            valor = -self.valor(proximos_livres, dist_adversario, novas_distancias, restantes - 1, -maximo_aceito, -minimo_garantido,)
            melhor = max(melhor, valor) # pegamos sempre o melhor entre o ja registrado e o novo calculado.
            minimo_garantido = max(minimo_garantido, melhor) 
            if minimo_garantido >= maximo_aceito: # minimo garantido é o melhor valor que temos atualmente, maximo_aceito é um valor
                # referente a melhor escolha adversária para a pontuação.
                # como sempre buscamos a melhor escolha nossa e a adversaria temos que simular o nosso melhor pior resultado.
                # para isso qualquer valor minimo garantido que passe do maximo_aceito ja não é valido e passamos para os proximos 
                break
        return melhor

    def escolher_melhor_jogada(self, livres, dist_minhas, dist_adversario, restantes):
        # logica da melhor escolha possivel.
        if restantes == 1: # na ultima jogada pega o maior saldo
            _, vertice = max(self.avaliar_jogadas(livres, dist_minhas, dist_adversario), key=lambda jogada: jogada[0],)
            return vertice

        ordem = self.ordenar_pelos_melhores(livres, dist_minhas, dist_adversario)
        candidatos = ordem # ordena todos os vertices livres e testa as jogadas nos vertices.
        if restantes > 2:
            candidatos = ordem[:LARGURA_RAIZ]
            
        melhor, saldo_melhor = candidatos[0], -inf
        for vertice in candidatos:
            proximos_livres = [v for v in livres if v != vertice]
            novas_distancias = adicionar_centro(dist_minhas, self.matriz[vertice]) # mesma logica da escolha das distancias para usarmos de referencia na
            # logica de escolhas de jogadas.
            saldo = -self.valor(proximos_livres, dist_adversario, novas_distancias, restantes - 1, -inf, -saldo_melhor,)
            if saldo > saldo_melhor:
                melhor, saldo_melhor = vertice, saldo
        return melhor

#NOSSA ESTRATEGIA:
def com_tempo_infinito_tudo_eh_possivel(grafo):
    vertices = list(grafo) # pegamos os vertices do grafo enviado
    times = [grafo.nodes[v]["time"] for v in vertices] # pegamos os vertices dos times "1" nosso e "2" adversario.
    livres = [i for i, time in enumerate(times) if time == 0] # os vertices não conquistados ou não escolhidos.

    indices = {vertice: i for i, vertice in enumerate(vertices)}
    adjacencia = tuple(tuple(indices[vizinho] for vizinho in grafo[vertice]) for vertice in vertices)
    matriz = busca_em_largura(adjacencia) # aqui formamos a matriz de distancias representando as distãncias de cada vértice para outro em ordem.
    pesos = [grafo.nodes[v]["peso"] for v in vertices] # pegamos os pesos do grafo enviado pela monitoria

    n = len(vertices)
    # n representa a distância de um time que ainda não colocou centro.
    distancias = {1: [n] * n, 2: [n] * n}
    for i, time in enumerate(times): # logica das distancia e distinção dos times.
        if time:
            distancias[time] = adicionar_centro(distancias[time], matriz[i])

    restantes = min(len(livres), max(1, TOTAL_DE_CENTROS - (n - len(livres)))) # calculo de escolhas restantes.
    busca = _Busca(matriz, pesos) # chama a busca dos vertices
    escolha = busca.escolher_melhor_jogada(livres, distancias[1], distancias[2], restantes) # faz as escolhas dos vertices
    return vertices[escolha] # retorna o vertice escolhido.

    
