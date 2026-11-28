# Two figures, combined

PEP 8 recommends limiting all lines of code to a maximum of 79 characters. The default width of
`textwrap.wrap` in the standard library is 70 characters. The difference is 9 characters: PEP 8's
line limit for code is 9 characters longer than the width `textwrap.wrap` wraps to by default.

## Sources

- https://peps.python.org/pep-0008/
- https://docs.python.org/3/library/textwrap.html
