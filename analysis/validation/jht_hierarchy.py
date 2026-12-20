"""Independent research comparison with JHT trees, by explicit families.

The annotation fixes the evaluation domain, not the predicted relations.
No learning, corpus export, or claims about unannotated grids. Annotations
are comparators only: they never feed the hierarchy scores, and the engine
in ``harmonic_hierarchy`` is unchanged by this comparison.

Families (denominators are reported per family in ``summary``):

* ``complete_exact_prefix``: complete trees whose leaves are exactly an
  ordered written prefix of the grid. This is the historical comparison;
  its top-level counts/metrics/abstentions keep that accounting, with the
  old ``not_exact_written_prefix`` abstention split into projected
  repetitions and genuine misalignments.
* ``open_exact_prefix``: open constituent trees on the same exact-prefix
  trees. A trailing ``*`` (open constituent) is stripped for label
  comparison only; spans are the annotated open spans. An exact match here
  is recorded as ``exact`` inside this family only and never increments
  the complete-family exact counts.
* ``projected_repetition_*``: trees whose leaves extend the whole written
  grid by projected return leaf/leaves (cyclic repetition beyond the
  written symbols). Predictions are parsed on the written symbols only;
  reference spans crossing into the projected leaves are excluded from the
  written-domain denominator and counted as crossing spans, and the root
  is compared only when the reference actually has a node covering exactly
  the written domain.

Leaf sequences that neither match a written prefix nor extend the whole
written grid are misalignments, counted as abstentions, never repaired.

Blues/turnaround idiom spans (from ``jazz_idioms`` on the written grid)
are confronted, per family, with reference and predicted constituents on
the same domain; idiom spans outside the domain are abstentions, and a
span covering the whole domain is counted separately because every
binary tree contains that root span tautologically.
"""
from collections import Counter
from anamu_analysis.harmonic_hierarchy import parse_hierarchy,MAX_SYMBOLS
from anamu_analysis.jazz_idioms import normalized_scopes,jazz_idiom_context

POLICIES=('beam_best','terminal_policy','metric_policy','metric_terminal_policy','right_branch','left_branch')
FAMILIES=('complete_exact_prefix','open_exact_prefix',
          'projected_repetition_complete_restricted','projected_repetition_open_restricted')
IDIOM_GROUPS={
    'twelve_bar_blues_backbone_candidate':'blues_backbone',
    'eight_bar_blues_backbone_candidate':'blues_backbone',
    'turnaround_candidate':'turnaround',
    'cyclic_turnaround_candidate':'turnaround',
    'cyclic_terminal_tail_candidate':'turnaround',
}

def annotated_spans(node,start=0):
    label=node['label']
    cs=node['children']
    if not isinstance(label,str) or label.endswith('*'):raise ValueError('open_or_invalid_label')
    if not cs:return [label],{}
    if len(cs)!=2:raise ValueError('nonbinary_tree')
    a,aa=annotated_spans(cs[0],start)
    b,bb=annotated_spans(cs[1],start+len(a))
    return a+b,aa|bb|{(start,start+len(a)+len(b)):label}

def open_spans(node,start=0):
    """Open constituent spans; a trailing '*' marks the node, not its label."""
    label=node['label']
    cs=node['children']
    if not isinstance(label,str):raise ValueError('open_or_invalid_label')
    if not cs:
        if label.endswith('*'):raise ValueError('starred_leaf')
        return [label],{}
    if len(cs)!=2:raise ValueError('nonbinary_tree')
    a,aa=open_spans(cs[0],start)
    b,bb=open_spans(cs[1],start+len(a))
    stripped=label[:-1] if label.endswith('*') else label
    return a+b,aa|bb|{(start,start+len(a)+len(b)):stripped}

def predicted_spans(node,labels):
    if not node['children']:return {}
    a,b=node['children']
    return predicted_spans(a,labels)|predicted_spans(b,labels)|{tuple(node['span_indices']):labels[node['head_index']]}

def baseline(labels,right=True):
    n=len(labels)
    return {(i,n):labels[-1] for i in range(n-1)} if right else {(0,i):labels[i-1] for i in range(2,n+1)}

def metric(pred,gold,n):
    # Standard nontrivial spans, excluding the whole piece; separate root label.
    p={k:v for k,v in pred.items() if k!=(0,n)}
    g={k:v for k,v in gold.items() if k!=(0,n)}
    return {'predicted':len(p),'reference':len(g),'shared':len(p.keys()&g.keys()),
            'shared_label':sum(p[k]==g[k] for k in p.keys()&g.keys()),
            'root_label_match':int(pred.get((0,n))==gold.get((0,n)))}

