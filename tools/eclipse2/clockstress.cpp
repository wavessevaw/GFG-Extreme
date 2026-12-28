// SPDX-License-Identifier: GPL-3.0-or-later
// Supply intermittent late/missing analyses, hard stops, missed flips, cuts
// and real arrivals 1-8 slots apart. These are logic checks, not a time model.
#include "kfg_forecast.hpp"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <random>
using F=KfgForecast;
using Phase=F::Phase;
int main() {
    std::mt19937 rng(408709);
    for(unsigned hz : {60,80,90}){
        unsigned real=0, next=0, uneven=0, projections=0, generated=0;
        F f;
        F::Pair p{};
        for(unsigned t=0;t<1000000;++t){
            if(t%1271==0){
                f.reset();
                p={};
                next=t;
                assert(!f.motion.fixed && !f.motion.awaiting && !f.previousProjection);
            }
            if(rng()%80==0)++uneven;
            f.displayPressure(uneven);
            if(p.valid && rng()%4!=0)p.completed=p.seq;
            bool arrival=t==next;
            unsigned cap=hz/2;
            auto s=arrival?f.arrive(++real,t,cap,hz,t%1271!=0,p):f.held(real,t,cap,hz,p);
            const bool spare=t%59>1;
            auto raw=s;
            s=f.align(s,p,arrival,spare);
            if(f.media.corrected){
                assert(spare && !f.shutterPause && p.ready() && !p.cut && !p.quiet);
                assert(s.analyze==raw.analyze);
                if(s.phase==Phase::Project)assert(raw.phase==Phase::Project && F::horizon(s)<=F::horizon(raw));
            }
            assert(f.delay<=2 && f.motion.fixed<=2);
            assert(s.den && std::isfinite(s.ratio) && s.ratio>0);
            if(s.generated()){
                assert(f.span && s.num>0 && s.num<s.den);
                ++generated;
            }
            if(s.phase==Phase::Project){
                ++projections;
                assert(!arrival && p.ready() && !p.cut && !p.quiet);
                assert(F::horizon(s)>0 && F::horizon(s)<=.97f);
                float last=f.previousProjection;
                float adjust=f.retime(s,-float(rng()%9)/10);
                assert(adjust>=-1 && adjust<=0);
                assert(f.previousProjection>=last);
            }
            if(f.allowLead(p,hz)){
                assert(F::Motion::fit(p) && f.delay && !f.cooldown && !f.motion.loss);
            }
            if(arrival){
                next=t+(rng()%3 ? 2 : (1+rng()%8));
                float a=f.span*(t%242<121?9.f:-9.f);
                p={s.analyze,real,real-(rng()%4==0),true,rng()%50==0,rng()%18==0,rng()%7!=0,true,a,0,a*.6f,0};
                f.sample(rng()%35?500:16000,1000000000/hz);
            }
            if(s.generated())f.warpSample(rng()%35?300:8000,1000000000/hz);
        }
        printf("%u Hz %u generated, %u projections\n",hz,generated,projections);
    }
}
