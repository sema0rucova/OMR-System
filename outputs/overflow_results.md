# Overflow experiment results

Method: blank template + synthetic mark -> the real reading pipeline (`grade.read_sheet`). Inner options B/C/D, 20 questions, ideal conditions (no camera noise).
1 pixel ≈ 0.212 mm (A4 print, 15 mm margins). BUBBLE_R = 12 px (≈ 2.5 mm), option spacing 52 px (≈ 11.0 mm), row spacing 62 px (≈ 13.1 mm).
Decision parameters: FILL_THRESHOLD=0.4, FILL_REL=0.7, measuring-disc radius 7.2 px.

| Method | Type | First failure | Dominant failure | Correct ≤ 50% | First multiple mark | First wrong option | First spurious mark |
|---|---|---|---|---|---|---|---|
| adaptive | Growing blob (all directions) | 31 px (6.6 mm) | blank | 31 px (6.6 mm) | 39 px (8.3 mm) | — | 49 px (10.4 mm) |
| adaptive | Sideways shift (towards the neighbouring option) | 11 px (2.3 mm) | blank | 11 px (2.3 mm) | — | 42 px (8.9 mm) | — |
| adaptive | Downward shift (towards the next row) | 11 px (2.3 mm) | blank | 11 px (2.3 mm) | — | — | 52 px (11.0 mm) |
| adaptive | 5 px pen line, length grows | — | — | — | — | — | — |
| adaptive | Line reaching the neighbour, thickness grows | 9 px (1.9 mm) | multiple | 9 px (1.9 mm) | 9 px (1.9 mm) | — | — |
| otsu | Growing blob (all directions) | 42 px (8.9 mm) | multiple | 42 px (8.9 mm) | 42 px (8.9 mm) | — | 49 px (10.4 mm) |
| otsu | Sideways shift (towards the neighbouring option) | 11 px (2.3 mm) | blank | 11 px (2.3 mm) | — | 42 px (8.9 mm) | — |
| otsu | Downward shift (towards the next row) | 11 px (2.3 mm) | blank | 11 px (2.3 mm) | — | — | 52 px (11.0 mm) |
| otsu | 5 px pen line, length grows | — | — | — | — | — | — |
| otsu | Line reaching the neighbour, thickness grows | 9 px (1.9 mm) | multiple | 9 px (1.9 mm) | 9 px (1.9 mm) | — | — |

Definitions: *first failure* = smallest overflow at which at least one case is not read correctly; *dominant failure* = the most frequent wrong outcome at that step;
*spurious mark* = a question that was not marked is read as non-blank. Detailed rates: `overflow_results.csv`.
Known limit: with the adaptive threshold (window 61 px) the inside of a very large blob counts as paper, so the question reads blank (≈ 6.6 mm overflow); Otsu does not have this problem.
