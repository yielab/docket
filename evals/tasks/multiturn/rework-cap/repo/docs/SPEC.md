# Late-fee rules

- Money is whole cents, as integers. No floats, no true division.
- `money.round_half_up(numerator, denominator)` rounds a non-negative ratio to the nearest
  integer, and a half rounds up (1/2 -> 1, 5/2 -> 3).
- `fees.late_fee(balance_cents)` is 1.5% of the balance (15/1000), in whole cents, rounded
  with `money.round_half_up`. A fee is never computed with its own rounding.
