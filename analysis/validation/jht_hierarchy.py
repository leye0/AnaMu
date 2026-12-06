"""Independent research comparison with complete JHT trees.

Only exact, ordered prefix leaf alignment is admitted. The annotation fixes
the evaluation domain, not the predicted relations. No learning, corpus
export, or claims about unannotated grids. Open trees are a separate task.
"""
from collections import Counter
from anamu_analysis.harmonic_hierarchy import parse_hierarchy,MAX_SYMBOLS
from anamu_analysis.jazz_idioms import normalized_scopes

def annotated_spans(node,start=0):
    label=node['label']
    cs=node['children']
    if not isinstance(label,str) or label.endswith('*'):raise ValueError('open_or_invalid_label')
    if not cs:return [label],{}
    if len(cs)!=2:raise ValueError('nonbinary_tree')
    a,aa=annotated_spans(cs[0],start)
    b,bb=annotated_spans(cs[1],start+len(a))
    return a+b,aa|bb|{(start,start+len(a)+len(b)):label}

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

class HierarchyComparison:
    def __init__(self):
        self.counts=Counter();self.metrics={k:Counter() for k in ('beam_best','terminal_policy','metric_policy','metric_terminal_policy','right_branch','left_branch')}
        self.reasons=Counter();self.relations=Counter();self.examples={}
    def add(self,entry,score,symbols):
        trees=entry.get('trees') or []
        if not trees:return
        self.counts['grids_with_trees']+=1
        labels=entry['chords']
        for t in trees:
            self.counts['reference_trees']+=1
            try:leaves,gold=annotated_spans(t['complete_constituent_tree'])
            except (KeyError,TypeError,ValueError,RecursionError):
                self.reasons['invalid_complete_tree']+=1;continue
            n=len(leaves)
            if n<3 or n>MAX_SYMBOLS:self.reasons['symbol_budget_or_short']+=1;continue
            if leaves!=labels[:n]:self.reasons['not_exact_written_prefix']+=1;continue
            # Only accept one uninterrupted scope of fully interpreted symbols.
            scoped=list(normalized_scopes(symbols[:n],symbols[n-1]['span_ticks'][1]))
            if len(scoped)!=1 or len(scoped[0][1])!=n:
                self.reasons['uninterpreted_or_discontinuous_scope']+=1;continue
            rows=scoped[0][1]
            parsed=parse_hierarchy(rows)
            if not parsed['alternatives']:self.reasons['parse_abstention']+=1;continue
            best=parsed['alternatives'][0];pred=predicted_spans(best['tree'],leaves)
            m=metric(pred,gold,n)
            self.counts['compared_trees']+=1
            self.counts['compared_symbols']+=n
            self.counts['unresolved_joins']+=best['unresolved_merges']
            self.counts['total_joins']+=n-1
            metric_parsed=parse_hierarchy(rows,measures=score['measures'])
            metric_pred=predicted_spans(metric_parsed['alternatives'][0]['tree'],leaves)
            metric_terminal_pred=predicted_spans(metric_parsed['terminal_head_policy']['tree'],leaves)
            self.counts['metric_policy_changed_trees']+=metric_pred!=pred
            terminal=parsed['terminal_head_policy']
            terminal_pred=predicted_spans(terminal['tree'],leaves)
            for key,p in [('beam_best',pred),('terminal_policy',terminal_pred),('metric_policy',metric_pred),('metric_terminal_policy',metric_terminal_pred),('right_branch',baseline(leaves)),('left_branch',baseline(leaves,False))]:
                self.metrics[key].update(metric(p,gold,n))
            if any(predicted_spans(a['tree'],leaves)==gold for a in parsed['alternatives']):
                self.counts['exact_tree_in_beam']+=1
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
    def summary(self):
        return {'counts':dict(self.counts),'abstentions':dict(self.reasons),
                'metrics':{k:dict(v) for k,v in self.metrics.items()},
                'relations':dict(self.relations),'nonadjacent_examples':self.examples,
                'scope':'complete trees only, exact written prefix, fixed evaluation domain, no training'}
