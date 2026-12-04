"""Conservative Python review: findings are indicators, not proof of vulnerabilities."""
import ast,re
RULES={
 "PY001":("high","Dynamic execution","Avoid eval/exec with untrusted inputs; use explicit parsing or a constrained interpreter."),
 "PY002":("medium","Bare exception handler","Catch appropriate exception types and preserve diagnostic context."),
 "PY003":("medium","Mutable default argument","Use None and initialize a fresh value inside the function."),
 "PY004":("high","Shell execution","Avoid shell=True; pass an argument list and validate input."),
 "PY005":("high","Unsafe deserialization","Do not deserialize untrusted pickle data; prefer a safe format."),
 "PY006":("low","Debug output","Use a configured logger instead of print in production paths."),
 "PY007":("medium","Potential embedded secret","Remove the literal from source and load configuration securely."),
 "PY008":("medium","Syntax error","Correct the syntax before running a full AST review."),
 "PY009":("medium","Wildcard import","Import explicit names for clarity and maintainability."),
 "PY010":("medium","Disabled TLS verification","Keep certificate verification enabled."),
}
def name(node):
    if isinstance(node,ast.Name): return node.id
    if isinstance(node,ast.Attribute): return name(node.value)+"."+node.attr
    return ""
def finding(rule,line,file):
    severity,title,advice=RULES[rule]
    return dict(rule=rule,severity=severity,title=title,recommendation=advice,line=line,file=file)
def analyze(source,file="submission.py"):
    findings=[]
    def add(rule,line): findings.append(finding(rule,line,file))
    try: tree=ast.parse(source)
    except (SyntaxError,ValueError) as e: return [finding("PY008",getattr(e,"lineno",1) or 1,file)]
    for n in ast.walk(tree):
        if isinstance(n,ast.Call):
            fn=name(n.func)
            if fn in ("eval","exec"): add("PY001",n.lineno)
            if fn.startswith("subprocess.") and any(k.arg=="shell" and isinstance(k.value,ast.Constant) and k.value.value is True for k in n.keywords): add("PY004",n.lineno)
            if fn in ("pickle.load","pickle.loads","dill.load","dill.loads"): add("PY005",n.lineno)
            if fn=="print": add("PY006",n.lineno)
            if fn.startswith("requests.") and any(k.arg=="verify" and isinstance(k.value,ast.Constant) and k.value.value is False for k in n.keywords): add("PY010",n.lineno)
        if isinstance(n,ast.ExceptHandler) and n.type is None: add("PY002",n.lineno)
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
            for d in n.args.defaults+n.args.kw_defaults:
                if isinstance(d,(ast.List,ast.Dict,ast.Set)): add("PY003",d.lineno)
        if isinstance(n,ast.ImportFrom) and any(a.name=="*" for a in n.names): add("PY009",n.lineno)
        if isinstance(n,(ast.Assign,ast.AnnAssign)):
            targets=n.targets if isinstance(n,ast.Assign) else [n.target]
            if isinstance(n.value,ast.Constant) and isinstance(n.value.value,str) and n.value.value and any(re.search(r'(?i)(password|api_key|secret|token)$',name(t)) for t in targets): add("PY007",n.lineno)
    return sorted(findings,key=lambda f:(f["line"],f["rule"]))
def review_diff(diff):
    """Review added Python lines only using conservative lexical heuristics, not AST."""
    file=None; line=None; findings=[]
    patterns=[("PY001",r'\b(?:eval|exec)\s*\('),("PY002",r'^\s*except\s*:'),("PY004",r'\bshell\s*=\s*True\b'),("PY005",r'\b(?:pickle|dill)\.(?:loads?)\s*\('),("PY006",r'\bprint\s*\('),("PY009",r'^\s*from\s+\S+\s+import\s+\*'),("PY010",r'\bverify\s*=\s*False\b')]
    for raw in diff.splitlines():
        if raw.startswith("diff --git "): file=None;line=None
        elif raw.startswith("+++ "):
            path=raw[4:].split("\t")[0];file=path[2:] if path.startswith("b/") else path;line=None
        elif raw.startswith("@@"):
            m=re.search(r'\+(\d+)(?:,\d+)?\s+@@',raw);line=int(m.group(1)) if m else None
        elif line is not None and file and file.endswith(".py"):
            if raw.startswith("+"):
                code=raw[1:]
                if not code.strip().startswith("#"):
                    for rule,pat in patterns:
                        if re.search(pat,code): findings.append(finding(rule,line,file))
                line+=1
            elif raw.startswith(" "): line+=1
    return findings
