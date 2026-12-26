import json,os,glob
b=os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
s={}
for p in glob.glob(b+"/projects/**/*.jsonl",recursive=True):
    for l in open(p,errors="replace"):
        try: o=json.loads(l)
        except ValueError: continue
        m=o.get("message") if isinstance(o,dict) else None
        if o.get("type")!="assistant" or not isinstance(m,dict) or not m.get("usage"): continue
        u=m["usage"]; w=u.get("cache_creation_input_tokens") or 0
        h=(u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
        v=[u.get("input_tokens") or 0,w-h,h,u.get("cache_read_input_tokens") or 0,u.get("output_tokens") or 0]
        k=m.get("id") or o.get("uuid"); a=s.get(k)
        s[k]=(m.get("model"),[max(x,y) for x,y in zip(a[1],v)] if a else v)
t={}
for m,v in s.values():
    if m=="<synthetic>": continue
    if "haiku" in str(m) and sum(v[:4])>100000: m+="+over100k"
    a=t.setdefault(m,[0]*6)
    for i in range(5): a[i]+=v[i]
    a[5]+=1
print("tokens="+(",".join(f"{m}:in{a[0]}/w5m{a[1]}/w1h{a[2]}/read{a[3]}/out{a[4]}/req{a[5]}" for m,a in sorted(t.items())) or "none"))
