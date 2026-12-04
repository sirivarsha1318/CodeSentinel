import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analyzer import review_diff
print(json.dumps(review_diff(sys.stdin.read()),indent=2))
