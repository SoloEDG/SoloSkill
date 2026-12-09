# ADC-010 请求服务独立复核（2026-12-09）

范围：只读检查 `native/service.py`、`native/service_benchmark.py`、`native/test_service.py`、`native/engine.py`、README、`src/App.tsx` 与 `src/service-baseline.json`。未修改 ADC-010 源码、基准快照或共享台账。环境为 macOS arm64、Python 3.9.6、NumPy 2.0.2。复核源码 SHA-256：`service.py` `7bc757d622319b5337900fe694b5deb98425097deca02878ea133257f6d7b4f2`；`service_benchmark.py` `3e8de653bfdee83536360b11a9e7a3cd55c83febdae35335315489a0ddaf36ab`；`engine.py` `3439b049f4062f55f1a5adc40d532b33e7b588ce94ebbc4c0ead38415f61775c`；`App.tsx` `0e204f319c30eac6b19c34a9edb45f9d5ad1f96e8f291053d2d4c820e0a89e71`。

## 发现 1：排队请求在提交后仍可被调用方改写（中）

`_owned` 在 `service.py:14-17` 复制数组后只设置 NumPy `writeable=False`；该标志可由持有 `Request.x` 的调用方重新设为 `True`。`submit` 在 `service.py:98` 将同一公开的 `Request` 对象入队，工作线程直到 `service.py:114-120` 才读取它。排队期间改写会改变已接受请求的实际计算输入，响应不再对应提交时的快照。`ExpertModel.weights` 等也可同样重开写权限，`@dataclass(frozen=True)` 不冻结数组内容。

从项目目录运行（命令只在内存中操作）：

```sh
PYTHONPATH=native python3 - <<'PY'
import threading
from unittest.mock import patch
import numpy as np
import service
from engine import make_fixture, execute
f=make_fixture(8,5,3,31,'balanced'); model=service.ExpertModel.from_fixture(f)
first=service.Request.from_fixture('first',f,8)
second=service.Request.from_fixture('second',f,8)
original=second.x.copy()
expected=execute(dict(f,weights=model.weights,bias=model.bias,device_map=model.device_map),8,'grouped')['output']
entered=threading.Event(); release=threading.Event(); real=service.execute; calls=[0]
def held(*args,**kwargs):
    calls[0]+=1
    if calls[0]==1: entered.set(); release.wait(5)
    return real(*args,**kwargs)
with patch.object(service,'execute',side_effect=held):
    with service.InferenceService(model,max_pending=2) as runner:
        a=runner.submit(first); entered.wait(5)
        b=runner.submit(second)
        second.x.flags.writeable=True
        second.x[:]=0
        second.x.flags.writeable=False
        release.set()
        got=b.result(timeout=5).result['output']; a.result(timeout=5)
print('request_input_changed_after_submit',bool(np.any(second.x!=original)))
print('response_max_abs_from_submitted_snapshot',float(np.max(abs(got-expected))))
PY
```

观察：`request_input_changed_after_submit True`，`response_max_abs_from_submitted_snapshot 0.601470880173958`，退出码 0。这不是浮点容差；第二个已接受请求实际执行了提交后更改的输入。建议在服务边界拥有不可被调用方再改的请求快照，或明确将“提交后不得修改 Request/Model”作为 API 契约并避免声称强只读所有权；后者仍需应对并发调用方失误。

## 发现 2：并发 `close()` 的后调用者提前返回（中）

`close` 在 `service.py:128-134` 首先把 `closed=True`，之后才向可能已满的队列阻塞式放入终止标记并 `join`。另一个线程在此间调用 `close()` 会见到 `closed=True` 并直接返回，即使工作线程仍在执行、队列请求还未完成。若上层把每次 `close()` 返回视为停止屏障，可能过早释放模型或进程资源。

```sh
PYTHONPATH=native python3 - <<'PY'
import threading,time
from unittest.mock import patch
import service
from engine import make_fixture
f=make_fixture(8,5,3,31); model=service.ExpertModel.from_fixture(f)
entered=threading.Event(); release=threading.Event(); real=service.execute
def held(*args,**kwargs):
    entered.set(); release.wait(5); return real(*args,**kwargs)
with patch.object(service,'execute',side_effect=held):
    runner=service.InferenceService(model,max_pending=1)
    first=runner.submit(service.Request.from_fixture('first',f,8)); entered.wait(5)
    second=runner.submit(service.Request.from_fixture('second',f,8))
    closer_a=threading.Thread(target=runner.close); closer_a.start()
    deadline=time.monotonic()+2
    while not runner.closed and time.monotonic()<deadline: time.sleep(.001)
    closer_b=threading.Thread(target=runner.close); closer_b.start(); closer_b.join(timeout=1)
    print('second_close_returned',not closer_b.is_alive())
    print('worker_alive_when_second_close_returned',runner.worker.is_alive())
    print('queued_request_done_when_second_close_returned',second.done())
    release.set(); closer_a.join(timeout=5)
    print('first_close_returned',not closer_a.is_alive())
    print('first_and_second_completed',first.done() and second.done())
PY
```

观察：第二次 `close` 已返回、工作线程仍活着、排队请求 `done=False`；释放阻塞后第一次 `close` 才返回，两请求最终完成。退出码 0。建议让每个 `close()` 调用均等待同一个终止完成信号，且只由首个调用者投递一次终止标记。

## 数值、计时与页面核对

- `npm run native:test`：12 项全部通过，退出码 0；现有测试未覆盖上面两种时序。
- 基准只读重跑命令如下。burst 64 请求、5 轮整体中位 `4.179459 ms`，p95 请求中位 `0.862375 ms`；sparse 16 请求、5 轮整体中位 `30.564125 ms`，p95 请求中位 `0.165583 ms`。退出码 0；时间随运行波动，不应期待与已保存快照逐值一致。

  ```sh
  PYTHONPATH=native OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python3 - <<'PY'
  from service_benchmark import benchmark
  report=benchmark()
  for case in report['cases']:
      print(case['name'], len(case['raw_runs']), case['request_count'],
            case['median_total_ms'], case['median_p95_latency_ms'])
  PY
  ```
- 已保存 `src/service-baseline.json` 的三个源码哈希与当前文件相符。逐个重算两组五轮原始结果的整体中位、每轮 p95 再取中位，均与报告字段相等；每个请求 `latency = queue_wait + compute` 的最大浮点拆分差小于 `3e-16 ms`。`service_benchmark.py:41-60` 的计时从开始提交到所有 future 返回，排除生成夹具和完成后的参考断言，符合当前 `measurement_scope`。未发现这部分的实际计算错误。
- `service_benchmark.py:31-32,53-54` 的参考是同一 `engine.execute` 的 serial 分支，能校验 grouped 专家运算和输出回填；它与被测路径共享路由实现，不能独立检出两者共同的路由错误。现有 `test_engine.py` 对路由边界及一个输出行有独立断言，因此这是基准解释边界，当前未构成已复现的数值错误。
- `src/App.tsx:5,11` 静态导入服务快照，并将 burst/sparse 的整体中位、每轮 p95 中位和整进程高水位按相同口径展示；页面文字明确六 Token 交互夹具不驱动 Python 服务。当前快照哈希匹配源码，未发现 UI 数据映射错误。
