from pathlib import Path
p=Path("particle/weights.py")
s=p.read_text();s=s[:s.index("        if not np.isfinite(m):")]+"""        if np.isneginf(m):
            raise ValueError('particle support exhausted')
        if not np.isfinite(m) or np.any(np.isnan(raw)) or np.any(np.isposinf(raw)):
            raise ValueError('invalid likelihood')
        z = m + np.log(np.exp(raw-m).sum())
        self.log = raw-z
        self.log_evidence += z
""";p.write_text(s)
p=Path("particle/clock.py");s=p.read_text().replace("        gap = 0 if self.last is None else time - self.last\n        self.last = time", "        if self.last is None and time != 0:\n            raise ValueError('first time must be zero')\n        gap = 0 if self.last is None else time - self.last");p.write_text(s)
p=Path("particle/randomness.py");s=p.read_text().replace("        self.rng = np.random.default_rng(seed)","        self.rng = np.random.default_rng(seed)\n        self.diagnostic_rng = np.random.default_rng(np.random.SeedSequence([seed, 87231]))").replace("return self.rng.choice", "return self.diagnostic_rng.choice");p.write_text(s)
p=Path("particle/models.py");s=p.read_text().replace("        if q < 0 or r <= 0 or variance < 0:","        if not np.all(np.isfinite([a,q,r,mean,variance])) or q < 0 or r <= 0 or variance < 0:");p.write_text(s)
p=Path("particle/genealogy.py");s=p.read_text().replace("        lag = min(lag,len(self.frames)-1)","        if not self.frames or lag >= len(self.frames):\n            raise ValueError('history unavailable')");p.write_text(s)
p=Path("particle/smoothing.py");s=p.read_text().replace("        w = frame.weights\n        mean = float(np.dot(w,x))\n        variance = float(np.dot(w,x*x)-mean*mean)","        w = self.history.frames[-1].weights\n        center = x[0]\n        delta = x-center\n        offset = float(np.dot(w,delta))\n        mean = float(center+offset)\n        variance = float(np.dot(w,(delta-offset)**2))").replace("np.cumsum(w),.5", "np.cumsum(w[order]),.5");p.write_text(s)
