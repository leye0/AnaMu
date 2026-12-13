"""Multiscale literal density, distinct from perceived activity or tactus."""
from collections import Counter, defaultdict
from fractions import Fraction
from bisect import bisect_left
from math import gcd
from .tempo_relations import rational


def density_profile(notes, start, end, clock, ppq, held=None):
    """Half-open attack window; optional reliable intersecting key intervals."""
    if end<=start or ppq<=0:
        raise ValueError("positive window and PPQ required")
    dates=Counter(n["onset_tick"]-start for n in notes)
    layers=defaultdict(list)
    for n in notes: layers[(n["track"],n["channel"],n["midi_key"] if n["channel"]==9 else -1)].append(n)
    quarters=Fraction(end-start,ppq)
    duration=clock.between(start,end) if clock else None
    def rate(n): return rational(Fraction(n)/quarters)
    def physical(n): return rational(Fraction(n*1000000)/duration) if duration else None
    by_layer=[]
    for key,ns in sorted(layers.items()):
        d=sorted({n["onset_tick"]-start for n in ns})
        by_layer.append({"source_layer":list(key),"attack_count":len(ns),"distinct_dates":len(d),
                         "attacks_per_quarter":rate(len(ns)),"dates_per_quarter":rate(len(d)),
                         "attacks_per_second":physical(len(ns)),"dates_per_second":physical(len(d)),
                         "relative_dates_ticks":d,"date_multiplicities":sorted(Counter(n["onset_tick"]-start for n in ns).items())})
    # Exact GCD with the quarter and window anchor describes lattice
    # compatibility only, not a chosen subdivision or minimum notated value.
    unit=ppq
    for t in dates: unit=gcd(unit,t)
    occupancy=None
    if held is not None:
        changes=Counter()
        for n in held:
            a,b=max(start,n["onset_tick"]),min(end,n["release_tick"])
            if a<b:
                changes[a]+=1; changes[b]-=1
        prev=start; active=0; hist=Counter()
        for t,delta in sorted(changes.items()):
            hist[active]+=t-prev
            prev=t; active+=delta
        hist[active]+=end-prev
        occupancy={"mean_active_keys":rational(Fraction(sum(k*v for k,v in hist.items()),end-start)),
                   "mean_basis":"nominal_ticks",
                   "max_active_keys":max((k for k,v in hist.items() if v),default=0),
                   "key_inactive_ticks":hist[0]}
    return {"span_ticks":[start,end],"quarters":rational(quarters),
            "duration_us":None if duration is None else rational(duration),
            "attack_count":len(notes),"distinct_dates":len(dates),
            "simultaneous_dates":sum(v>1 for v in dates.values()),
            "multiplicity_histogram":sorted(Counter(dates.values()).items()),
            "relative_dates_ticks":sorted(dates),"date_multiplicities":sorted(dates.items()),
            "attack_note_ids":[n["id"] for n in notes],"attacks_per_quarter":rate(len(notes)),
            "dates_per_quarter":rate(len(dates)),"attacks_per_second":physical(len(notes)),
            "dates_per_second":physical(len(dates)),
            "compatible_quarter_grid_ticks":unit if len(dates)>=2 else None,
            "layers":by_layer,"key_occupancy":occupancy}


