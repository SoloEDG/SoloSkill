#include "../../adc-017/native/ctc.cpp"

#include <array>
#include <chrono>
#include <cstdio>
#include <cstdint>
#include <cstdlib>

namespace {
struct Moment {
    LogWeight weight = unreachable;
    double mean = 0.0;
};

Moment choose(Moment left, Moment right, int scale) {
    if (left.weight.high == unreachable.high) return right;
    if (right.weight.high == unreachable.high) return left;
    if (left.weight < right.weight) std::swap(left, right);
    const auto tail = std::exp(natural_log(right.weight +
        LogWeight{-left.weight.high, -left.weight.low}, scale));
    return {log_add(left.weight, right.weight, scale),
            left.mean + (right.mean - left.mean) * (tail / (1.0 + tail))};
}

Moment emission(Moment value, LogWeight weight, double directional_score) {
    if (value.weight.high == unreachable.high) return value;
    return {value.weight + weight, value.mean + directional_score};
}

void center_action(const std::vector<double>& weights,
                   const std::vector<double>& weighted_means,
                   double total, double summed_means, double* out) {
    const auto pivot = static_cast<size_t>(std::max_element(weights.begin(), weights.end()) -
                                          weights.begin());
    double rest = 0.0;
    for (size_t k = 0; k < weights.size(); ++k) {
        if (k == pivot) continue;
        out[k] = (weighted_means[k] - (weights[k] / total) * summed_means) / total;
        rest += out[k];
    }
    out[pivot] = -rest;
}

uint32_t rng(uint32_t& state) {
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}
}

int curvature(const double* logits, const double* vector, size_t time,
              size_t vocab, const size_t* labels, size_t length, double* out, bool dual) {
    if (!time) return length == 0 ? CTC_OK : CTC_INFEASIBLE;
    const size_t states = 2 * length + 1;
    size_t minimum = length;
    std::vector<size_t> symbols(states);
    for (size_t i = 0; i < length; ++i) {
        symbols[2*i+1] = labels[i];
        if (i && labels[i] == labels[i-1]) ++minimum;
    }
    if (time < minimum) {
        std::fill_n(out, time*vocab, 0.);
        return CTC_INFEASIBLE;
    }
    const int scale = static_cast<int>(std::bit_width(time)) + 2;
    std::vector<LogWeight> weights(time*vocab);
    std::vector<double> direction(time*vocab);
    for (size_t t=0; t<time; ++t) {
        const auto row = logits + t*vocab;
        const auto peak = std::max_element(row,row+vocab) - row;
        const LogWeight offset{-std::scalbn(row[peak],-scale)};
        for (size_t k=0; k<vocab; ++k) {
            weights[t*vocab+k]=LogWeight{std::scalbn(row[k],-scale)}+offset;
            direction[t*vocab+k]=vector[t*vocab+k]-vector[t*vocab+peak];
        }
    }
    std::vector<double> local_curvature;
    if (dual) {
        local_curvature.resize(time*vocab);
        for (size_t t=0; t<time; ++t) {
            const size_t offset=t*vocab;
            const auto top=std::max_element(weights.begin()+offset,weights.begin()+offset+vocab)-weights.begin();
            double others=0., weighted_direction=0.;
            for (size_t k=offset; k<offset+vocab; ++k) {
                if (k==static_cast<size_t>(top)) continue;
                const double w=std::exp(natural_log(weights[k],scale));
                others+=w;
                weighted_direction+=w*direction[k];
            }
            const double norm=std::log1p(others);
            const double tangent=weighted_direction/(1.+others);
            for (size_t k=offset; k<offset+vocab; ++k) {
                weights[k]=weights[k]+LogWeight{-std::scalbn(norm,-scale)};
                direction[k]-=tangent;
                local_curvature[k]=std::exp(natural_log(weights[k],scale))*direction[k];
            }
        }
    }
    std::vector<Moment> alpha(time*states);
    alpha[0] = {weights[0], direction[0]};
    if (states>1) alpha[1] = {weights[symbols[1]],direction[symbols[1]]};
    for (size_t t=1; t<time; ++t) {
        const auto prior = alpha.data()+(t-1)*states;
        for (size_t s=0; s<states; ++s) {
            Moment start = prior[s];
            if (s) start=choose(start,prior[s-1],scale);
            if (can_skip(symbols,s)) start=choose(start,prior[s-2],scale);
            const auto k=t*vocab+symbols[s];
            alpha[t*states+s]=emission(start,weights[k],direction[k]);
        }
    }
    Moment terminal=alpha.back();
    if (states>1) terminal=choose(terminal,alpha[alpha.size()-2],scale);
    const LogWeight from_terminal{-terminal.weight.high,-terminal.weight.low};
    std::vector<Moment> beta(states), previous(states);
    beta[states-1]={{0.},0.};
    if (states>1) beta[states-2]={{0.},0.};
    std::vector<double> weights_by_class(vocab), centered(vocab), local(vocab);
    for (size_t t=time;t-- > 0;) {
        const auto prefix=alpha.data()+t*states;
        if (dual) {
            std::fill(weights_by_class.begin(),weights_by_class.end(),0.);
            std::fill(centered.begin(),centered.end(),0.);
            for (size_t s=0;s<states;++s) {
                const double w=std::exp(natural_log(
                    prefix[s].weight+beta[s].weight+from_terminal,scale));
                weights_by_class[symbols[s]]+=w;
                centered[symbols[s]]+=w*((prefix[s].mean+beta[s].mean)-terminal.mean);
            }
            const auto pivot=static_cast<size_t>(std::max_element(weights_by_class.begin(),
                weights_by_class.end())-weights_by_class.begin());
            double rest=0.;
            for (size_t k=0;k<vocab;++k) {
                if (k==pivot) continue;
                centered[k]=local_curvature[t*vocab+k]-centered[k];
                rest+=centered[k];
                out[t*vocab+k]=centered[k];
            }
            out[t*vocab+pivot]=-rest;
        } else {
            LogWeight peak=unreachable;
            double peak_mean=0.;
            for (size_t s=0;s<states;++s) {
                const auto joint=prefix[s].weight+beta[s].weight;
                if (peak < joint) {
                    peak=joint;
                    peak_mean=prefix[s].mean+beta[s].mean;
                }
            }
            const LogWeight offset{-peak.high,-peak.low};
            std::fill(weights_by_class.begin(),weights_by_class.end(),0.);
            std::fill(centered.begin(),centered.end(),0.);
            double total=0., mean=0.;
            for (size_t s=0;s<states;++s) {
                const double w=std::exp(natural_log(prefix[s].weight+beta[s].weight+offset,scale));
                const double moment=w*((prefix[s].mean+beta[s].mean)-peak_mean);
                weights_by_class[symbols[s]]+=w;
                centered[symbols[s]]+=moment;
                total+=w;
                mean+=moment;
            }
            center_action(weights_by_class,centered,total,mean,out+t*vocab);
            double model_total=0., model_mean=0.;
            for (size_t k=0;k<vocab;++k) {
                weights_by_class[k]=std::exp(natural_log(weights[t*vocab+k],scale));
                centered[k]=weights_by_class[k]*direction[t*vocab+k];
                model_total+=weights_by_class[k];
                model_mean+=centered[k];
            }
            center_action(weights_by_class,centered,model_total,model_mean,local.data());
            for (size_t k=0;k<vocab;++k) out[t*vocab+k]=local[k]-out[t*vocab+k];
        }
        if (t) {
            for (size_t s=0;s<states;++s) {
                std::array<Moment,3> options{};
                for (size_t j=0;j<3 && s+j<states;++j) {
                    if (j==2 && !can_skip(symbols,s+j)) continue;
                    const auto k=t*vocab+symbols[s+j];
                    options[j]=emission(beta[s+j],weights[k],direction[k]);
                }
                previous[s]=choose(choose(options[0],options[1],scale),options[2],scale);
            }
            previous.swap(beta);
        }
    }
    return CTC_OK;
}

