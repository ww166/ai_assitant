"""Signal generation library.

A signal is a function from (Bar history) -> float [-1, 1] representing
position strength (negative = short, positive = long, 0 = flat).

Signals are pure, deterministic, and side-effect free.
"""
