from pathlib import Path
import hashlib,json
import numpy as np
from plan_network import generate,stats,Survey,DEFAULTS

s=Survey();g=generate(survey=s);again=generate(survey=s)
assert g==again,'same seed must reproduce exact paths and chambers'
changed=generate({'WORLD SEED':DEFAULTS['WORLD SEED']+1},s)
assert changed!=g
checks=[]
for net in g['networks']:
    ids={n['id'] for n in net['nodes']};adj={i:set() for i in ids}
    for e in net['edges']:
        adj[e['a']].add(e['b']);adj[e['b']].add(e['a'])
        assert np.allclose(e['points'][0],net['nodes'][e['a']]['position'])
        assert np.allclose(e['points'][-1],net['nodes'][e['b']]['position'])
        assert min(e['radii'])>0
        assert np.isfinite(e['points']).all()
        assert np.max(np.linalg.norm(np.diff(e['points'],axis=0),axis=1))<25
    seen={0};todo=[0]
    while todo:
        for n in adj[todo.pop()]-seen:seen.add(n);todo.append(n)
    assert seen==ids,'disconnected declared network'
    assert net['cycle_rank']==len(net['edges'])-len(ids)+1
    entry=net['entrance']
    if entry:
        q=entry['position'];ix,iy=entry['grid_index'];z=s.z[ix,iy]
        near=s.z[ix-1:ix+2,iy-1:iy+2]
        checks.append({'network':net['id'],'entry_depth':-q[2],
          'local_25m_max_lower_difference':float(z-near.min()),
          'rim_median_rise_m':entry['rim_median_rise_m'],
          'rim_higher_fraction':entry['rim_higher_fraction']})
        assert q[2]<-285 and entry['rim_median_rise_m']>12 and entry['rim_higher_fraction']>.60
    if net['lower_exit']:
        source=net['nodes'][net['lower_exit']['from']]
        assert source['diameter']>=300 and source['position'][2]<=-1280
assert stats(g)['cycles']>0 and stats(g)['dead_ends']>0 and stats(g)['closed_networks']>0
report={'stats':stats(g),'same_seed_identical':True,'changed_seed_different':True,'graph_connectivity':'all declared networks connected','entrance_checks':checks}
Path(__file__).with_name('graph_validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
