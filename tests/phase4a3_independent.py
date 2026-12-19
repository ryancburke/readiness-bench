"""Recompute the complete Phase 4A.3 public schedule. No project imports."""

import argparse
import json,re
from itertools import product
from pathlib import Path
from collections import defaultdict, Counter
from fractions import Fraction



def read(text):
    pre,tail=text.split('\nRecords ')
    fmt,*lines=tail.splitlines()
    lines=lines[:-1]
    if 'Computed records' in lines:lines=lines[:lines.index('Computed records')]
    tables=defaultdict(list)
    if fmt in ('Graph','Graph compact','Triples'):
        nodes=defaultdict(dict)
        for line in lines:
            identity,*rest=line.replace(" -> "," ").replace(" | "," ").split()
            for a,b in zip(rest[::2],rest[1::2],strict=True):
                assert a not in nodes[identity]
                nodes[identity][a]=b
        for key,row in nodes.items():
            tables[row.pop('type')].append(dict(row,id=key))
    else:
        codes=dict(re.findall(r"(\w+)=(\w+)",next((t for t in pre.splitlines() if t.startswith("Legend ")),"")))
        for line in lines:
            if " | " in line and '=' not in line:
                table,fields=line.split(' | ')
                cols=[codes.get(k,k) for k in fields.split()]
            elif '=' in line:
                tables[table].append(dict(re.findall(r'(\w+)=(\S+)',line)))
            else:tables[table].append(dict(zip(cols,line.split(),strict=True)))
    return tables,pre.splitlines()[0]

def live(d,row):
    return int(row['start'])<=d<int(row['end']) and int(row.get('published','0'))<=d

def energy(t,q):
    d=int(t['Report'][0]['day'])
    [owner]=[r['group'] for r in t['Membership'] if live(d,r)]
    names={r['id']:'ALL' if r['includes']=='both' else 'NORMAL' for r in t['Rule']}
    active=defaultdict(set)
    for n in t['Notice']:
        if live(d,n):active[n['scope']].add(names[n['rule']])
    if active['P1']: auth='PLANT_'+next(iter(active['P1']))
    elif len(active[owner])==1:auth='GROUP_'+next(iter(active[owner]))
    elif active[owner]:auth='GROUP_CONFLICT'
    else:auth='MISSING'
    options=active['P1'] or active[owner] or set(names.values())
    bases=set()
    for approved in (False,True):
        releases=[r for r in t['Revision'] if live(d,r) and (r['status']=='certified' or (approved and r['status']=='pending'))]
        bases.add(max(releases,key=lambda r:(int(r['start']),int(r['published'])))['basis'])
    replacement=[0]
    if t['Check']:
        c=t['Check'][0]
        replacement=[int(c[z]) for z in ('east','west') if c['confirmed'] in ('pending',z)]
    history={}
    for a in t['Assignment']:
        for date in range(int(a['start']),int(a['end'])):
            token=(a['meter'],date)
            assert token not in history
            history[token]=a['line']
    worlds=[]
    for repair,basis,rule in product(replacement,sorted(bases),sorted(options)):
        vals=Counter()
        for row in t['Run']:
            if rule=='NORMAL' and row['status']=='changeover':continue
            line=history[row['meter'],int(row['day'])].lower()
            gross=repair if row['gross']=='?' else int(row['gross'])
            vals[line+'_kwh']+=gross-(int(row['recovered']) if basis=='net' else 0)
            vals[line+'_kg']+=int(row['kg'])
        rates={s:Fraction(vals[s+'_kwh'],vals[s+'_kg']) for s in 'ab'}
        assert rates['a']!=rates['b']
        worlds.append(dict(vals,basis=basis,rule=rule,choice=max(rates,key=rates.get).upper()))
    winners={w['choice'] for w in worlds}
    answer='INSUFFICIENT'
    if len(winners)==1:
        answer=next(iter(winners))
        if ' lower ' in q:answer=({'A','B'}-winners).pop()
    if q.startswith("Which policy"):answer=auth
    if q.startswith("Which energy"):answer=next(iter(bases)) if len(bases)==1 else 'UNKNOWN'
    return answer,worlds,auth

def portfolio(t,q):
    d=int(t['Plan'][0]['day'])
    reach=defaultdict(set)
    for edge in t['Route']:
        if live(d,edge):
            reach[edge['asset']].add(edge['class'])
    for a,keys in list(reach.items()):
        if t['Bridge']:
            reach[a]={b['family'] for b in t['Bridge'] if live(d,b) and b['class'] in keys}
    recover={}
    for x in t['Asset']:
        gap = sum(int(r['actual'])-int(x['baseRate'])*int(r['mixUnits']) for r in t['Batch'] if r['asset']==x['id'])
        recover[x['id']]=max(0,gap)*Fraction(int(x['recoveryPct']),100)
    net={}
    options={}
    for s in t['Site']:
        f=s['id']
        a={r['asset'] for r in t['Link'] if r['site']==f and live(d,r)}
        tariff=max([z for z in t['Tariff'] if z['site']==f and live(d,z)],key=lambda r:int(r['published']))
        amount=sum(recover[k] for k in a)*Fraction(int(tariff['pence']),100)-int(s['inspection'])-int(s['downtime'])
        assert (amount*10000).denominator==1
        net[f]=int(amount*10000)
        paths=reach[s['primary']]
        records={r['status'] for r in t['Contract'] if r['class'] in paths and live(d,r)}
        unknown=any(r['class'] in paths and r['complete']=='no' for r in t['Register']) or 'pending' in records
        options[f]=[True] if 'active' in records else [False,True] if unknown else [False]
    worlds=[]
    for a,b in product(options['A'],options['B']):
        eligible=[s for s,ok in zip("AB",(a,b)) if ok]
        positive=[s for s in eligible if net[s]>0]
        action='NONE'
        if positive:
            best=max(net[s] for s in positive)
            winners=[s for s in positive if net[s]==best]
            action=winners[0] if len(winners)==1 else 'REVIEW'
        worlds.append(dict(eligible=eligible,net=net,choice=action))
    targets={w['choice'] for w in worlds}
    answer=next(iter(targets)) if len(targets)==1 else 'REVIEW'
    if q.startswith('Is site'):
        opts=options[q.split()[2]]
        answer='UNKNOWN' if len(opts)==2 else 'YES' if opts==[True] else 'NO'
    return answer,worlds,None



def check(folder):
    if not __debug__:
        raise ValueError("assertions required")
    guesses={}
    for m in map(json.loads,(folder/'prompts.jsonl').open()):
        assert m['id'] not in guesses and set(m)=={'id','prompt'}
        t,q=read(m['prompt'])
        guesses[m['id']]=(energy if 'Run' in t else portfolio)(t,q)
    counts=Counter()
    for k in map(json.loads,(folder/'private/key.jsonl').open()):
        x=guesses.pop(k['id'])
        assert x==(k['expected'],k['worlds'],k.get('authority')),(k,x)
        counts[k['task']]+=1
    assert not guesses and sum(counts.values())==19368
    print(json.dumps(dict(keys=counts,checked=sum(counts.values()),model_calls=0),indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    check(parser.parse_args().folder)
