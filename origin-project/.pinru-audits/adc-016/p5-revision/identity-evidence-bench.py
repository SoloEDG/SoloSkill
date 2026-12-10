"""Exact possible-source receipts for ambiguous identity evidence."""
import itertools
import json
import random

from witnesses import timed


def feasible_sources(entity_count, certain, alternatives, forbidden, features, samples):
    output = {sample:{} for sample in samples}
    consistent = 0
    for selections in itertools.product(*alternatives):
        parent = list(range(entity_count))
        def root(node):
            while parent[node]!=node:
                node=parent[node]
            return node
        for u,v in itertools.chain(certain,selections):
            parent[root(u)]=root(v)
        if any(root(u)==root(v) for u,v in forbidden):
            continue
        consistent += 1
        chosen = {}
        for entity,rank in features.items():
            component = root(entity)
            if component not in chosen or rank > chosen[component][0]:
                chosen[component]=rank,entity
        for sample in samples:
            result = chosen.get(root(sample),(None,None))[1]
            output[sample].setdefault(result,selections)
    return consistent,output


def main():
    first = feasible_sources(3,[],[[(0,1),(0,2)]],[(1,2)],{1:9,2:10},[0])
    second = feasible_sources(3,[],[[(0,1),(0,2)]],[(1,2),(0,2)],{1:9,2:10},[0])
    contradiction = feasible_sources(3,[],[[(0,1),(0,2)]],[(0,1),(0,2)],{1:9,2:10},[0])
    assert first[0]==2 and set(first[1][0])=={1,2}
    assert second[0]==1 and set(second[1][0])=={1}
    assert contradiction[0]==0
    rng = random.Random(16)
    cases=[]
    for _ in range(128):
        options=[]
        distinct=[]
        features={}
        for group in range(8):
            host = group*3
            options.append([(host,host+1),(host,host+2)])
            distinct.append((host+1,host+2))
            features[host+1]=rng.randrange(100)
            features[host+2]=rng.randrange(100)
        cases.append((24,[],options,distinct,features,list(range(0,24,3))))
    def calc():
        return [feasible_sources(*subject) for subject in cases]
    result = calc()
    assert all(x[0]==256 for x in result)
    assert all(len(sources)==2 for _,d in result for sources in d.values())
    print(json.dumps({"ambiguous":first,"after_distinct_assertion":second,"contradiction":contradiction,
                      "workload":{"sessions":128,"entities":24,"two_choice_facts":8,"queries":8},
                      "independent_enumeration":timed(calc)},indent=2))


if __name__=="__main__":
    main()
