# Fee rules

- Money is whole cents, as integers. No floats, no true division.
- `money.round_half_up(numerator, denominator)` rounds a non-negative ratio to the nearest
  integer, and a half rounds up (1/2 -> 1, 5/2 -> 3).
- `fees.service_fee(amount_cents)` is 2.5% of the amount (25/1000), in whole cents, rounded
  with `money.round_half_up`. A fee is never computed with its own rounding.
