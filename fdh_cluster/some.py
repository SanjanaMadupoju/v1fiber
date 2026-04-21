import numpy as np
import networkx as nx
from itertools import groupby

class some:
    def __init__(self, data, k, minpoints, maxiter=None, fixedprec=1e9):
        self.data = data
        self.k = k
        self.minpoints = minpoints
        self.maxiter = maxiter
        self.fixedprec = fixedprec
    # def __init__(self) -> None:
    #     pass

    def min_cost_flow(self, capacity, demand):
        print("mincost")
        m, n = len(capacity), len(capacity[0])
        inflow = [0] * n
        outflow = [0] * m
        for i in range(m):
            for j in range(n):
                inflow[j] += capacity[i][j]
                outflow[i] += capacity[i][j]

        delta = sum(demand)
        inflow[0] += delta
        outflow[-1] += delta

        flow = [[0] * n for _ in range(m)]
        iteration = 0
        print("process-true")
        while True:
            print(iteration,"in sub while")
            iteration += 1
            if self.maxiter is not None and iteration > self.maxiter:  # Check for None here
                break

            excess = inflow.copy()
            excess[0] -= delta
            excess[-1] -= delta
            queue = [i for i, val in enumerate(excess) if val > 0]
            
            if not queue:
                break
             
            while queue:
                u = queue.pop(0)
                for v in range(n):
                    if capacity[u][v] - flow[u][v] > 0:
                        df = min(excess[u], capacity[u][v] - flow[u][v])
                        flow[u][v] += df
                        flow[v][u] -= df
                        excess[u] -= df
                        excess[v] += df
                        # print(excess[v],df,v,n-1)
                        if 0 < excess[v] <= df and v != 0 and v != n - 1:
                            queue.append(v)
                            break

            if all(excess[i] == 0 for i in range(m)):
                return flow

        return None

    
    def process(self):
        print("process")
        data = np.array(self.data)
        min_ = np.min(data, axis=0)
        max_ = np.max(data, axis=0)

        C = min_ + np.random.random((self.k, data.shape[1])) * (max_ - min_)
        M = np.array([-1] * len(data), dtype=int)

        itercnt = 0
        print("True")
        while True:
            print("----------------------------------------in while")
            itercnt += 1

            cost = np.linalg.norm(np.tile(data.T, self.k).T - np.tile(C, len(data)).reshape(self.k * len(data), C.shape[1]), axis=1)
            cost *= self.fixedprec

            capacity = []
            for i in range(len(data)):
                capacity.append(list(cost[i*self.k : (i+1)*self.k]) + [0] * len(self.minpoints))
            for i in range(len(C)):
                capacity.append(self.minpoints + [0] * len(self.minpoints))

            demand = [0] * len(data) + [len(data) - np.sum(self.minpoints)]
            flow = self.min_cost_flow(capacity, demand)

            M_new = np.ones(len(data), dtype=int) * -1
            for i in range(len(data)):
                p = max(range(self.k), key=lambda x: flow[i][x])
                M_new[i] = p

            if np.all(M_new == M):
                return C, M, flow

            M = M_new

            for i in range(len(C)):
                indices = [j for j in range(len(data)) if M[j] == i]
                if indices:
                    C[i] = np.mean(data[indices], axis=0)
                    
            if np.allclose(M_new, M):  # Check if cluster assignments are not changing
                return C, M, flow

            if self.maxiter is not None and itercnt >= self.maxiter:
                return C, M, flow