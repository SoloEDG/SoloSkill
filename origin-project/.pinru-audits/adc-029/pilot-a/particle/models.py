import numpy as np

class Gaussian:
    def __init__(self, a=0.9, q=0.4, r=0.7, mean=0., variance=1.):
        if not np.all(np.isfinite([a,q,r,mean,variance])) or q < 0 or r <= 0 or variance < 0:
            raise ValueError('variance domain')
        self.a, self.q, self.r = a, q, r
        self.mean, self.variance = mean, variance

    def initial(self, rng, n):
        return rng.normal(self.mean, np.sqrt(self.variance), n)

    def transition(self, rng, x, time):
        return self.a*x + rng.normal(0, np.sqrt(self.q), len(x))

    def loglik(self, x, y):
        return -0.5*((y-x)**2/self.r + np.log(2*np.pi*self.r))

class Nonlinear(Gaussian):
    def transition(self, rng, x, time):
        return x/2 + 25*x/(1+x*x) + 8*np.cos(1.2*time) + rng.normal(0, np.sqrt(self.q), len(x))

    def loglik(self, x, y):
        return -0.5*((y-x*x/20)**2/self.r + np.log(2*np.pi*self.r))

class Finite:
    def __init__(self, initial, transition, emission):
        self.prior = np.asarray(initial, dtype=float)
        self.matrix = np.asarray(transition, dtype=float)
        self.emission = np.asarray(emission, dtype=float)
        n = len(self.prior)
        if self.matrix.shape != (n,n) or self.emission.ndim != 2 or len(self.emission) != n:
            raise ValueError('model shape')
        for a in [self.prior[None,:],self.matrix,self.emission]:
            if np.any(a < 0) or not np.all(np.isfinite(a)) or not np.allclose(a.sum(axis=1),1,atol=1e-14,rtol=0):
                raise ValueError('probability domain')

    def initial(self, rng, n):
        return rng.choice(len(self.prior), size=n, p=self.prior)

    def transition(self, rng, x, time):
        u = rng.random(len(x))
        return np.sum(u[:,None] >= np.cumsum(self.matrix[x],axis=1), axis=1).clip(0,len(self.prior)-1)

    def loglik(self, x, y):
        if not isinstance(y, (int,np.integer)) or not 0 <= y < self.emission.shape[1]:
            raise ValueError('unknown symbol')
        with np.errstate(divide='ignore'):
            return np.log(self.emission[x,y])
