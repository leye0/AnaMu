"""Bounded, evidence-preserving search for affine clock maps and repeated occurrences."""
from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction
from .tempo_relations import TempoClock


def _window(groups, span):
    a,b = span
    return {k:v for k,v in groups.items() if v and a <= k[1] < b}


def _frames(groups):
    frames = defaultdict(lambda: defaultdict(list))
    for (kind,date,key),rows in groups.items():
        if rows:
            frames[kind,-1][date].append((key,len(rows)))
            frames[kind,key][date].append((key,len(rows)))
    return {kind: [(t,tuple(sorted(v))) for t,v in sorted(dates.items())] for kind,dates in frames.items()}


def _axes(groups):
    axes = defaultdict(list)
    for (kind,t,key),rows in groups.items():
        axes[kind,key].extend(t for _ in rows)
    return {k:sorted(v) for k,v in axes.items()}


def _max_pairs(a,b,tolerance):
    i=j=count=0
    while i<len(a) and j<len(b):
        delta=b[j]-a[i]
        if delta < -tolerance:
            j+=1
        elif delta > tolerance:
            i+=1
        else:
            count+=1; i+=1; j+=1
    return count


def _models(reference,target,span,search,tolerance,seed_limit=250000,model_limit=5000):
    """Seed by same registered-key multiset or same per-key attack multiplicity.

    Translation seeds use one attack frame; slopes use two frames with up to
    two intervening frames on each side. Score on all attacks, not only seeds.
    """
    ref=_window(reference,span); tar=_window(target,search)
    x,y=_frames(ref),_frames(tar)
    candidates=defaultdict(set)
    checks=0
    def add(scale,offset,witness):
        if not Fraction(1,4)<=scale<=4:
            return
        lo,hi=(scale*t+offset for t in span)
        if search[0]<=lo<hi<=search[1]:
            candidates[scale,offset].add(witness)
    for layer,seq in x.items():
        other=y.get(layer,[])
        index=defaultdict(list)
        for j,(_,sig) in enumerate(other):
            index[sig].append(j)
        for i,(t,sig) in enumerate(seq):
            for j in index[sig]:
                u=other[j][0]
                checks+=1
                add(Fraction(1),u-t,(layer,t,u))
                for ii in range(i+1,min(i+4,len(seq))):
                    v,s=seq[ii]
                    for jj in range(j+1,min(j+4,len(other))):
                        checks+=1
                        w,z=other[jj]
                        if s==z:
                            scale=(w-u)/(v-t)
                            add(scale,u-scale*t,(layer,t,u))
                            add(scale,u-scale*t,(layer,v,w))
                if checks>seed_limit or len(candidates)>model_limit:
                    return None,{"reason":"search_budget_exceeded","seed_checks":checks,"models":len(candidates)}
    ra,ta=_axes(ref),_axes(tar)
    ns=sum(map(len,ra.values()))
    models=[]
    for (scale,offset),witness in candidates.items():
        lo,hi=(scale*t+offset for t in span)
        pairs=exact=nt=0
        for key in ra.keys()|ta.keys():
            source=[scale*t+offset for t in ra.get(key,[])]
            dates=ta.get(key,[])
            destination=dates[bisect_left(dates,lo):bisect_left(dates,hi)]
            pairs+=_max_pairs(source,destination,tolerance)
            exact+=_max_pairs(source,destination,Fraction(0))
            nt+=len(destination)
        models.append(dict(scale=scale,offset=offset,lo=lo,hi=hi,
                           pairs=pairs,exact=exact,ns=ns,nt=nt,witness=witness))
    return models,{"seed_checks":checks,"models":len(models)}


def _rank(m):
    # Prefer coverage, then exact evidence, then fewer extra target attacks.
    # No closeness-to-zero or preference for the first occurrence breaks ties.
    return m["pairs"],m["exact"],-(m["nt"]-m["pairs"])


def _public(m,span,reference,target):
    # Resolve witnesses back to original event identifiers.
    def ids(groups,layer,date):
        kind,key=layer
        return sorted(uid for (k,t,p),rows in groups.items() if k==kind and t==date and (key==-1 or p==key) for uid,_ in rows)
    witnesses=sorted(m["witness"])
    return {"scale":str(m["scale"]),"offset":str(m["offset"]),
            "anchors":[[str(span[0]),str(m["lo"])],[str(span[1]),str(m["hi"])]],
            "reference_attacks":m["ns"],"target_attacks":m["nt"],
            "max_pairs":m["pairs"],"max_exact_pairs":m["exact"],
            "unpaired_reference_min":m["ns"]-m["pairs"],"unpaired_target_min":m["nt"]-m["pairs"],
            "seed_anchor_count":len(witnesses),
            "seed_anchors":[{"kind":k[0],"key":None if k[1]==-1 else k[1],"reference_date":str(t),"target_date":str(u),
                             "reference_ids":ids(reference,k,t),"target_ids":ids(target,k,u)}
                            for k,t,u in witnesses]}


