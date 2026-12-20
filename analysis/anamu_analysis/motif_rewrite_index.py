"""Lossless origin voting for fixed rational reference date maps."""
from collections import Counter, OrderedDict
from math import gcd


class OriginBudgetExceeded(Exception):
    pass


class OriginIndex:
    """Cache only date evidence, never pitch, boundary or identity evidence.

    Work is charged in explicit abstract units (not wall time). A dense
    integer lattice is used only when its bounded bit-plane cost is lower
    than sparse pair voting. Both routes produce identical sorted origins.
    """
    def __init__(self, max_cache_items=100000, max_dense_bits=262144):
        if max_cache_items<0 or max_dense_bits<0:
            raise ValueError('negative index budget')
        self.max_cache_items=max_cache_items
        self.max_dense_bits=max_dense_bits
        self.cache=OrderedDict()
        self.cache_items=0
        self.stats=Counter()

    def candidates(self, dt, ticks, p, q, required, max_work):
        if not dt or not ticks or required<1 or p<=0 or q<=0:
            raise ValueError('invalid origin coordinates')
        if dt[0]!=0 or any(x>=y for seq in (dt,ticks) for x,y in zip(seq,seq[1:])):
            raise ValueError('expected increasing integer dates and relative origin zero')
        if required>min(len(dt),len(ticks)):
            return (),0
        key=(tuple(dt),tuple(ticks),p,q,required)
        # Building/hashing the key is charged even for a cache hit.
        base=len(dt)+len(ticks)
        if base>max_work:raise OriginBudgetExceeded()
        if key in self.cache:
            self.cache.move_to_end(key)
            origins,size=self.cache[key]
            self.stats['cache_hits']+=1
            return origins,base
        self.stats['cache_misses']+=1
        # All q*t-p*d lie in a single gcd lattice; normalize nonzero origins.
        g=0
        for d in dt:g=gcd(g,p*d)
        for t in ticks:g=gcd(g,q*(t-ticks[0]))
        g=max(g,1)
        last=p*dt[-1]
        width=(q*(ticks[-1]-ticks[0])+last)//g+1
        levels=len(dt).bit_length()
        sparse=len(dt)*len(ticks)
        dense=((width+63)//64)*(len(dt)*levels+levels)+len(ticks)
        use_dense=width<=self.max_dense_bits and dense<sparse
        work=base*2+(dense if use_dense else sparse)
        if work>max_work:raise OriginBudgetExceeded()
        if use_dense:
            # Each shifted mask votes once per reference attack. Binary
            # bit-planes count independently at every possible origin.
            mask=0
            for t in ticks:mask|=1<<((q*(t-ticks[0]))//g)
            planes=[0]*levels
            for d in dt:
                carry=mask<<((last-p*d)//g)
                for i in range(levels):
                    if not carry:break
                    planes[i],carry=planes[i]^carry,planes[i]&carry
            ge=-1
            for i,plane in enumerate(planes):
                ge=plane&ge if (required>>i)&1 else plane|ge
            origin0=q*ticks[0]-last
            values=[]
            while ge:
                bit=ge&-ge
                values.append(origin0+(bit.bit_length()-1)*g)
                ge^=bit
            origins=tuple(values)
            self.stats['dense_voting']+=1
        else:
            counts=Counter(q*t-p*d for d in dt for t in ticks)
            origins=tuple(sorted(o for o,n in counts.items() if n>=required))
            self.stats['sparse_voting']+=1
        work+=len(origins)
        if work>max_work:raise OriginBudgetExceeded()
        self.stats['eligible_origins']+=len(origins)
        # Bound the key as well as the values, including empty entries.
        size=base+len(origins)+4
        if size<=self.max_cache_items:
            while self.cache_items+size>self.max_cache_items:
                _,(_,old)=self.cache.popitem(last=False)
                self.cache_items-=old
                self.stats['cache_evictions']+=1
            self.cache[key]=(origins,size)
            self.cache_items+=size
        return origins,work
