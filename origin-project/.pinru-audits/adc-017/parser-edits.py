"""Use interval mapping or materialized source provenance to validate edited sample views."""
import argparse
from dataclasses import dataclass
import json
import resource
import time


@dataclass(frozen=True)
class View:
    frames: tuple
    labels: dict


def surviving(parent, edit, changes, inserted):
    lo,hi=edit
    if lo==hi and not inserted:
        result=dict(parent)
        result.update({k:tuple(v) for k,v in changes.items() if v is not None})
        return {k:v for k,v in result.items() if changes.get(k,True) is not None}
    delta=inserted-(hi-lo)
    result={}
    for name,(sym,a,b) in parent.items():
        if name in changes:
            continue
        if b<=lo:
            result[name]=(sym,a,b)
        elif a>=hi:
            result[name]=(sym,a+delta,b+delta)
        elif lo<=a and b<=hi:
            continue
        else:
            raise ValueError(name)
    result.update({k:tuple(v) for k,v in changes.items() if v is not None})
    return result


def slice_pieces(pieces, start, stop):
    dropped=0
    for origin,a,b in pieces:
        left, right=max(start,dropped),min(stop,dropped+b-a)
        if left<right:
            yield (origin,a+left-dropped,a+right-dropped)
        dropped+=b-a
        if dropped>=stop:
            break


def validate_labels(labels, size):
    ordered=sorted(labels.items(), key=lambda item:item[1][1:])
    cursor=0
    for name,(token,a,b) in ordered:
        if size<b or not cursor<=a<b or token<=0:
            raise ValueError(name)
        cursor=b
    return tuple((name,token) for name,(token,_,_) in ordered)


def pieces(base, versions, request):
    blocks={"root":base.frames}
    views={"root":View((("root",0,len(base.frames)),),base.labels)}
    for identifier,parent,lo,hi,frames,changes in versions:
        if parent not in views:
            continue
        combined=views[parent]
        length=sum(b-a for _,a,b in combined.frames)
        if not 0<=lo<=hi<=length:
            continue
        try:
            labels=surviving(combined.labels,(lo,hi),changes,len(frames))
            validate_labels(labels,length+len(frames)-(hi-lo))
        except ValueError:
            continue
        blocks[identifier]=frames
        new=tuple(slice_pieces(combined.frames,0,lo))
        if frames:
            new+=((identifier,0,len(frames)),)
        new+=tuple(slice_pieces(combined.frames,hi,length))
        views[identifier]=View(new,labels)
    if request not in views:
        return None
    rows=views[request]
    result=tuple(blocks[id_][i] for id_,a,b in rows.frames for i in range(a,b))
    return result,validate_labels(rows.labels,len(result))


def lineage(base, versions, request):
    """Replay one ancestry using verifiable source row identities even for identical values."""
    by_id={v[0]:v for v in versions}
    history=[]
    seek=request
    while seek!="root":
        if seek not in by_id:
            return None
        entry=by_id[seek]
        history.append(entry)
        seek=entry[1]
    frames=[(("root",i),row) for i,row in enumerate(base.frames)]
    labels=base.labels
    for identifier,_,lo,hi,inserted,changes in reversed(history):
        if not 0<=lo<=hi<=len(frames):
            return None
        replacement=[((identifier,i),row) for i,row in enumerate(inserted)]
        source_positions={frame:j for j,(frame,_) in enumerate(frames[:lo]+replacement+frames[hi:])}
        patched={k:tuple(v) for k,v in changes.items() if v is not None}
        for name,(symbol,a,b) in labels.items():
            if name in changes:
                continue
            retained=[source_positions[frames[i][0]] for i in range(a,b)
                      if frames[i][0] in source_positions]
            if not retained:
                continue
            if len(retained)!=b-a or retained[-1]+1-retained[0]!=b-a:
                return None
            patched[name]=(symbol,retained[0],retained[-1]+1)
        frames[lo:hi]=replacement
        try:
            validate_labels(patched,len(frames))
        except ValueError:
            return None
        labels=patched
    return tuple(row for _,row in frames),validate_labels(labels,len(frames))


def wire(base, versions):
    records = [dict(id="root",frames=base.frames,anchors=base.labels)]
    records += [dict(id=k,parent=p,begin=a,end=b,replacement=f,anchors=g)
                for k,p,a,b,f,g in versions]
    return b"".join((json.dumps(record,separators=(",",":"))+"\n").encode() for record in records)


def parse(chunks):
    pending=bytearray()
    records=[]
    for block in chunks:
        segments=block.split(b"\n")
        pending.extend(segments[0])
        for fragment in segments[1:]:
            records.append(json.loads(pending))
            pending=bytearray(fragment)
    if pending:
        raise ValueError("truncated")
    initial,*later=records
    frame_rows=lambda fs:tuple(map(tuple,fs))
    base=View(frame_rows(initial["frames"]),initial["anchors"])
    versions=[(r["id"],r["parent"],r["begin"],r["end"],frame_rows(r["replacement"]),r["anchors"])
              for r in later]
    return base,versions


def examples():
    base=View(((1,),(1,),(1,),(2,),(3,),(4,)),
              {"first":(1,0,3),"second":(1,4,6)})
    versions=[
        ("broken","root",1,2,((1,),),{}),
        ("insert","root",2,2,((1,),),{}),
        ("repair","root",1,2,((1,),),{"first":(1,0,3)}),
        ("delete","repair",0,3,(),{}),
        ("sibling","root",3,3,((7,),),{}),
        ("inherited","broken",3,3,((7,),),{}),
    ]
    return base,versions


def probe():
    base,versions=examples()
    test=wire(base,versions)
    expected={"broken":None,"insert":None,"repair":tuple((r,) for r in [1,1,1,2,3,4]),
              "delete":tuple((r,) for r in [2,3,4]),"sibling":tuple((r,) for r in [1,1,1,7,2,3,4]),
              "inherited":None}
    for cut in range(len(test)+1):
        for name,expected_rows in expected.items():
            rows=pieces(*parse((test[:cut],test[cut:])),name)
            alternate=lineage(*parse((test[:cut],test[cut:])),name)
            assert rows==alternate
            assert (rows[0] if rows else None)==expected_rows,(name,rows,expected_rows)
    print(json.dumps(dict(splits=len(test)+1,outputs=expected)))


def bench(method):
    from alignlab.data import Sample
    from alignlab.train import Model,step
    base=View(tuple(((i%7-3)/8,(i%17-8)/16) for i in range(8000)),
              {"a":(1,0,3),"b":(1,7997,8000),"c":(2,100,102)})
    # Place all edits outside annotations and mix left/right insertion positions.
    versions=[]
    for i in range(512):
        origin="root" if i==0 else str(i-1)
        at=256+(i*43)%7400
        versions.append((str(i),origin,at,at,((i/1024,1.),),{}))
    payload=wire(base,versions)
    t=time.perf_counter()
    parsed=parse(payload[p:p+4096] for p in range(0,len(payload),4096))
    result=[]
    for id_ in ("0","511","255","root"):
        frames, labels=method(*parsed,id_)
        _, report=step(Model.initialize(2,3,17),[Sample(id_,frames,tuple(token for _,token in labels))])
        result.append((len(frames),report["loss"]))
    print(json.dumps(dict(route=method.__name__,seconds=time.perf_counter()-t,
                          rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                          payload=len(payload),result=result)))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("method",choices=["probe","pieces","lineage"])
    args=p.parse_args()
    if args.method=="probe":
        probe()
    else:
        bench({"pieces":pieces,"lineage":lineage}[args.method])
