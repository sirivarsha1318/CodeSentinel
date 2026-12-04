import os,json,sqlite3
from pathlib import Path
from contextlib import closing
from datetime import datetime,timezone
from typing import Literal
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from analyzer import analyze,review_diff,RULES
ROOT=Path(__file__).parent
app=FastAPI(title="CodeSentinel",version="1.0")
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")
class Review(BaseModel):
    name:str=Field(min_length=1,max_length=100)
    kind:Literal["python","diff"]="python"
    source:str=Field(min_length=1,max_length=100000)
def db():
    p=Path(os.getenv("CODESENTINEL_DB",str(ROOT/"data/reviews.db")))
    p.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(p,timeout=10)
    c.row_factory=sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY,name TEXT,kind TEXT,findings TEXT,created TEXT)")
    return closing(c)
@app.get("/")
def home(): return FileResponse(ROOT/"static/index.html")
@app.get("/api/health")
def health(): return {"status":"ok"}
@app.get("/api/rules")
def rules(): return [{"rule":r,"severity":v[0],"title":v[1],"recommendation":v[2]} for r,v in RULES.items()]
@app.post("/api/reviews",status_code=201)
def review(r:Review):
    try: findings=analyze(r.source) if r.kind=="python" else review_diff(r.source)
    except (RecursionError,MemoryError): raise HTTPException(422,"Source exceeds complexity limits")
    findings=findings[:1000]
    created=datetime.now(timezone.utc).isoformat()
    with db() as c,c:
        i=c.execute("INSERT INTO reviews(name,kind,findings,created) VALUES(?,?,?,?)",(r.name,r.kind,json.dumps(findings),created)).lastrowid
    return dict(id=i,name=r.name,kind=r.kind,findings=findings,created=created)
@app.get("/api/reviews")
def history():
    with db() as c:
        return [dict(id=r["id"],name=r["name"],kind=r["kind"],findings=json.loads(r["findings"]),created=r["created"]) for r in c.execute("SELECT * FROM reviews ORDER BY id DESC LIMIT 100")]

@app.get("/api/ai/status")
def ai_status():
    return {"configured":bool(os.getenv("CODESENTINEL_MODEL_URL") and os.getenv("CODESENTINEL_MODEL"))}
@app.post("/api/reviews/{review_id}/summary")
def summary(review_id:int):
    from local_ai import summarize
    with db() as c:
        row=c.execute("SELECT findings FROM reviews WHERE id=?",(review_id,)).fetchone()
    if not row: raise HTTPException(404,"Review not found")
    try: return {"summary":summarize(json.loads(row["findings"]))}
    except ValueError as e: raise HTTPException(503,str(e))
    except Exception: raise HTTPException(503,"Local model unavailable or invalid response")

class PatchRequest(BaseModel):
    original:str=Field(min_length=1,max_length=30000)
    candidate:str=Field(min_length=1,max_length=30000)
class ProposalRequest(BaseModel):
    source:str=Field(min_length=1,max_length=12000)
    consent:bool=False
@app.post("/api/patch/validate")
def patch_validate(r:PatchRequest):
    from patch_review import validate_patch
    try: return validate_patch(r.original,r.candidate)
    except (SyntaxError,ValueError,RecursionError): raise HTTPException(422,"Original must be valid Python")
@app.post("/api/patch/propose")
def patch_propose(r:ProposalRequest):
    from local_ai import propose
    from patch_review import validate_patch
    if not r.consent: raise HTTPException(422,"Confirm local model source processing first")
    try:
        candidate=propose(r.source,analyze(r.source))
        return {"candidate":candidate,"validation":validate_patch(r.source,candidate)}
    except (SyntaxError,RecursionError): raise HTTPException(422,"Original must be valid Python")
    except ValueError as e: raise HTTPException(503,str(e))
    except Exception: raise HTTPException(503,"Local model unavailable or invalid response")
