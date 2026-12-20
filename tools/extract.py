import re, json, sys
src=open(sys.argv[1],encoding='utf-8').read()
i=src.index('LINES={')+len('LINES=')
depth=0; j=i
in_str=False; esc=False
while True:
    c=src[j]
    if in_str:
        if esc: esc=False
        elif c=='\\': esc=True
        elif c=='"': in_str=False
    else:
        if c=='"': in_str=True
        elif c=='{': depth+=1
        elif c=='}':
            depth-=1
            if depth==0: break
    j+=1
body=src[i:j+1]
names=re.findall(r'//\s*(\d+)\s+([^\n]+)\n\s*\{',body)
# strip comments outside strings
out=[];k=0;in_str=False;esc=False
while k<len(body):
    c=body[k]
    if in_str:
        out.append(c)
        if esc: esc=False
        elif c=='\\': esc=True
        elif c=='"': in_str=False
        k+=1; continue
    if c=='"': in_str=True; out.append(c); k+=1; continue
    if body.startswith('//',k):
        while k<len(body) and body[k]!='\n': k+=1
        continue
    out.append('[' if c=='{' else ']' if c=='}' else c); k+=1
js=re.sub(r',\s*\]',']',''.join(out))
data=json.loads(js)
json.dump({'names':[[int(a),b.strip()] for a,b in names],'lines':data},open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
print(len(data),len(names),sum(len(v) for c in data for v in c),sum(len(x) for c in data for v in c for x in v))
