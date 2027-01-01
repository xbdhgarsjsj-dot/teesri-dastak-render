import json,numpy as np,os,sys
m=json.loads(str(np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../assets/human.npz'))['meta']))
q=sys.argv[1] if len(sys.argv)>1 else ''
print('\n'.join(sorted({(t.replace('/l-','/*-')) for t in m['targets'] if q in t and 'macro' not in t and '/r-' not in t})))