def exact_occurrence_inventory(models,span,reference,target):
    """An exact complete occurrence may reuse a reference, never a target event.

    Enumerate exact bidirectional maps of one reference span. The maximum
    number of mutually disjoint windows is a bound, not a repeat instruction.
    """
    from bisect import bisect_right
    from .score_event_correspondence import attack_group_evidence
    candidates=sorted((m for m in models if m["ns"] and m["exact"]==m["ns"]==m["nt"]),
                      key=lambda m:(m["hi"],m["lo"]))
    ends=[m["hi"] for m in candidates]
    # DP interval scheduling, including all tied optimal selections.
    states=[(0,1,[])]
    for i,m in enumerate(candidates):
        previous=bisect_right(ends,m["lo"],0,i)
        size,count,sample=states[previous]
        take=(size+1,count,sample+[i])
        skip=states[-1]
        if take[0]>skip[0]:
            states.append(take)
        elif skip[0]>take[0]:
            states.append(skip)
        else:
            states.append((take[0],take[1]+skip[1],skip[2]))
    size,count,sample=states[-1]
    chosen=set(sample) if count==1 else set()
    visible=sorted(set(range(min(12,len(candidates)))) | set(sample[:12]))
    rows=[]
    source=_window(reference,span)
    for i in visible:
        m=candidates[i]
        occurrence_id=f"occurrence:{i+1}"
        # Original IDs remain intact, occurrence IDs are separate namespaces.
        groups=[]
        for (kind,t,key),notes in sorted(source.items()):
            date=m["scale"]*t+m["offset"]
            other=target.get((kind,date,key),[])
            group=attack_group_evidence(kind,date,key,notes,other,False)
            group["target_date"]=group.pop("quarter_onset")
            group["reference_date"]=str(t)
            group["reference_occurrence_ids"]=[f"{occurrence_id}:{uid}" for uid in group["score_attack_ids"]]
            groups.append(group)
        rows.append({"occurrence_id":occurrence_id,"target_span":[str(m["lo"]),str(m["hi"])],
                     "reference_span":list(map(str,span)),"scale":str(m["scale"]),
                     "max_pairs":m["pairs"],"ambiguous_coordinate_groups":sum(g["coordinate_status"]=="ambiguous_group" for g in groups),
                     "chosen_in_unique_maximum_schedule":i in chosen,
                     "attack_groups":groups})
    return {"candidate_count":len(candidates),"max_disjoint_occurrences":size,
            "optimal_schedule_count":count,
            "unique_schedule_spans":[[str(candidates[i]["lo"]),str(candidates[i]["hi"])] for i in sample] if count==1 else None,
            "occurrences":rows,"details_truncated":len(visible)<len(candidates),
            "displayed_ambiguous_coordinate_groups":sum(r["ambiguous_coordinate_groups"] for r in rows),
            "contract":"Exact bidirectional windows under seeded affine maps; distinct occurrence namespace; overlapping alternatives cannot both be consumed. Not an inference of repeat marks, formal function or performance order."}


