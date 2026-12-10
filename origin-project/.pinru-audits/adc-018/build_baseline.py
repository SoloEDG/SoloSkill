# coding: utf-8
from pathlib import Path
r=Path('../../adc-018')
files={}
files['native.cpp']=r"""
#include <algorithm>
#include <cmath>
#include <limits>
#include <vector>
extern "C" int balance(int n, int m, const double* c, const double* a,
                        const double* b, double eps, int limit, double tol,
                        double* p, double* f, double* g, double* residual) {
    if(n<1 || m<1 || !std::isfinite(eps) || eps<=0 || limit<1 || tol<=0) return -1;
    double sa=0,sb=0;
    for(int i=0;i<n;++i){if(!std::isfinite(a[i]) || a[i]<=0)return -1;sa+=a[i];}
    for(int j=0;j<m;++j){if(!std::isfinite(b[j]) || b[j]<=0)return -1;sb+=b[j];}
    if(!std::isfinite(sa) || !std::isfinite(sb) || std::abs(sa-sb)>1e-12*std::max(sa,sb))return -1;
    for(int k=0;k<n*m;++k)if(!std::isfinite(c[k]))return -1;
    std::fill(f,f+n,0);std::fill(g,g+m,0);
    auto lse=[&](bool row,int index) {
        double peak=-std::numeric_limits<double>::infinity();
        int count=row?m:n;
        for(int k=0;k<count;++k) {
            double v=row?(g[k]-c[index*m+k])/eps:(f[k]-c[k*m+index])/eps;
            peak=std::max(peak,v);
        }
        double mass=0;
        for(int k=0;k<count;++k) {
            double v=row?(g[k]-c[index*m+k])/eps:(f[k]-c[k*m+index])/eps;
            mass+=std::exp(v-peak);
        }
        return peak+std::log(mass);
    };
    for(int it=1;it<=limit;++it) {
        for(int i=0;i<n;++i)f[i]=eps*(std::log(a[i])-lse(true,i));
        for(int j=0;j<m;++j)g[j]=eps*(std::log(b[j])-lse(false,j));
        double shift=f[0];
        for(int i=0;i<n;++i)f[i]-=shift;
        for(int j=0;j<m;++j)g[j]+=shift;
        std::vector<double> rows(n),cols(m);
        for(int i=0;i<n;++i)for(int j=0;j<m;++j){
            double v=std::exp((f[i]+g[j]-c[i*m+j])/eps);
            p[i*m+j]=v;rows[i]+=v;cols[j]+=v;
        }
        *residual=0;
        for(int i=0;i<n;++i)*residual=std::max(*residual,std::abs(rows[i]-a[i]));
        for(int j=0;j<m;++j)*residual=std::max(*residual,std::abs(cols[j]-b[j]));
        if(!std::isfinite(*residual))return -2;
        if(*residual<=tol)return it;
    }
    return 0;
}
"""
files['masslab.py']=r'''
"""CPU mass-coupling solver, strict byte records, and a scalar metric learner."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import ctypes as ct
import json
import math
import os
from pathlib import Path
import random
import tempfile

ROOT = Path(__file__).resolve().parent


def solve(cost, a, b, epsilon=0.5, limit=2000, tolerance=1e-10):
    n, m = len(a), len(b)
    if not n or not m or len(cost) != n or any(len(row) != m for row in cost):
        raise ValueError("incompatible matrix")
    if type(limit) is not int or limit < 1 or not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError("invalid iteration settings")
    values = [float(v) for row in cost for v in row]
    if not all(math.isfinite(v) for v in values):
        raise ValueError("nonfinite cost")
    array = lambda items: (ct.c_double * len(items))(*items)
    native = ct.CDLL(os.environ.get("MASSLAB_LIB", str(ROOT / "build/libmass.dylib"))).balance
    ptr = ct.POINTER(ct.c_double)
    native.argtypes = [ct.c_int, ct.c_int, ptr, ptr, ptr, ct.c_double, ct.c_int,
                       ct.c_double, ptr, ptr, ptr, ptr]
    native.restype = ct.c_int
    p, f, g, residual = array([0.] * (n*m)), array([0.]*n), array([0.]*m), ct.c_double()
    count = native(n, m, array(values), array(a), array(b), epsilon, limit, tolerance,
                   p, f, g, ct.byref(residual))
    if count < 0:
        raise ValueError("invalid or unrepresentable transport problem")
    plan = [list(p[i*m:(i+1)*m]) for i in range(n)]
    value = math.fsum(p[k]*values[k] + epsilon*p[k]*(math.log(p[k])-1)
                      for k in range(n*m) if p[k] > 0)
    return dict(plan=plan, value=value, source_potential=list(f), target_potential=list(g),
                converged=count > 0, iterations=count or limit, residual=residual.value)


def _object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key " + key)
        obj[key] = value
    return obj


def validate(obj):
    if not isinstance(obj, dict) or set(obj) != {"id", "x", "y", "a", "b", "epsilon"}:
        raise ValueError("record fields must be id,x,y,a,b,epsilon")
    if not isinstance(obj["id"], str) or not obj["id"]:
        raise ValueError("id must be a nonempty string")
    x, y = obj["x"], obj["y"]
    if not isinstance(x, list) or not isinstance(y, list) or not x or not y:
        raise ValueError("empty embedding set")
    width = len(x[0]) if isinstance(x[0], list) else 0
    if width < 1 or any(not isinstance(row,list) or len(row)!=width for row in x+y):
        raise ValueError("embedding shape")
    numbers = [v for row in x+y for v in row]
    for key, count in (("a",len(x)), ("b",len(y))):
        if not isinstance(obj[key], list) or len(obj[key]) != count:
            raise ValueError("mass shape")
        if any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in obj[key]):
            raise ValueError("mass must be positive finite")
    numbers += obj["a"] + obj["b"] + [obj["epsilon"]]
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in numbers):
        raise ValueError("values must be finite numbers")
    if obj["epsilon"]<=0 or not math.isclose(math.fsum(obj["a"]),math.fsum(obj["b"]),rel_tol=1e-12,abs_tol=0):
        raise ValueError("unequal total mass or epsilon")
    return obj


class Reader:
    def __init__(self, limit=4*1024*1024):
        self.buffer=bytearray()
        self.offset=0
        self.limit=limit
        self.failed=False

    def feed(self, data, final=False):
        if self.failed:
            raise ValueError("reader already failed")
        self.buffer.extend(data)
        result=[]
        try:
            while b"\n" in self.buffer:
                end=self.buffer.index(10)
                if end>self.limit:
                    raise ValueError("record too large")
                raw=bytes(self.buffer[:end])
                del self.buffer[:end+1]
                here=self.offset
                self.offset+=end+1
                if raw.strip():
                    try:
                        result.append(validate(json.loads(raw.decode("utf-8"),object_pairs_hook=_object)))
                    except (ValueError,UnicodeError) as error:
                        raise ValueError("byte %d: %s"%(here,error)) from error
            if len(self.buffer)>self.limit:
                raise ValueError("record too large")
            if final and self.buffer:
                raise ValueError("truncated record at byte %d"%self.offset)
        except Exception:
            self.failed=True
            raise
        return result


def records(path, chunk=4096):
    parser=Reader()
    with open(path,"rb") as source:
        while True:
            data=source.read(chunk)
            if not data:
                yield from parser.feed(b"",final=True)
                return
            yield from parser.feed(data)


def distances(obj):
    return [[math.fsum((v-w)**2 for v,w in zip(x,y)) for y in obj["y"]] for x in obj["x"]]


def evaluate(obj, theta=0.0):
    distance=distances(obj)
    scale=math.exp(theta)
    result=solve([[scale*v for v in row] for row in distance],obj["a"],obj["b"],obj["epsilon"])
    result["gradient"]=math.fsum(scale*d*p for dr,pr in zip(distance,result["plan"]) for d,p in zip(dr,pr))
    result["id"]=obj["id"]
    return result


def contribution(args):
    return evaluate(*args)


def step(model, batch, workers=1, rate=0.01):
    if not batch or len({r["id"] for r in batch})!=len(batch):
        raise ValueError("empty batch or duplicate identity")
    args=[(validate(row),model["theta"]) for row in batch]
    if workers==1:
        outcomes=list(map(contribution,args))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            outcomes=list(pool.map(contribution,args))
    if not all(row["converged"] for row in outcomes):
        raise ValueError("unconverged batch")
    mass=math.fsum(math.fsum(row["a"]) for row in batch)
    gradient=math.fsum(row["gradient"] for row in outcomes)/mass
    velocity=0.8*model["velocity"]+gradient
    theta=model["theta"]-rate*velocity
    if not all(math.isfinite(v) for v in (velocity,theta)):
        raise ValueError("nonfinite update")
    return dict(theta=theta,velocity=velocity,iteration=model["iteration"]+1)


def save(model,path):
    path=Path(path)
    with tempfile.NamedTemporaryFile(mode="w",dir=path.parent,delete=False) as handle:
        temp=Path(handle.name)
        try:
            json.dump(model,handle,allow_nan=False)
            handle.flush()
            os.fsync(handle.fileno())
            os.replace(temp,path)
        finally:
            temp.unlink(missing_ok=True)


def fixture(n=16,m=12,seed=18):
    rng=random.Random(seed)
    return dict(id="case-"+str(seed),x=[[rng.random(),rng.random()] for _ in range(n)],
                y=[[rng.random(),rng.random()] for _ in range(m)],
                a=[1/n]*n,b=[1/m]*m,epsilon=0.3)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=["fixture","solve","train","report"])
    parser.add_argument("path",nargs="?")
    parser.add_argument("--chunk",type=int,default=4096)
    parser.add_argument("--workers",type=int,default=1)
    parser.add_argument("--model")
    parser.add_argument("--save")
    args=parser.parse_args()
    if args.chunk<1 or args.workers<1:
        parser.error("chunk and workers must be positive")
    if args.command=="fixture":
        print(json.dumps(fixture(),ensure_ascii=False))
        return
    model=json.loads(Path(args.model).read_text()) if args.model else dict(theta=0.,velocity=0.,iteration=0)
    batch=list(records(args.path,args.chunk))
    if args.command=="train":
        result=step(model,batch,args.workers)
        if args.save: save(result,args.save)
    else:
        outcomes=[evaluate(row,model["theta"]) for row in batch]
        result=outcomes if args.command=="solve" else dict(records=len(outcomes),
              unconverged=sum(not row["converged"] for row in outcomes),
              mean_cost=math.fsum(row["value"] for row in outcomes)/len(outcomes) if outcomes else None,
              maximum_residual=max((row["residual"] for row in outcomes),default=0.))
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))


if __name__=="__main__":
    main()
'''
files['Makefile']="""
CXX = c++
CXXFLAGS = -O3 -std=c++20 -Wall -Wextra -Werror -fPIC
all: build/libmass.dylib
build/libmass.dylib: native.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) -shared $< -o $@
check: all
	python3 -m unittest discover -s tests -v
bench: all
	python3 benchmark.py
sanitize:
	mkdir -p build
	$(CXX) -O1 -g -std=c++20 -fsanitize=address,undefined -fPIC -shared native.cpp -o build/libmass-sanitize.dylib
	ASAN_OPTIONS=detect_leaks=0 DYLD_INSERT_LIBRARIES=/Library/Developer/CommandLineTools/usr/lib/clang/21/lib/darwin/libclang_rt.asan_osx_dynamic.dylib MASSLAB_LIB=build/libmass-sanitize.dylib python3.11 -m unittest discover -s tests -v
"""
files['benchmark.py']=r'''
import json
import statistics
import time
import resource
from masslab import fixture,evaluate,step

row=fixture(128,96)
runs=[]
for _ in range(5):
    start=time.perf_counter_ns()
    result=evaluate(row)
    runs.append(time.perf_counter_ns()-start)
model=dict(theta=0.,velocity=0.,iteration=0)
batch=[fixture(12,9,k) for k in range(18,22)]
one=step(model,batch,1)
three=step(model,batch,3)
assert one==three
print(json.dumps(dict(shape=[128,96],times_ns=runs,median_ns=statistics.median(runs),
                     residual=result["residual"],converged=result["converged"],
                     rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                     multiprocess_exact=one==three),indent=2))
'''
files['tests/test_pipeline.py']=r'''
import json
import math
from pathlib import Path
import tempfile
import unittest
from masslab import Reader,evaluate,fixture,save,solve,step

class Pipeline(unittest.TestCase):
    def test_analytic(self):
        p=solve([[0,0],[0,0]],[.25,.75],[.4,.6])["plan"]
        for i,a in enumerate((.25,.75)):
            for j,b in enumerate((.4,.6)):
                self.assertAlmostEqual(p[i][j],a*b,places=10)

    def test_cost_offsets(self):
        row=fixture(7,5)
        from masslab import distances
        c=distances(row)
        p=solve(c,row["a"],row["b"])
        q=solve([[v+3*i-2*j for j,v in enumerate(r)] for i,r in enumerate(c)],row["a"],row["b"])
        for u,v in zip(sum(p["plan"],[]),sum(q["plan"],[])):
            self.assertAlmostEqual(u,v,places=9)

    def test_limit(self):
        result=solve([[0,20],[2,0]],[.2,.8],[.5,.5],epsilon=.1,limit=1)
        self.assertFalse(result["converged"])

    def test_reject(self):
        for a in ([0,1],[-1,2],[math.nan,1],[.3,.3]):
            with self.assertRaises(ValueError):
                solve([[0,1],[1,0]],a,[.5,.5])

    def test_gradient(self):
        row=fixture(4,3)
        h=1e-5
        exact=evaluate(row)["gradient"]
        finite=(evaluate(row,h)["value"]-evaluate(row,-h)["value"])/(2*h)
        self.assertAlmostEqual(exact,finite,places=7)

    def test_cut_matrix(self):
        raw=(json.dumps(fixture(2,3),ensure_ascii=False)+"\n").encode()
        for cut in range(len(raw)+1):
            p=Reader()
            self.assertEqual(p.feed(raw[:cut])+p.feed(raw[cut:],True),[fixture(2,3)])

    def test_truncated_and_duplicate(self):
        for raw in (b'{"id":"a","id":"b"}\n',b'{"id":'):
            with self.assertRaises(ValueError):
                Reader().feed(raw,True)

    def test_train_restore(self):
        model=dict(theta=0.,velocity=0.,iteration=0)
        batch=[fixture(4,3,k) for k in (17,18)]
        one=step(model,batch,1)
        self.assertEqual(one,step(model,batch,2))
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"model.json"
            save(one,path)
            self.assertEqual(step(json.loads(path.read_text()),batch),step(one,batch))
        with self.assertRaises(ValueError):
            step(model,[batch[0],batch[0]])

if __name__=="__main__":
    unittest.main()
'''
files['README.md']="""# 双边质量匹配学习台

输入两组加权嵌入，计算双边总质量相同的连续概率耦合。成本为嵌入平方距离乘正尺度，熵正则约定为每条边质量乘其自然对数减质量。学习器根据最优耦合学习一个成本尺度，使用带动量的更新。数据并行进程负责不同完整问题。

需要 Python 3.9+、C++20 和 Make，无第三方运行时依赖。本机验证为 Mac16,10 ARM64、16 GiB。ASan 使用可加载动态运行库的 Python 3.11。

```sh
make check
make bench
make sanitize
python3 masslab.py fixture > demo.ndjson
python3 masslab.py solve demo.ndjson --chunk 1
python3 masslab.py report demo.ndjson
python3 masslab.py train demo.ndjson --workers 2 --save model.json
python3 masslab.py train demo.ndjson --model model.json
```

每行严格 JSON 对象，字段为 id、x、y、a、b、epsilon。x 和 y 为同维有限实数矩阵。a、b 为严格正有限质量向量，总质量相同。epsilon 为正正则强度。行必须以换行结束，UTF-8 字节可任意分块，重复对象键报错。求解输出质量矩阵、正则目标、势、残差和收敛状态。未收敛结果可诊断，不能用于训练。基线限制为完整稠密成本和正质量边际。
"""
files['.gitignore']="build/\n__pycache__/\n"
for name,body in files.items():
    path=r/name
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(body.lstrip())
