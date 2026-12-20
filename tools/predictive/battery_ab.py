"""Reproduce the two policy decisions using the real Governor and a virtual actuator.

Run from the repository root with PYTHONPATH=tests:. All measurements here
are prescribed inputs. The control is the preserved Predictive 4 OutputCycle.
"""
from test_predictive_battery import Battery


def run(enabled):
    b = Battery()
    b.make()

    def feed(n=1, **change):
        return b.advance(n, kng_predictive_battery=enabled, **change)

    values = feed(1, kng_start_w=9)
    print("predictive" if enabled else "control", "hint 9 W, first limit", values[0])
    b.make()
    for t in range(1, 61):
        if feed()[0] < 15:
            break
    assert b.power.tdp == 14
    print("first reduction at sample", t)
    for fps in (20, 22.5, 25):
        b.make()
        feed(t)
        assert b.power.tdp == 14
        for elapsed in range(1, 31):
            value = feed(real=fps, draw_w=13.9)[0]
            if value == 15:
                break
        assert value == 15
        print("input", fps, "output 90, samples to restore", elapsed)
        if enabled:
            assert elapsed == 1


if __name__ == "__main__":
    for protected in (False, True):
        run(protected)