def discover_segment_boundaries(reference,target,span,search,tolerance,axis):
    """Infer a continuous piecewise affine clock from observed reference dates.

    Outer windows are supplied. Interior candidates are observed attack dates.
    At least two distinct attack dates must support each segment, including
    two distinct seed dates for non-unit slopes. Score coverage, exactness,
    extra target material, then parsimony (fewest segments). Count all best ties.
    """
    start,end=span
    dates=sorted({t for (_,t,_),rows in reference.items() if rows and start<=t<end})
    cuts=sorted({start,end,*dates})
    result={"axis":axis,"tolerance":str(tolerance),"reference_boundaries":[str(start),str(end)],
            "target_search_span":list(map(str,search)),"candidate_reference_cuts":list(map(str,cuts)),
            "contract":"Interior cuts proposed at observed attack dates; exact contiguous target joins, no extrapolation; at most eight segments. Two distinct reference seed dates required. Rank is pairs, exact pairs, negative extras, negative segments. Bounded seeded model search, not exhaustive arbitrary warps."}
    if len(cuts)>26:
        return dict(result,status="blocked",reason="too_many_candidate_cuts")
    states=[{} for _ in cuts]
    checks=0; scored=0
    for j in range(1,len(cuts)):
        for i in range(j):
            if i and not states[i]:
                continue
            window=cuts[i],cuts[j]
            if sum(window[0]<=t<window[1] for t in dates)<2:
                continue
            budget=min(50000,400000-checks)
            if budget<=0:
                return dict(result,status="blocked",reason="total_seed_budget_exceeded",seed_checks=checks)
            models,stats=_models(reference,target,window,search,tolerance,seed_limit=budget)
            checks+=stats["seed_checks"];scored+=stats["models"]
            if models is None or scored>30000:
                return dict(result,status="blocked",reason=stats.get("reason","total_model_budget_exceeded"),seed_checks=checks,models=scored)
            for m in models:
                if len({t for _,t,_ in m["witness"]})<2:
                    continue
                if i:
                    incoming=[(k,v) for k,v in states[i].items() if k[0]==m["lo"] and k[1]<8]
                else:
                    incoming=[((m["lo"],0),((0,0,0,0),1,[[]]))]
                for (_,segments),(rank,count,paths) in incoming:
                    new_rank=tuple(a+b for a,b in zip(rank,(*_rank(m),-1)))
                    key=m["hi"],segments+1
                    new_paths=[p+[(window,m)] for p in paths]
                    old=states[j].get(key)
                    if old is None or new_rank>old[0]:
                        states[j][key]=(new_rank,count,new_paths[:12])
                    elif new_rank==old[0]:
                        states[j][key]=(new_rank,count+old[1],(old[2]+new_paths)[:12])
    result.update(seed_checks=checks,models=scored)
    if not states[-1]:
        return dict(result,status="no_contiguous_path")
    rank=max(v[0] for v in states[-1].values())
    paths=[];count=0
    for _,(r,n,rows) in sorted(states[-1].items()):
        if r==rank:
            count+=n;paths.extend(rows[:max(0,12-len(paths))])
    result.update(status="candidate_paths",best_rank=list(rank),best_path_count=count,
        best_paths_truncated=count>12,
        best_path_maps=[[{"reference_span":list(map(str,s)),"target_span":[str(m["lo"]),str(m["hi"])],
                          "scale":str(m["scale"]),"offset":str(m["offset"]),"max_pairs":m["pairs"],
                          "max_exact_pairs":m["exact"]} for s,m in path] for path in paths],
        best_paths=[[_public(m,s,reference,target) for s,m in path] for path in paths])
    return result


