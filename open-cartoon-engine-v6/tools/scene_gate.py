#!/usr/bin/env python3
"""Check editorial state, authored movement permissions and optional evaluated rig samples."""
import argparse, copy, json, math
from pathlib import Path

def integer(x): return type(x) is int

def vec(x):
    a=x if isinstance(x,list) else [x]
    if not a or any(type(v) not in (int,float) or not math.isfinite(v) for v in a): raise ValueError('nonfinite or invalid channel')
    return a

def distance(a,b):
    a,b=vec(a),vec(b)
    if len(a)!=len(b):raise ValueError('channel dimension mismatch')
    return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))

def validate(plan,samples=None):
    errors=[];warnings=[]
    def fail(s):errors.append(s)
    try:
        n=plan['frames'];fps=plan['fps'];shots=plan['shots']
        if not integer(n) or n<=0 or not integer(fps) or fps<=0: return ['invalid frames/fps'],[]
        if not shots:return ['no shots'],[]
        ids=set();previous=None;cursor=0;saved=None
        for shot in shots:
            sid=shot['id'];a,b=shot['start'],shot['end'];kind=shot['transition'];s0=shot['state_in'];s1=shot['state_out']
            if sid in ids:fail(f'{sid}: duplicate shot')
            ids.add(sid)
            if not integer(a) or not integer(b) or a!=cursor or not 0<=a<b<=n:fail(f'{sid}: gap, overlap or bad range')
            cursor=b
            for k in ('beat','camera_reason'):
                if not isinstance(shot.get(k),str) or not shot[k].strip():fail(f'{sid}: missing {k}')
            if not all(isinstance(s,dict) and {'location','cast','props'}<=s.keys() for s in [s0,s1]):fail(f'{sid}: incomplete state');continue
            if previous is None:
                if kind!='establish':fail(f'{sid}: first shot must establish')
            elif kind=='cut':
                if s0!=previous:fail(f'{sid}: world reset across cut')
            elif kind=='transition':
                if not shot.get('transition_reason','').strip():fail(f'{sid}: unexplained transition')
                # Changes must be explicit events; a new time/location can be the first event of this shot.
                if s0!=previous:fail(f'{sid}: transition must start from previous state; log change as event')
            elif kind=='cutaway':
                if saved is not None:fail(f'{sid}: nested cutaway unsupported')
                else:saved=copy.deepcopy(previous)
                if not shot.get('transition_reason','').strip():fail(f'{sid}: unexplained cutaway')
            elif kind=='return':
                if saved is None or s0!=saved:fail(f'{sid}: incorrect cutaway return')
                saved=None
                if not shot.get('transition_reason','').strip():fail(f'{sid}: missing return reason')
            else:fail(f'{sid}: invalid transition kind {kind}')
            state=copy.deepcopy(s0);last=a-1
            for e in shot.get('events',[]):
                f=e['frame'];k=e['key']
                if not integer(f) or not a<=f<b or f<last or not str(e.get('reason','')).strip():fail(f'{sid}: invalid event frame/order/reason')
                last=f
                if k not in state or state[k]!=e['before']:fail(f'{sid}: event precondition wrong for {k}')
                if k=='location' and kind not in {'establish','transition','cutaway'}:fail(f'{sid}: location changed without transition')
                state[k]=copy.deepcopy(e['after'])
            if state!=s1:fail(f'{sid}: unexplained state change')
            previous=s1
        if cursor!=n:fail('timeline does not cover all frames')
        if saved is not None:fail('cutaway not closed')
        tracks={}
        for t in plan.get('tracks',[]):
            tid=t['id'];ks=t['keys'];intervals=t.get('allowed_motion',[])
            if tid in tracks:fail(f'{tid}: duplicate track')
            tracks[tid]=t
            for w in intervals:
                if not integer(w['start']) or not integer(w['end']) or not 0<=w['start']<w['end']<=n or not str(w.get('reason','')).strip():fail(f'{tid}: invalid motion permission')
            if not ks or ks[0]['frame']!=0 or ks[-1]['frame']!=n-1:fail(f'{tid}: missing endpoint key coverage')
            for k in ks:
                if not integer(k['frame']) or not 0<=k['frame']<n:fail(f'{tid}: bad key time')
                vec(k['value'])
            for l,r in zip(ks,ks[1:]):
                x,y=l['frame'],r['frame']
                if y<=x:fail(f'{tid}: unordered/duplicate keys')
                if distance(l['value'],r['value'])>1e-10 and not any(w['start']<=x<y<w['end'] for w in intervals):fail(f'{tid}: unmotivated motion {x}-{y}')
        holds=plan.get('holds',[])
        for h in holds:
            tid=h['track'];x,y=h['start'],h['end'];tol=h.get('tolerance',0.0)
            if tid not in tracks or not integer(x) or not integer(y) or not 0<=x<y<=n or not math.isfinite(tol) or tol<0:fail(f'{tid}: bad hold definition');continue
            # Validate authored key coverage inside hold, plus adjacent segments that span hold.
            ks=tracks[tid]['keys']
            for l,r in zip(ks,ks[1:]):
                if max(x,l['frame'])<min(y-1,r['frame']) and distance(l['value'],r['value'])>tol:fail(f'{tid}: authored motion overlaps hold')
            if samples is not None:
                v=samples.get(tid)
                if not isinstance(v,list) or len(v)!=n:fail(f'{tid}: missing actual sampled track');continue
                if any(distance(v[x],z)>tol for z in v[x:y]):fail(f'{tid}: evaluated hold drift')
        if samples is not None:
            for tid,t in tracks.items():
                v=samples.get(tid)
                if not isinstance(v,list) or len(v)!=n:fail(f'{tid}: missing/incomplete samples');continue
                for f in range(1,n):
                    if distance(v[f-1],v[f])>1e-7 and not any(w['start']<=f-1<f<w['end'] for w in t.get('allowed_motion',[])):fail(f'{tid}: evaluated movement outside permission at {f}');break
        else:warnings.append('No evaluated rig samples; metadata only. Not a rendered performance test.')
    except (KeyError,TypeError,ValueError,AttributeError,IndexError) as e:fail('malformed plan or samples: '+str(e))
    return errors,warnings

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('--samples',type=Path);a=p.parse_args()
    plan=json.loads(a.plan.read_text());samples=json.loads(a.samples.read_text()) if a.samples else None
    errors,warnings=validate(plan,samples);print(json.dumps({'passed':not errors,'errors':errors,'warnings':warnings},indent=2));raise SystemExit(bool(errors))
if __name__=='__main__':main()
