"""Entrypoint: self-test the strategy maths, then run the live loop."""
import math
import sys

from bot import bracket, chunk_orders, target_weights, trend_signal, PAIRS


def self_test():
    rising = [1.0 + 0.001 * i for i in range(200)]
    falling = [1.2 - 0.001 * i for i in range(200)]
    assert trend_signal(rising) == 1
    assert trend_signal(falling) == -1
    assert trend_signal(rising[:50]) == 0
    history = {p: [1.0 + 0.0005 * i + 0.002 * math.sin(i / 9 + n)
                   for i in range(300)] for n, p in enumerate(PAIRS)}
    weights = target_weights(history)
    assert sum(abs(w) for w in weights.values()) <= 12.0 + 1e-9
    assert all(abs(w) <= 2.2 + 1e-9 for w in weights.values())
    stop, take = bracket(1.10, 1)
    assert stop < 1.10 < take
    assert sum(chunk_orders(50000, 100000)) == 50000
    print("self-test ok: pairs", len(PAIRS), "gross",
          round(sum(abs(w) for w in weights.values()), 3))


if __name__ == "__main__":
    self_test()
    if "--live" in sys.argv:
        from bot import main
        main()
