import csv,glob,json,re,sys
import xml.etree.ElementTree as ET
ols=set()
for f in [f for f in glob.glob('cache/ols_*_*.json') if not f.startswith('cache/ols_ont_')]:
    for d in json.load(open(f))['response']['docs']: ols.add(d['iri'])
cf={e.get('id') for e in ET.parse('cache/cf-standard-name-table.xml').getroot().findall('entry')}
sweet=''.join(open(f).read() for f in glob.glob('cache/sweet_src/*.ttl'))
iptc={c['uri'] for c in json.load(open('cache/iptc_mt.json'))['conceptSet']}
def ok(p,i):
    if p in('envo','chebi','ro','eco'): return i in ols
    if p=='cf': return i.split('/')[-2] in cf
    if p=='sweet':
        pre,n=i.rsplit('/',1); ns=pre.split('/')[-1]; return re.search(r'rdf:type owl:Class',sweet) and f'{ns}' and (f'"{n}"' in sweet or re.search(r':'+n+r'\s+rdf:type owl:Class',sweet) is not None)
    if p=='iptc': return i in iptc
    return None
bad=0;n=0
rows=list(csv.DictReader(open('term_map.csv')))
if len(sys.argv)>1: rows.append({'external_prefix':'envo','external_iri':'http://purl.obolibrary.org/obo/ENVO_99999999','local_label':'NEGCTRL'})
for r in rows:
    v=ok(r['external_prefix'],r['external_iri'])
    if v is None: continue
    n+=1
    if not v: bad+=1; print('FAIL',r['local_label'],r['external_iri'])
print('checked',n,'fail',bad)