extern "C" int hvp_probe(const double* logits, const double* vector, size_t time,
                         size_t vocab, const size_t* labels, size_t length, double* out) {
    return curvature(logits,vector,time,vocab,labels,length,out,false);
}

extern "C" int hvp_dual_probe(const double* logits, const double* vector, size_t time,
                              size_t vocab, const size_t* labels, size_t length, double* out) {
    return curvature(logits,vector,time,vocab,labels,length,out,true);
}

int main(int argc, char**) {
    const bool dual=argc>1;
    constexpr size_t time=1536, vocab=16, targets=192, directions=4;
    std::vector<double> logits(time*vocab), vector(time*vocab*directions), out(time*vocab);
    std::vector<size_t> labels(targets);
    uint32_t seed=17;
    for (auto& x:logits) x=(static_cast<int>(rng(seed)%257)-128)/32.0;
    for (auto& x:labels) x=1+rng(seed)%(vocab-1);
    for (auto& x:vector) x=(static_cast<int>(rng(seed)%257)-128)/128.0;
    for (int round=0;round<7;++round) {
        const auto start=std::chrono::steady_clock::now();
        double checksum=0.;
        for (size_t i=0;i<directions;++i) {
            if(curvature(logits.data(), vector.data()+i*time*vocab, time, vocab,
                         labels.data(),targets,out.data(),dual)!=CTC_OK) return 2;
            for (size_t j=0;j<out.size();++j) checksum+=(static_cast<int>(j%23)-11)*out[j];
        }
        const auto elapsed=std::chrono::duration<double,std::milli>(
            std::chrono::steady_clock::now()-start).count();
        std::printf("{\"run\":%d,\"milliseconds\":%.12g,\"checksum\":%.17g}\n",round,elapsed,checksum);
    }
}
