"""Compare static findings; never execute either version."""
from collections import Counter
from analyzer import analyze
import ast,difflib
def validate_patch(original,candidate):
    ast.parse(original)
    try: ast.parse(candidate)
    except SyntaxError as e:
        return {"status":"invalid_syntax","message":f"Candidate syntax error at line {e.lineno}","before":len(analyze(original)),"after":None,"resolved":{},"introduced":{},"diff":""}
    before=Counter(f["rule"] for f in analyze(original))
    after=Counter(f["rule"] for f in analyze(candidate))
    resolved=dict(before-after);introduced=dict(after-before)
    diff="".join(difflib.unified_diff(original.splitlines(keepends=True),candidate.splitlines(keepends=True),fromfile="original.py",tofile="candidate.py"))
    return {"status":"improved" if resolved and not introduced else "needs_review","before":sum(before.values()),"after":sum(after.values()),"resolved":resolved,"introduced":introduced,"diff":diff,"message":"Static comparison only; behavior and security are not proven."}