def internal_spans(spans,n):
    return {k:v for k,v in spans.items() if k!=(0,n)}

def restrict_to_domain(spans,n):
    """Written-domain spans plus the count of spans crossing the projection."""
    restricted={k:v for k,v in spans.items() if k[1]<=n}
    return restricted,sum(1 for k in spans if k[1]>n)

def idiom_index_spans(rows,idiom_rows):
    """Map idiom tick spans to domain symbol indices; outsiders abstain."""
    starts={r['span_ticks'][0]:i for i,r in enumerate(rows)}
    ends={r['span_ticks'][1]:i+1 for i,r in enumerate(rows)}
    spans=[];outside=Counter()
    for r in idiom_rows or []:
        group=IDIOM_GROUPS.get(r.get('kind'))
        if group is None:continue
        a,b=r.get('span_ticks') or (None,None)
        if a not in starts or b not in ends:
            outside[group]+=1;continue
        spans.append((group,r['kind'],(starts[a],ends[b])))
    return spans,outside

class HierarchyComparison:
    def __init__(self):
        self.counts=Counter();self.metrics={k:Counter() for k in POLICIES}
        self.reasons=Counter();self.relations=Counter();self.examples={}
        self.alignment=Counter()
        self.families={name:{'counts':Counter(),'abstentions':Counter(),
                             'metrics':{p:Counter() for p in POLICIES},
                             'root_matches':Counter(),'nonadjacent':Counter(),
                             'idioms':{g:Counter() for g in ('blues_backbone','turnaround')},
                             'idiom_examples':{}}
                       for name in FAMILIES}
    def _record_family(self,name,gold,preds,beam_preds,best_tree,labels,n,idioms,outside,title):
        fam=self.families[name];counts=fam['counts']
        counts['compared_trees']+=1;counts['compared_symbols']+=n
        root_comparable=(0,n) in gold
        if root_comparable:counts['root_comparable_trees']+=1
        gold_internal=internal_spans(gold,n)
        def is_exact(pred):
            if internal_spans(pred,n)!=gold_internal:return False
            return not root_comparable or pred.get((0,n))==gold.get((0,n))
        for policy,pred in preds.items():
            m=metric(pred,gold,n)
            fam['metrics'][policy].update({'predicted':m['predicted'],'reference':m['reference'],
                                           'shared':m['shared'],'shared_label':m['shared_label']})
            if root_comparable and pred.get((0,n))==gold.get((0,n)):
                fam['root_matches'][policy]+=1
        counts['exact_beam_best']+=is_exact(preds['beam_best'])
        counts['exact_metric_policy']+=is_exact(preds['metric_policy'])
        counts['exact_metric_terminal_policy']+=is_exact(preds['metric_terminal_policy'])
        counts['exact_in_beam']+=any(is_exact(p) for p in beam_preds)
        pred_best=preds['beam_best']
        def walk(node):
            if not node['children']:return
            if node['dependency_distance_symbols']>1 and node['relation']!='unresolved':
                fam['nonadjacent']['supported_nonadjacent_dependencies']+=1
                if gold.get(tuple(node['span_indices']))==labels[node['head_index']]:
                    fam['nonadjacent']['supported_nonadjacent_matching_labeled_span']+=1
            for c in node['children']:walk(c)
        walk(best_tree)
        for group,c in outside.items():fam['idioms'][group]['abstain_out_of_domain']+=c
        for group,kind,span in idioms:
            c=fam['idioms'][group];c['candidates_in_domain']+=1
            if span==(0,n):
                # Every binary tree has the whole-domain root span; counting it
                # as a concordant constituent would be tautological.
                c['whole_domain_candidates']+=1;continue
            in_ref=span in gold;in_pred=span in pred_best
            c['span_in_reference']+=in_ref;c['span_in_predicted']+=in_pred
            if in_ref and in_pred:
                c['span_in_both']+=1
                match=gold[span]==pred_best[span]
                c['label_match_in_both']+=match
                status='both_label_match' if match else 'both_label_mismatch'
            elif in_ref:status='in_reference_not_predicted'
            elif in_pred:status='in_predicted_not_reference'
            else:status='in_neither'
            tag=group+':'+status
            if tag not in fam['idiom_examples']:
                fam['idiom_examples'][tag]={'title':title,'kind':kind,'span_indices':list(span),
                    'reference_label':gold.get(span),'predicted_label':pred_best.get(span)}
    def add(self,entry,score,symbols,idiom_rows=None):
        trees=entry.get('trees') or []
        if not trees:return
        if idiom_rows is None:
            idiom_rows=jazz_idiom_context(score,symbols,source='JHT_annotated_grid')
        self.counts['grids_with_trees']+=1
        labels=entry['chords']
        for t in trees:
            self.counts['reference_trees']+=1
            try:leaves,gold=annotated_spans(t['complete_constituent_tree'])
            except (KeyError,TypeError,ValueError,RecursionError):
                self.reasons['invalid_complete_tree']+=1;self.alignment['invalid_complete_tree']+=1;continue
            n=len(leaves);written=len(labels)
            try:open_leaves,open_gold=open_spans(t['open_constituent_tree'])
            except (KeyError,TypeError,ValueError,RecursionError):
                open_leaves,open_gold=None,None
            if open_leaves is not None and open_leaves!=leaves:
                self.reasons['open_complete_leaf_mismatch']+=1
                self.alignment['open_complete_leaf_mismatch']+=1;continue
            if leaves==labels[:n]:
                alignment='exact';domain=n
                self.alignment['exact_prefix']+=1
                fam_names=('complete_exact_prefix','open_exact_prefix')
            elif n>written and leaves[:written]==labels:
                alignment='projected';domain=written
                self.alignment['projected_repetition']+=1
                self.alignment['projected_extra_leaves']+=n-written
                self.alignment['projected_extra_equals_opening_prefix']+=leaves[written:]==labels[:n-written]
                # Complete-family accounting: out of the exact-prefix domain.
                self.reasons['not_exact_written_prefix_projected_repetition']+=1
                fam_names=('projected_repetition_complete_restricted','projected_repetition_open_restricted')
            else:
                self.reasons['not_exact_written_prefix_misaligned']+=1
                self.alignment['misaligned_leaf_sequence']+=1;continue
            for fam_name in fam_names:self.families[fam_name]['counts']['reference_trees_classified']+=1
            if domain<3 or domain>MAX_SYMBOLS:
                if alignment=='exact':self.reasons['symbol_budget_or_short']+=1
                for fam_name in fam_names:self.families[fam_name]['abstentions']['symbol_budget_or_short']+=1
                continue
            # Only accept one uninterrupted scope of fully interpreted symbols.
            scoped=list(normalized_scopes(symbols[:domain],symbols[domain-1]['span_ticks'][1]))
            if len(scoped)!=1 or len(scoped[0][1])!=domain:
                if alignment=='exact':self.reasons['uninterpreted_or_discontinuous_scope']+=1
                for fam_name in fam_names:self.families[fam_name]['abstentions']['uninterpreted_or_discontinuous_scope']+=1
                continue
            rows=scoped[0][1]
            parsed=parse_hierarchy(rows)
            if not parsed['alternatives']:
                if alignment=='exact':self.reasons['parse_abstention']+=1
                for fam_name in fam_names:self.families[fam_name]['abstentions']['parse_abstention']+=1
                continue
            domain_labels=leaves[:domain]
            best=parsed['alternatives'][0];pred=predicted_spans(best['tree'],domain_labels)
            metric_parsed=parse_hierarchy(rows,measures=score['measures'])
            metric_pred=predicted_spans(metric_parsed['alternatives'][0]['tree'],domain_labels)
            metric_terminal_pred=predicted_spans(metric_parsed['terminal_head_policy']['tree'],domain_labels)
            terminal=parsed['terminal_head_policy']
            terminal_pred=predicted_spans(terminal['tree'],domain_labels)
            preds={'beam_best':pred,'terminal_policy':terminal_pred,'metric_policy':metric_pred,
                   'metric_terminal_policy':metric_terminal_pred,
                   'right_branch':baseline(domain_labels),'left_branch':baseline(domain_labels,False)}
            beam_preds=[predicted_spans(a['tree'],domain_labels) for a in parsed['alternatives']]
            idioms,outside=idiom_index_spans(rows,idiom_rows)
            if alignment=='exact':
                m=metric(pred,gold,n)
                self.counts['compared_trees']+=1
                self.counts['compared_symbols']+=n
                self.counts['unresolved_joins']+=best['unresolved_merges']
                self.counts['total_joins']+=n-1
                self.counts['metric_policy_changed_trees']+=metric_pred!=pred
                for key,p in preds.items():self.metrics[key].update(metric(p,gold,n))
                if any(p==gold for p in beam_preds):self.counts['exact_tree_in_beam']+=1
                if pred==gold:self.counts['exact_best_tree']+=1
                if metric_pred==gold:self.counts['exact_metric_tree']+=1
                if metric_terminal_pred==gold:self.counts['exact_metric_terminal_tree']+=1
                if metric(metric_pred,gold,n)['shared_label']>m['shared_label']:self.counts['metric_improved_labeled_groups']+=1
                elif metric(metric_pred,gold,n)['shared_label']<m['shared_label']:self.counts['metric_reduced_labeled_groups']+=1
                def walk(node):
                    if not node['children']:return
                    kind=node['relation'];self.relations[kind]+=1
                    if node['dependency_distance_symbols']>1 and kind!='unresolved':
                        self.counts['supported_nonadjacent_dependencies']+=1
                        match=gold.get(tuple(node['span_indices']))==leaves[node['head_index']]
                        if match:self.counts['supported_nonadjacent_matching_labeled_span']+=1
                        tag=kind+(':matching' if match else ':not_matching')
                        if tag not in self.examples:
                            self.examples[tag]={'title':entry['title'],'span_indices':node['span_indices'],
                                'head_index':node['head_index'],'head_root_pc':rows[node['head_index']]['root_pc'],
                                'dependent_direction_indices':node['dependent_direction_indices'],
                                'distance_symbols':node['dependency_distance_symbols'],
                                'span_in_reference':tuple(node['span_indices']) in gold,
                                'reference_label_matches':gold.get(tuple(node['span_indices']))==leaves[node['head_index']]}
                    for c in node['children']:walk(c)
                walk(best['tree'])
                self._record_family('complete_exact_prefix',gold,preds,beam_preds,best['tree'],domain_labels,n,idioms,outside,entry['title'])
                if open_gold is None:
                    self.families['open_exact_prefix']['abstentions']['invalid_open_tree']+=1
                else:
                    self._record_family('open_exact_prefix',open_gold,preds,beam_preds,best['tree'],domain_labels,n,idioms,outside,entry['title'])
            else:
                for fam_name,full_gold in (('projected_repetition_complete_restricted',gold),
                                           ('projected_repetition_open_restricted',open_gold)):
                    if full_gold is None:
                        self.families[fam_name]['abstentions']['invalid_open_tree']+=1;continue
                    restricted,crossing=restrict_to_domain(full_gold,domain)
                    self.families[fam_name]['counts']['reference_spans_crossing_projection']+=crossing
                    self._record_family(fam_name,restricted,preds,beam_preds,best['tree'],domain_labels,domain,idioms,outside,entry['title'])
    def summary(self):
        families={}
        for name in FAMILIES:
            fam=self.families[name]
            families[name]={
                'reference_trees_classified':fam['counts']['reference_trees_classified'],
                'compared_trees':fam['counts']['compared_trees'],
                'abstentions':dict(fam['abstentions']),
                'compared_symbols':fam['counts']['compared_symbols'],
                'reference_spans_crossing_projection':fam['counts']['reference_spans_crossing_projection'],
                'metrics_by_policy':{p:dict(fam['metrics'][p]) for p in POLICIES},
                'root_comparable_trees':fam['counts']['root_comparable_trees'],
                'root_label_matches_by_policy':{p:fam['root_matches'][p] for p in POLICIES},
                'exact':{'beam_best':fam['counts']['exact_beam_best'],'in_beam':fam['counts']['exact_in_beam'],
                         'metric_policy':fam['counts']['exact_metric_policy'],
                         'metric_terminal_policy':fam['counts']['exact_metric_terminal_policy']},
                'supported_nonadjacent_dependencies':fam['nonadjacent']['supported_nonadjacent_dependencies'],
                'supported_nonadjacent_matching_labeled_span':fam['nonadjacent']['supported_nonadjacent_matching_labeled_span'],
                'idiom_span_confrontation':{g:{k:c.get(k,0) for k in
                    ('candidates_in_domain','whole_domain_candidates','span_in_reference',
                     'span_in_predicted','span_in_both','label_match_in_both','abstain_out_of_domain')}
                    for g,c in fam['idioms'].items()},
                'idiom_span_examples':fam['idiom_examples'],
            }
        return {'counts':dict(self.counts),'abstentions':dict(self.reasons),
                'alignment':dict(self.alignment),
                'families':families,
                'metrics':{k:dict(v) for k,v in self.metrics.items()},
                'relations':dict(self.relations),'nonadjacent_examples':self.examples,
                'scope':'complete exact-prefix trees (historical top-level accounting), open exact-prefix trees, and projected repetitions restricted to the written domain; fixed evaluation domains, annotations never used for scores; blues/turnaround idiom spans confronted per family with out-of-domain spans as abstentions'}
