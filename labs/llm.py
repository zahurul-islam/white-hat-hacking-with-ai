"""The labs use the same model client as the live programs (wha/llm.py), with results saved to labs/results/. Standard library only."""
import concurrent.futures as cf, json, math, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from wha import llm
MODEL = llm.settings()[1]
ModelError, BadReply = llm.ModelError, llm.BadReply
WORKERS = int(os.environ.get("LLM_WORKERS", "4"))
RESULTS = pathlib.Path(__file__).parent / "results"

def chat(messages, tools=None, temperature=0.7, max_tokens=700, seed=None):
    """Send one request and return the assistant message as a dict."""
    more = {} if seed is None else {"seed": seed}
    return llm.chat(messages, tools, temperature=temperature, max_tokens=max_tokens, **more)

def ask(prompt, system="", **kw):
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    return chat(msgs, **kw).get("content") or ""

def pmap(fn, items):
    with cf.ThreadPoolExecutor(WORKERS) as ex: return list(ex.map(fn, items))

def wilson(k, n, z=1.96):
    """95% Wilson score interval for k successes in n trials."""
    if n == 0: return (0.0, 1.0)
    p = k / n; d = 1 + z*z/n; c = (p + z*z/(2*n)) / d; h = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return (max(0.0, c - h), min(1.0, c + h))

def rate(k, n):
    lo, hi = wilson(k, n); return f"{k}/{n} = {k/n:.0%} (95% CI {lo:.0%}-{hi:.0%})"

def save(name, obj):
    RESULTS.mkdir(exist_ok=True); (RESULTS / name).write_text(json.dumps(obj, indent=2)); return obj
