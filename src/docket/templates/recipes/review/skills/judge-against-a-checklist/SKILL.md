---
name: judge-against-a-checklist
description: How to judge one item against one criterion of a checklist, quote first and verdict second, with unclear rather than a guess, and how to keep the rows complete.
---

# Judge against a checklist

Use this on the `judge` step of the `review` pipeline. The criteria are rows of the pod's
`criteria` set, loaded from the checklist file; this skill says how to judge one, not what to
judge.

## One cell at a time

- A cell is one item and one criterion. Open the item, read the whole of it once, then take the
  criteria in order. Do not judge from memory of an earlier item.
- Find the words of the item that bear on the criterion before you decide anything. Copy them,
  exactly as written, into `quote`: a changed word, a joined pair of sentences or a summary is not
  a quote. A quote is short, usually one sentence or a clause; take the sentence that carries the
  point, not a paragraph around it.
- Then give the verdict, and only then the reason, in one or two sentences that tie the quote to
  the criterion.

## The three verdicts

- `meets`: the quote says what the criterion asks for. The criterion's wording decides, not what
  such an item usually says. Look for a sentence that qualifies it later in the item, such as an
  exception, a condition, a cap or a longer period, before you settle.
- `fails`: the quote says something the criterion rules out, or the item states the opposite of
  what the criterion asks. Quote the sentence that does it.
- `unclear`: the item says nothing on the criterion, or says it in a way that two careful readers
  could take differently. Leave `quote` empty when the item is silent, and say so in `reason`
  ("the item has no clause on notice periods"). Never infer what the item does not say, never read
  a silence as a pass and never read a silence as a failure.

## Do not

- Do not guess. An `unclear` that a person reads in a minute is cheaper than a `meets` nobody
  rechecks.
- Do not carry a verdict from one criterion to the next because the two sound alike: each cell is
  its own row with its own quote.
- Do not judge the item's fairness, its price or the people it names; judge it against the
  criterion written in the row.
- Do not leave a cell out because it is hard. A missing row is found by a query and sent back; an
  `unclear` with a reason is an answer.

## Keeping the rows complete

- Add the criteria first, then each item as you open it, then its findings. The set of items is
  what you opened: open every item the task names, and say in your reply which ones you could not
  read.
- `cell` is the item, a slash and the criterion, so a repeated add changes nothing. A row that
  exists and is wrong is changed with the update tool.
- End the reply with the number of items and the number of criteria you judged.
