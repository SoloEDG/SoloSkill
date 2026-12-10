from decimal import Decimal as D, localcontext
import json
import sys

from alignlab import kernel

case=sys.argv[1]
large=float.fromhex("0x1.fffffffffffffp+1023")
with localcontext() as ctx:
    ctx.prec=400
    from_float=D.from_float(large)
    if case=="gen-04":
        # Exactly one path incurs the minimum cost for leading blank with threshold 1.
        result=kernel.blank_run_risk(((-large,large),)*3,(1,),[1])
        leading=result["thresholds"][0]["before_first"] if isinstance(result,dict) else result[0]["categories"]["leading"]
        print(json.dumps({"case":case,"observed_leading_log":leading["log_probability"],
                          "observed_leading_status":leading["status"],
                          "leading_log_absolute_floor":str(2*from_float)}))
    elif case=="gen-06":
        # Earliest onset 0 has four equal-mass paths and incurs -2*large;
        # later starts have six equal-mass paths, all avoid the penalty.
        logits=((large,-large),(0.,0.),(0.,0.),(0.,0.))
        if hasattr(kernel,"align_pairs"):
            result=kernel.align_pairs(logits,(1,),[(0,0,1,0,0,1)]).results[0]
        else:
            result=kernel.pair_check(logits,(1,),[(0,0,1,0,0,1)])[0]
        expected=-2*from_float+(D(2)/D(3)).ln()
        actual=D(result.log_probabilities[3])
        print(json.dumps({"case":case,"actual_log_offset_from_base":str(actual+2*from_float),
                          "expected_log_offset_from_base":str(expected+2*from_float),
                          "absolute_error":float(abs(actual-expected)) if actual.is_finite() else "not finite"}))
    else:
        # Exactly two equal maximizers contribute to duration 2, each incurs -2*large.
        result=kernel.align(((-large,large),)*3,(1,),durations=True)
        expected=-2*from_float+D(2).ln()
        older=hasattr(result,"duration_log_probs")
        actual=D(result.duration_log_probs[0][1] if older else result.duration_log_posterior[0][2])
        print(json.dumps({"case":case,"actual_log_offset_from_base":str(actual+2*from_float),
                          "expected_log_offset_from_base":str(expected+2*from_float),
                          "absolute_error":float(abs(actual-expected)) if actual.is_finite() else "not finite"}))
        from alignlab.data import Sample
        from alignlab.metrics import report
        from alignlab.train import Model, score
        model=Model(((0.,1.,0.),(0.,0.,1.)),((0.,0.,0.),)*2)
        first=((0.,80.),(80.,0.),(0.,80.),(0.,80.))
        cold=((0.,80.),)
        if older:
            from alignlab.data import DurationObservation
            primary=Sample("strong",first,(1,1),2.,"source")
            unreachable=Sample("cold",cold,(1,1),3.,"source")
            obs={("strong",0):DurationObservation(1,1),("strong",1):DurationObservation(5),
                 ("cold",1):DurationObservation(1,1)}
            rows=[score(model,x,durations=True) for x in (primary,unreachable)]
            enriched=report(rows,observations=obs)
            plain=report([score(model,x) for x in (primary,unreachable)])
            assert {k:v for k,v in enriched.items() if k!="durations"}==plain
            kinds=[[entry["status"] for entry in row["occurrences"]] for row in enriched["durations"]["samples"]]
            assert kinds==[["finite_support","zero_support"],["missing","infeasible"]]
            groups=enriched["durations"]["cohorts"]["source"]
            assert groups["other"]["missing_weight"]==3.0 and groups["other"]["finite_support_weight"]==2.0
            assert groups["after_same_symbol"]["zero_support_weight"]==2.0 and groups["after_same_symbol"]["infeasible_weight"]==3.0
            print(json.dumps({"case":case,"integration_cases":kinds,"legacy_fields_unchanged":True,
                              "cohort_weights":groups}))
        else:
            primary=Sample("strong",first,(1,1),2.,"source",((1,1),(5,None)))
            unreachable=Sample("cold",cold,(1,1),3.,"source",(None,(1,1)))
            extreme=Sample("extreme",((-large,large),)*3,(1,),1.,"source",((2,2),))
            rows=[score(model,x,durations=True) for x in (primary,unreachable,extreme)]
            enriched=report(rows[:2])
            plain=report([score(model,x) for x in (primary,unreachable)])
            kinds=[[entry["status"] for entry in row["durations"]] for row in rows[:2]]
            assert kinds==[["available","unsupported"],["missing","unalignable"]]
            support=rows[-1]["durations"][0]
            def same_legacy(new, old):
                if isinstance(old,dict):
                    return all(key in new and same_legacy(new[key],value) for key,value in old.items())
                return new==old
            print(json.dumps({"case":case,"integration_cases":kinds,
                              "legacy_fields_unchanged":same_legacy(enriched,{k:v for k,v in plain.items() if k!="durations"}),
                              "observed_exact_duration_support_log":support["log_support"],
                              "observed_exact_duration_status":support["status"],
                              "cohort_duration_groups":enriched["durations"]["groups"],
                              "extreme_duration_weights":report([rows[-1]])["durations"]["global"]}))