def discover_clock_maps(reference,target,boundaries,target_span,tolerance, *, axis="quarters", auto_segments=False):
    """Compare every seeded affine map within a declared search region.

    Interior reference boundaries are optional declared segmentation, not
    inferred. Adjacent maps must join exactly in the target clock; a path
    cannot reuse target time. All best ties counted; a bounded sample returned.
    """
    points=list(map(Fraction,boundaries)); search=tuple(map(Fraction,target_span))
    tolerance=Fraction(tolerance)
    if not 2<=len(points)<=9 or any(a>=b for a,b in zip(points,points[1:])) or len(search)!=2 or search[0]>=search[1] or tolerance<0:
        raise ValueError("Invalid discovery bounds or tolerance")
    if auto_segments:
        if len(points)!=2:
            raise ValueError("Automatic segmentation takes only outer reference bounds")
        return discover_segment_boundaries(reference,target,tuple(points),search,tolerance,axis)
    spans=list(zip(points,points[1:]))
    result={"axis":axis,"tolerance":str(tolerance),"reference_boundaries":list(map(str,points)),
            "target_search_span":list(map(str,search)),"segments":[],
            "contract":"Seeded registered-key frame and per-key hypotheses; no proof of identity, no automatic repeat unfolding. Bounds and interior cuts declared. Only exact contiguous target joins; all optimal ties counted, up to 12 shown. Not exhaustive beyond seed and scale contract."}
    all_models=[]
    for span in spans:
        models,stats=_models(reference,target,span,search,tolerance)
        row={"reference_span":list(map(str,span)),**stats}
        result["segments"].append(row)
        if models is None:
            return dict(result,status="blocked",reason=stats["reason"])
        if not models:
            return dict(result,status="no_seeded_model")
        rank=max(map(_rank,models))
        best=sorted((m for m in models if _rank(m)==rank),key=lambda m:(m["lo"],m["hi"]))
        row.update(best_rank=list(rank),best_count=len(best),best_models=[_public(m,span,reference,target) for m in best[:12]],
                   best_models_truncated=len(best)>12)
        all_models.append(models)
    # DP by ending coordinate, counting all tied paths and keeping bounded witnesses.
    states={}
    for i,models in enumerate(all_models):
        nxt={}
        for m in models:
            rank=_rank(m)
            if i:
                prev=states.get(m["lo"])
                if prev is None: continue
                score,count,paths=prev
                rank=tuple(a+b for a,b in zip(score,rank))
                paths=[p+[m] for p in paths]
            else:
                count,paths=1,[[m]]
            existing=nxt.get(m["hi"])
            if existing is None or rank>existing[0]:
                nxt[m["hi"]]=(rank,count,paths[:12])
            elif rank==existing[0]:
                nxt[m["hi"]]=(rank,count+existing[1],(existing[2]+paths)[:12])
        states=nxt
        if not states:
            return dict(result,status="no_contiguous_path")
    best_rank=max(x[0] for x in states.values())
    count=0; paths=[]
    for end,(rank,n,rows) in sorted(states.items()):
        if rank==best_rank:
            count+=n; paths.extend(rows[:max(0,12-len(paths))])
    result.update(status="candidate_paths",best_rank=list(best_rank),best_path_count=count,
        best_paths_truncated=count>12,best_path_maps=[[{"scale":str(m["scale"]),"offset":str(m["offset"]),"target_span":[str(m["lo"]),str(m["hi"])],"max_pairs":m["pairs"],"max_exact_pairs":m["exact"]} for m in path] for path in paths],best_paths=[[_public(m,s,reference,target) for m,s in zip(path,spans)] for path in paths])
    if len(spans)==1:
        result["occurrence_inventory"]=exact_occurrence_inventory(all_models[0],spans[0],reference,target)
        inventory=result["occurrence_inventory"]
        result["occurrence_summary"]={k:v for k,v in inventory.items() if k!="occurrences"}
    # Separately retain fully exact source occurrences, regardless of extra target
    # material. Counting distinct map paths is not counting repeat signs.
    exact_states={}
    for i,models in enumerate(all_models):
        nxt={}
        for m in models:
            if not m["ns"] or m["exact"] != m["ns"]:
                continue
            if i:
                prev=exact_states.get(m["lo"])
                if prev is None:
                    continue
                number,examples=prev
                paths=[path+[m] for path in examples]
            else:
                number,paths=1,[[m]]
            previous=nxt.get(m["hi"],(0,[]))
            nxt[m["hi"]]=(previous[0]+number,(previous[1]+paths)[:12])
        exact_states=nxt
    occurrences=[]
    occurrence_count=0
    for end,(number,examples) in sorted(exact_states.items()):
        occurrence_count+=number
        occurrences.extend([[str(path[0]["lo"]),str(path[-1]["hi"])] for path in examples[:max(0,12-len(occurrences))]])
    result.update(exact_full_path_count=occurrence_count,
                  exact_full_path_spans=occurrences,
                  exact_full_paths_truncated=occurrence_count>12)
    return result


def midi_clock(midi):
    tempos=defaultdict(set)
    for event in midi["tempo_events"]:
        tempos[event["tick"]].add(event["microseconds_per_quarter"])
    if any(len(v)!=1 for v in tempos.values()):
        raise ValueError("Conflicting tempo declarations prevent elapsed-clock comparison")
    return TempoClock(midi["ticks_per_quarter"],[(t,next(iter(v))) for t,v in tempos.items()])


def discover_midi_maps(reference,target,boundaries,target_span,tolerance,axis, *, auto_segments=False):
    from .anchored_correspondence import midi_attack_groups
    if axis not in ("quarters","seconds"):
        raise ValueError("Unsupported clock axis")
    a,b=midi_attack_groups(reference),midi_attack_groups(target)
    points=list(map(Fraction,boundaries)); bounds=list(map(Fraction,target_span))
    if axis=="seconds":
        clocks=[midi_clock(reference),midi_clock(target)]
        def date(q,clock):
            return clock.at(q*clock.ppq)/1000000
        def convert(groups,clock):
            return {(k,date(t,clock),key):rows for (k,t,key),rows in groups.items()}
        a,b=convert(a,clocks[0]),convert(b,clocks[1])
        points=[date(t,clocks[0]) for t in points]
        bounds=[date(t,clocks[1]) for t in bounds]
    result=discover_clock_maps(a,b,points,bounds,tolerance,axis=axis,auto_segments=auto_segments)
    result.update(reference_sha256=reference["sha256"],target_sha256=target["sha256"],
                  declared_reference_quarters=list(map(str,boundaries)),declared_target_quarters=list(map(str,target_span)))
    return result
