"""Pair motion geometry on explicit corresponding pitches, not stylistic faults."""


def pair_motion_geometry(before, after):
    """Two ordered identities, with optional written intervals supplied separately.

    Overlap compares earlier register to later endpoints, crossing compares
    the simultaneous ordering. Unison endpoints and compound perfect classes
    are reported independently; a shared pitch class is not an exact interval.
    """
    x,y=before; u,v=after
    dx,dy=u-x,v-y
    a,b=y-x,v-u
    classes=[abs(a)%12,abs(b)%12]
    similar=dx*dy>0
    stable_order=a*b>0
    if not (dx or dy):motion='stationary'
    elif not dx or not dy:motion='oblique'
    elif dx*dy<0:motion='contrary'
    elif dx==dy:motion='parallel_exact'
    else:motion='similar'
    def perfect(gap):
        return 'unison' if gap==0 else 'octave_class' if gap%12==0 else 'fifth_class' if abs(gap)%12==7 else None
    p,q=perfect(a),perfect(b)
    overlap=[];touch=[]
    if stable_order:
        low,high=(0,1) if a>0 else (1,0)
        for i,j,sign in ((low,high,1),(high,low,-1)):
            difference=(after[i]-before[j])*sign
            if difference>0:overlap.append(i)
            elif difference==0:touch.append(i)
    upper=(1 if b>0 else 0) if b else None
    return {'moves_semitones':[dx,dy],'signed_vertical_intervals':[a,b],
            'interval_classes':classes,'motion':motion,
            'strict_order_reversal':a*b<0,'unison_departure':a==0 and b!=0,
            'unison_arrival':a!=0 and b==0,'stable_strict_order':stable_order,
            'overlap_line_indices':overlap,'previous_other_pitch_contact_indices':touch,
            'perfect_types':[p,q],
            'similar_motion_repeated_perfect_class':bool(similar and classes[0]==classes[1] and classes[0] in (0,7) and stable_order),
            'exact_registered_perfect_parallel':bool(similar and stable_order and a==b and p),
            'compound_change_repeated_perfect_class':bool(similar and stable_order and a!=b and p and p==q),
            'similar_motion_into_new_perfect_class':bool(similar and stable_order and q and classes[0]!=classes[1]),
            'similar_motion_into_unison':bool(similar and a!=0 and b==0),
            'arrival_upper_line_index':upper,
            'arrival_upper_move_semitones':None if upper is None else [dx,dy][upper]}


def written_perfect_evidence(geometry, before_interval, after_interval, before_degrees, after_degrees):
    """Spelling check against the existing written-interval operator's output.

    Chromatic perfect classes may hide enharmonic spelling; preserve both.
    A written upper step means adjacent diatonic indices plus 1 or 2 semitones.
    """
    def category(interval):
        n=interval.get('generic_number')
        if interval.get('quality')!='perfect' or n is None:return None
        if n==1:return 'unison'
        if n%7==1:return 'octave_class'
        if n%7==5:return 'fifth_class'
        return None
    categories=[category(before_interval),category(after_interval)]
    upper=geometry['arrival_upper_line_index']
    degree_moves=[b-a for a,b in zip(before_degrees,after_degrees)]
    move=geometry['arrival_upper_move_semitones']
    return {'written_perfect_types':categories,'written_intervals':[before_interval,after_interval],
            'chromatic_written_perfect_agreement':categories==geometry['perfect_types'],
            'diatonic_moves':degree_moves,
            'upper_approach':None if upper is None else ('stationary' if move==0 and degree_moves[upper]==0 else
                'written_step' if abs(degree_moves[upper])==1 and abs(move) in (1,2) else
                'written_leap' if abs(degree_moves[upper])>1 else 'other_spelled_motion'),
            'written_repeated_perfect_class':bool(geometry['similar_motion_repeated_perfect_class'] and categories[0] and categories[0]==categories[1]),
            'written_direct_new_perfect':bool(geometry['similar_motion_into_new_perfect_class'] and categories[1] and categories[0]!=categories[1])}
