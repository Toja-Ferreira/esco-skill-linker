import sys, json, csv, numpy as np, pandas as pd
sys.path.insert(0,'/home/toja/esco-skill-linker')
from src.linker import SkillLinker, clean, top_n, RUN_DEPTH
from src.retrieval.bm25 import tokenize
from src.retrieval.fusion import weighted_score_fusion
S=sys.argv[1]; D='data/courses/'
L=SkillLinker('en')
E=np.load(f'{S}/name_emb.npy'); lab=pd.read_parquet(f'{S}/name_lab.parquet')
pos={u:i for i,u in enumerate(L.uris)}; li=np.array([pos[u] for u in lab.conceptUri])
key=json.load(open(D+'labels/2026-11-26_tool_vs_linker.top3.key.json'))
V={}
for f,r in (('2026-11-26_tool_vs_linker.csv','gem'),('2026-11-26_tool_vs_linker_claude.csv','cla')):
    rows={(x['course'],int(x['row'])):x['verdict'] for x in csv.DictReader(open(D+'labels/'+f,encoding='utf-8-sig'))}
    for k in key: V.setdefault((k['course'],k['line'],k['skill_id']),{})[r]=rows[(k['course'],k['row'])]
tool={}
import glob
for p in sorted(glob.glob(D+'esco-tool/*.json')):
    d=json.load(open(p)); 
    for i,l in enumerate(x for x in d['lines'] if not x['noise']): tool[(d['course'],i)]=l['line']
def run(s): return {'q':top_n(s,L.uris,RUN_DEPTH)}
out={}
for (c,i),text in tool.items():
    t=clean(text); tok=tokenize(t,L.bm25.stemmer,L.bm25.stopwords)
    bm=L.bm25.bm25.get_scores(tok) if tok else None
    q=L.dense.encode_queries([t])[0]; dd=L.dense.scores_for(q)
    nd=np.full(len(L.uris),-1.0); np.maximum.at(nd,li,E@q)
    R={'doc':run(dd),'name':run(nd)}; 
    if tok: R['bm25']=run(bm)
    def fuse(ws):
        runs=[R[k] if k in R else {} for k in ws]; return [u for u,_ in weighted_score_fusion(runs,list(ws.values()))['q'][:3]]
    out[(c,i)]={'current':fuse({'bm25':.4,'doc':.6}),'name only':[u for u,_ in R['name']['q'][:3]],
      'doc only':[u for u,_ in R['doc']['q'][:3]],
      'bm25 .4 doc .3 name .3':fuse({'bm25':.4,'doc':.3,'name':.3}),'bm25 .2 doc .4 name .4':fuse({'bm25':.2,'doc':.4,'name':.4}),
      'bm25 .4 name .6':fuse({'bm25':.4,'name':.6})}
sc={'right':1,'borderline':.5,'wrong':0}
for v in next(iter(out.values())):
    lab_n=tot=0; s={'gem':[],'cla':[]}; s1={'gem':[],'cla':[]}
    for (c,i),o in out.items():
        for r,u in enumerate(o[v],1):
            tot+=1; x=V.get((c,i,u))
            if x: 
                lab_n+=1
                for k in s: s[k].append(sc[x[k]]>0); (s1[k].append(sc[x[k]]>0) if r==1 else None)
    print(f"{v:26} labelled {lab_n}/{tot}  lenient P@3 on labelled gem {np.mean(s['gem']):.3f} cla {np.mean(s['cla']):.3f}   P@1 gem {np.mean(s1['gem']):.3f} cla {np.mean(s1['cla']):.3f} (n1={len(s1['gem'])})")
json.dump({f'{c}|{i}':o for (c,i),o in out.items()},open(f'{S}/probe_top3.json','w'))
