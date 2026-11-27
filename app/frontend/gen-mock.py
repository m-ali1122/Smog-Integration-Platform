# Generates src/api/mockData.json from extraction/papers/*.json (dev-only mock layer)
import json,glob,re,collections,pandas as pd
cand=pd.read_parquet('corpus/candidates.parquet').set_index('openalex_id')
def slug(s): return re.sub(r'[^a-z0-9]+','_',s.lower()).strip('_')
KC={'met_variable':'meteorology','meteorology':'meteorology','pollutant':'pollutant','emission_source':'emission_source','chemistry':'chemistry','transport':'transport','policy_event':'policy_event','health_outcome':'health_outcome'}
claims=[];lab={};kinds=collections.defaultdict(collections.Counter);cnt=collections.Counter()
for f in glob.glob('extraction/papers/*.json'):
    d=json.load(open(f)); pid=d['openalex_id']
    dsn={x['dataset_id']:x for x in d.get('datasets',[])}
    for c in d['claims']:
        a=slug(c['cause']['label']);b=slug(c['effect']['label'])
        if not a or not b or a==b: continue
        lab[a]=c['cause']['label'];lab[b]=c['effect']['label']
        kinds[a][c['cause']['kind']]+=1;kinds[b][c['effect']['kind']]+=1
        cnt[a]+=1;cnt[b]+=1
        claims.append(dict(claim_id=c['claim_id'],paper_id=pid,cause=a,effect=b,direction=c['direction'],page=c['page'],quote=c['quote'],
          is_own_finding=bool(c.get('is_own_finding')),study_design=c.get('study_design') or 'other',country_iso3=(c.get('region') or {}).get('country_iso3'),
          region_label=(c.get('region') or {}).get('label'),
          source_groups=sorted({dsn[i]['source_group'] for i in c.get('dataset_ids',[]) if i in dsn})))
top=[k for k,_ in cnt.most_common(300)]
S=set(top)
claims=[c for c in claims if c['cause'] in S and c['effect'] in S]
print(len(claims),'claims kept')
papers={}
for c in claims:
    pid=c['paper_id']
    if pid in papers: continue
    r=cand.loc[pid] if pid in cand.index else None
    papers[pid]=dict(paper_id=pid,title=str(r['title']) if r is not None else 'Paper '+pid,year=int(r['year']) if r is not None and r['year']==r['year'] else 2015,
      venue_name=str(r['venue_name']) if r is not None else '',doi=str(r['doi']) if r is not None else None)
    c['year']=papers[pid]['year']
for c in claims: c['year']=papers[c['paper_id']]['year']
cat={}
for k in top:
    m=kinds[k].most_common(1)[0][0]; cat[k]=KC.get(m,'other')
used={c['cause'] for c in claims}|{c['effect'] for c in claims}
concepts=[dict(id=k,label=lab[k],category=cat[k],n_claims=cnt[k]) for k in top if k in used]
print(len(concepts),'concepts')
json.dump(dict(concepts=concepts,claims=claims,papers=list(papers.values())),open('app/frontend/src/api/mockData.json','w'))
