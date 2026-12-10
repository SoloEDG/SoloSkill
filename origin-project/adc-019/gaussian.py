import ctypes as ct
import json
import math
import os
from pathlib import Path
import argparse

ROOT=Path(__file__).resolve().parent
def posterior(precision,natural):
 n=len(natural)
 if not n or len(precision)!=n or any(len(row)!=n for row in precision):raise ValueError('shape')
 ptr=ct.POINTER(ct.c_double)
 fn=ct.CDLL(os.environ.get('GAUSSIAN_LIB',str(ROOT/'build/libgaussian.dylib'))).factor
 fn.argtypes=[ct.c_int,ptr,ptr,ptr,ptr,ptr];fn.restype=ct.c_int
 arr=lambda values:(ct.c_double*len(values))(*values)
 flat=[v for row in precision for v in row]
 mean=arr([0.]*n);cov=arr([0.]*(n*n));det=ct.c_double()
 status=fn(n,arr(flat),arr(natural),mean,cov,ct.byref(det))
 if status:raise ValueError('invalid, non-positive-definite or unrepresentable posterior')
 return {'precision':precision,'natural':natural,'mean':list(mean),'covariance':[list(cov[i*n:(i+1)*n]) for i in range(n)],'logdet_precision':det.value}

def validate(row):
 if not isinstance(row,dict) or set(row)!={'id','x','y','precision'}:raise ValueError('fields')
 if not isinstance(row['id'],str) or not row['id']:raise ValueError('identity')
 if not isinstance(row['x'],list) or not row['x']:raise ValueError('features')
 if any(type(v) not in (float,int) or not math.isfinite(v) for v in row['x']+[row['y'],row['precision']]):raise ValueError('finite numeric input required')
 if row['precision']<=0:raise ValueError('precision must be positive')
 return row

def fit(rows,prior=None):
 rows=[validate(row) for row in rows]
 if len({row['id'] for row in rows})!=len(rows):raise ValueError('duplicate identity')
 if prior is None:
  if not rows:raise ValueError('empty training without prior')
  n=len(rows[0]['x'])
  prior=posterior([[float(i==j) for j in range(n)] for i in range(n)],[0.]*n)
 n=len(prior['natural'])
 if any(len(row['x'])!=n for row in rows):raise ValueError('feature width')
 a=[[math.fsum([prior['precision'][i][j]]+[row['precision']*row['x'][i]*row['x'][j] for row in rows]) for j in range(n)] for i in range(n)]
 h=[math.fsum([prior['natural'][i]]+[row['precision']*row['x'][i]*row['y'] for row in rows]) for i in range(n)]
 return posterior(a,h)

def predict(model,x,noise_precision=1.):
 if len(x)!=len(model['mean']) or not math.isfinite(noise_precision) or noise_precision<=0 or any(not math.isfinite(v) for v in x):raise ValueError('prediction input')
 mean=math.fsum(v*w for v,w in zip(x,model['mean']))
 latent=math.fsum(x[i]*model['covariance'][i][j]*x[j] for i in range(len(x)) for j in range(len(x)))
 if latent<0 or not math.isfinite(mean+latent):raise ValueError('invalid predictive moments')
 return {'mean':mean,'latent_variance':latent,'observation_variance':latent+1/noise_precision}

def _object(pairs):
 obj={}
 for key,value in pairs:
  if key in obj:raise ValueError('duplicate key')
  obj[key]=value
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



def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('command',choices=['fit','predict'])
 parser.add_argument('input')
 parser.add_argument('--prior')
 parser.add_argument('--save')
 parser.add_argument('--chunk',type=int,default=4096)
 args=parser.parse_args()
 if args.chunk<1:parser.error('positive chunk required')
 if args.command=='fit':
  prior=json.loads(Path(args.prior).read_text()) if args.prior else None
  result=fit(list(records(args.input,args.chunk)),prior)
  if args.save:
   import tempfile
   destination=Path(args.save)
   with tempfile.NamedTemporaryFile(mode='w',dir=destination.parent,delete=False) as handle:
    temp=Path(handle.name)
    try:
     json.dump(result,handle,allow_nan=False);handle.flush();os.fsync(handle.fileno())
     os.replace(temp,destination)
    finally:temp.unlink(missing_ok=True)
 else:
  item=json.loads(Path(args.input).read_text())
  result=predict(item['model'],item['x'],item.get('noise_precision',1.))
 print(json.dumps(result,allow_nan=False))
if __name__=='__main__':main()