def compare_density(a,b):
    """Preserve independent density axes; only equal nominal lengths compared."""
    if a["quarters"]!=b["quarters"]: return None
    old={tuple(l["source_layer"]):l["attack_count"] for l in a["layers"]}
    new={tuple(l["source_layer"]):l["attack_count"] for l in b["layers"]}
    changes={k:new.get(k,0)-old.get(k,0) for k in old.keys()|new.keys()}
    same_dates=a["relative_dates_ticks"]==b["relative_dates_ticks"]
    same_count=a["attack_count"]==b["attack_count"]
    same_clock=a["duration_us"]==b["duration_us"] if a["duration_us"] is not None and b["duration_us"] is not None else None
    flags=[]
    if same_dates and a["date_multiplicities"]!=b["date_multiplicities"]: flags.append("multiplicity_change_same_dates")
    if same_count and any(changes.values()): flags.append("redistribution_same_attack_count")
    if same_count and a["distinct_dates"]!=b["distinct_dates"]: flags.append("date_count_change_same_attack_count")
    if same_dates and same_count and same_clock is False: flags.append("physical_rate_change_same_nominal_density")
    if a["distinct_dates"]!=b["distinct_dates"]: flags.append("date_density_change")
    if a["attack_count"]!=b["attack_count"]: flags.append("attack_density_change")
    if not same_dates and a["distinct_dates"]==b["distinct_dates"]: flags.append("date_redistribution_same_date_count")
    if same_dates and same_count:
        old_geometry={tuple(l["source_layer"]):l["date_multiplicities"] for l in a["layers"]}
        new_geometry={tuple(l["source_layer"]):l["date_multiplicities"] for l in b["layers"]}
        if old_geometry!=new_geometry: flags.append("source_redistribution_same_union_and_count")
    if a["key_occupancy"] is not None and b["key_occupancy"] is not None and a["key_occupancy"]!=b["key_occupancy"]:
        flags.append("key_occupancy_change")
    if not flags and not any(changes.values()): return None
    return {"flags":flags,"same_relative_dates":same_dates,"same_attack_count":same_count,
            "same_window_duration":same_clock,
            "layer_attack_deltas":[[list(k),v] for k,v in sorted(changes.items()) if v]}


def density_observations(spans,notes,clock,ppq,gates_reliable):
    """Three aligned scales, with empty windows and partial bars retained."""
    ordered=sorted(notes,key=lambda n:n["onset_tick"])
    dates=[n["onset_tick"] for n in ordered]
    # Sweep all requested windows in start order; avoid a whole-piece scan
    # per window. Cache profiles shared by scales.
    windows={}
    regions=[]; descriptors=[]
    region=[]
    for s in spans:
        if region and (region[-1]["span_ticks"][1]!=s["span_ticks"][0] or region[-1]["signature"]!=s["signature"]):
            regions.append(region); region=[]
        region.append(s)
    if region: regions.append(region)
    for region in regions:
        scales={"quarter":[],"measure":[],"four_measures":[]}
        for s in region:
            a,b=s["span_ticks"]
            scales["measure"].append((a,b))
            # Quarter grid is a nominal unit, not inferred beat.
            scales["quarter"].extend((t,min(t+ppq,b)) for t in range(a,b,ppq))
        for i in range(0,len(region),4):
            block=region[i:i+4]
            if len(block)==4 and not any(s["partial"] for s in block):
                scales["four_measures"].append((block[0]["span_ticks"][0],block[-1]["span_ticks"][1]))
        for seq in scales.values():
            for key in seq: windows[key]=None
        yield_data=(region,scales)
        # Store region descriptors before processing windows.
        descriptors.append(yield_data)
    active=[]; cursor=0
    for a,b in sorted(windows):
        if gates_reliable:
            while cursor<len(ordered) and ordered[cursor]["onset_tick"]<b:
                active.append(ordered[cursor]); cursor+=1
            active=[n for n in active if n["release_tick"] is not None and n["release_tick"]>a]
            held=[n for n in active if n["onset_tick"]<b]
        else: held=None
        ns=ordered[bisect_left(dates,a):bisect_left(dates,b)]
        windows[(a,b)]=density_profile(ns,a,b,clock,ppq,held)
    for region,scales in descriptors:
        curves={}
        for name,seq in scales.items():
            rows=[windows[k] for k in seq]
            changes=[]
            for i,(a,b) in enumerate(zip(rows,rows[1:])):
                if a["span_ticks"][1]!=b["span_ticks"][0]: continue
                c=compare_density(a,b)
                if c: changes.append(dict(c,before_index=i,after_index=i+1))
            curves[name]={"windows":rows,"adjacent_changes":changes}
        yield {"kind":"multiscale_density_profile","span_ticks":[region[0]["span_ticks"][0],region[-1]["span_ticks"][1]],
               "signature":region[0]["signature"],"scales":curves,
               "perceived_density":"undetermined","subdivision_notation":"undetermined","layer_key_basis":"track_channel_raw_key_on_channel_9_else_minus_one"}
