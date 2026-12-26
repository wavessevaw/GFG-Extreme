// SPDX-License-Identifier: GPL-3.0-or-later
// Exercise the real clock in isolation. All history is assumed reliable
// apart from the stated timeline delays. No GPU or actual flips here.
#include "kfg_forecast.hpp"
#include <iostream>
#include <random>

using Clock = KfgForecast;
using Phase = Clock::Phase;
enum Inputs { Fixed, Irregular, LatePoll, LongGap };

static void simulate(unsigned rate, Inputs scenario) {
    Clock clock;
    Clock::Pair ready;
    ready.valid = ready.mapped = ready.turn = true;
    ready.seq = ready.completed = 1;
    std::mt19937 intervals(3319);
    unsigned id = 0, next = 0;
    unsigned generated = 0, projected = 0, holds = 0, native = 0;
    for (unsigned tick = 0; tick < 5490; ++tick) {
        auto pair = id > 1 ? ready : Clock::Pair{};
        const bool arrived = tick == next;
        if (arrived && scenario == LatePoll && id % 11 == 10)
            pair.completed = 0;
        auto s = arrived ? clock.arrive(id+1, tick, 45, 90, id != 0, pair)
                         : clock.held(id, tick, 45, 90, pair);
        if (arrived) {
            ++id;
            if (scenario == Irregular) next += 2 + intervals() % 4;
            else if (scenario == LongGap) next += id % 31 == 0 ? 6 : 2;
            else next = (id * 90 + rate - 1) / rate;
        }
        if (tick < 90) continue;
        generated += s.generated();
        projected += s.phase == Phase::Project;
        holds += s.phase == Phase::Repeat;
        native += s.phase == Phase::Native || s.phase == Phase::Carry;
    }
    const char *names[] = {"fixed", "irregular", "late-poll", "long-gap"};
    std::cout << names[scenario] << ',' << rate << ',' << native << ','
              << generated << ',' << projected << ',' << holds << '\n';
}
int main() {
    std::cout << "case,fixed_rate,real,generated,of_which_projections,holds\n";
    for (unsigned rate : {45,44,40,35,30,25,24,20}) simulate(rate, Fixed);
    simulate(0, Irregular);
    simulate(45, LatePoll);
    simulate(0, LongGap);
}
