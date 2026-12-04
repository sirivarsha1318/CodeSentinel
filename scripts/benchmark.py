import sys,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analyzer import analyze
samples=[("eval(x)",{"PY001"}),("def f(x=[]): pass",{"PY003"}),("try: pass\nexcept: pass",{"PY002"}),("print(x)",{"PY006"}),("from math import *",{"PY009"}),("def f(x): return x*x",set()),("x = 1",set()),("def : ",{"PY008"})]
tp=fp=fn=0
start=time.perf_counter()
for source,expected in samples:
    actual={f["rule"] for f in analyze(source)}
    tp+=len(actual&expected);fp+=len(actual-expected);fn+=len(expected-actual)
print(json.dumps({"fixtures":len(samples),"true_positive_labels":tp,"false_positive_labels":fp,"false_negative_labels":fn,"precision":tp/(tp+fp) if tp+fp else None,"recall":tp/(tp+fn) if tp+fn else None,"elapsed_ms":round((time.perf_counter()-start)*1000,3),"scope":"small hand-labeled rule fixtures, not real-world accuracy"},indent=2))
