# Gemara Blocks: build brief for the sharper segmentation rules

Written 17 Dec 2026 from David's answers in the rules review doc: https://docs.google.com/document/d/1loldxgBQ00Ttb8Opv4V80VKEpM0hkA7Gk5n_GJwZJaA/edit

Decisions in the doc: 32 Keep, 4 Change (A1, A2, A3, A6, narrowed as below), 1 Discuss (B5, left out of this build).

## Ground rules

- The finished app uses no AI. Every rule here is a fixed rule over the Aramaic words, Sefaria's segments and Steinsaltz's English that the app already fetches. The AI output in the test files was only a yardstick for measuring the rules; nothing in the app may call a model.
- Repo: github.com/davidross01/gemara-blocks, branch off main (b85da51 when this was written). The code lives in src/lib/segmentation: markers.ts (phrases), rules.ts (labels), grammar.ts (flow and confidence), pipeline.ts (putting it together). Splitting a Sefaria segment into several blocks is new: today the app never splits one.
- Work on a branch and open a draft pull request for David to review. Don't merge.
- The Python model of every rule is in this folder and is the reference: engine_v2.py (rules as written), approved.py (the approved set, with the four narrowed rules and the A5 fix), baseline.py (an exact port of today's app, matches it on 163 of 163 segments). Port the rules from there to TypeScript and check the port against them.
- Everything this brief names is in docs/segmentation-rules-plan/ on the segmentation-rules-plan branch. Run the Python from that folder (`python3 approved.py`); it needs no packages beyond the standard library.

## Test harness and the numbers to hit

The rules apply to every sugya the app opens, not only these 15. The 15 are only the test set used to measure them.

- Test data: the 15 sugyot in data/ next to this brief (data/source/*.json = Sefaria segments with Hebrew and English, data/ai/*.json = the yardstick moves, data/engine/*.json = today's app output for the same segments). Use the source files as test fixtures; the ai files are for scoring only.
- Scoring: evaluate.py (label agreement, boundaries, merged segments, speakers); `python3 approved.py` prints every figure below.
- Expected numbers on the 15 sugyot (best case: the rules were tuned on these same sugyot, so new sugyot will score lower):

| Measure | Today | Approved set |
|---|---|---|
| Blocks | 163 | 283 |
| Labels that agree with the yardstick | 73 of 261 (28.0%) | 137 of 261 (52.5%) |
| Yardstick moves that start mid-segment, found | 0 of 108 | 72 of 108 |
| Two-move segments split fully / partly (of 76) | 0 / 0 | 47 / 8 |
| New block starts that the yardstick also has | 100.0% (no cuts inside segments) | 83.0% |
| Speaker layer agreement | 72.0% | 75.9% |

The TypeScript build should land within one or two of these counts; a bigger gap means the port differs from approved.py.
- Add a second check on a few sugyot that are not in the 15 (David to pick, or any daf he knows well) before calling the build done, since the 15 were used to tune the rules.

## Part A: splitting a segment into blocks

A cut is a word position inside a Sefaria segment where a new block starts. No block is shorter than two words. Cuts come from the rules below; A11 decides when the weaker words may cut.

- **A1.** New block when a named sage starts speaking: אמר רב פפא, רבא אמר. Not when the name is part of a chain of transmission (אמר רבי יוחנן משום, דאמר).
  - **Changed.** Do not cut inside a dispute: in X אמר … וY אמר (or … חד אמר …) the whole dispute stays one block, so no cut at the second side and none at the first side when a second side follows within about 15 words. Also skip any name that is part of a chain of transmission within the six words before it (אמר רבה בר בר חנה אמר רבי יוחנן, וכדרב יהודה אמר רב). As written it made 27 cuts, 15 of them wrong; the narrowed rule drops 8 blocks and adds one matching label.
- **A2.** New block at a turn of dialogue: אמר ליה, אמרו לו, אמר להו, אמר לך, אמרי.
  - **Changed.** No cut at ואמרי לה ("some say"), and no cut at a reply word when another rule already cuts within the next two words. As written half of its 28 cuts were wrong. Note for the build: most of the remaining wrong cuts are inside stories (the oven of Akhnai, the Berakhot greeting story), where the yardstick keeps a whole exchange as one Ma'aseh. Leave that as is for now.
- **A3.** New block at an objection or proof opener: מיתיבי, איתיביה, ורמינהו, תא שמע, איני, אלא מעתה, אי הכי, ותו, והא, והכתיב, והתניא, מתקיף לה, אמאי.
  - **Changed.** Keep the strong openers (מיתיבי, איתיביה, ורמינהו, תא שמע, אי הכי, אלא מעתה and the rest of the list) but drop והא and אמאי as cut words. As written 15 of its 19 cuts were wrong.
- **A4.** New block at an answer opener: לא קשיא, הכא במאי עסקינן, חסורי מחסרא, תנאי היא, הא מני, לא צריכא, איכא בינייהו, הכי קאמר.
- **A5.** New block at a deflection: דילמא, מי כתיב, מי דמי, התם, הא אמר, and before "X שאני" ("X is different"); also "לא" answering מאי לאו.
  - **Kept, with one fix.** התם does not cut when it only opens a comparison (התם … הכא …) inside the same speaker's words, unless an objection or a question came earlier in the segment.
- **A6.** New block at the pivot אלא, but not in אלא מעתה, אלא לאו, or after לא/אין/אינו ("not X but Y").
  - **Changed.** Cut at אלא only after a kushya or a dchiya: an objection or deflection opener earlier in the same segment, or a segment that opens with one. The existing exceptions stay (אלא מעתה, אלא לאו, "not X but Y"). As written 7 of its 9 cuts were wrong.
- **A7.** New block at a hava amina or its answer: מהו דתימא, סלקא דעתך, סברוה, אי תנא … הוה אמינא, קא משמע לן.
- **A8.** New block right after a probe question: after מנא לן, מנא הני מילי, מאי טעמא, מאי בינייהו, היכי דמי, the answer becomes its own block.
- **A9.** New block at a closing word: שמע מינה, תיובתא, קשיא, תיקו. Not when a named sage says it (אמר רב ששת תיובתא stays whole).
- **A10.** New block where a source is brought in: כדתניא, ותני עלה, תנו רבנן, תלמוד לומר, אל תקרי, כדרב…
- **A11.** Check the cut against Steinsaltz's English: weaker cut words are used only as many times as the English has lead-ins ("The Gemara asks", "Rava said:") in that segment.
- **A12.** Give each block its own English: the live app gets Sefaria's English with bold for the literal translation of the Aramaic, so the bold words can be lined up with the Aramaic of each block.
  - **Kept, check it.** This one could not be measured: the test files have no bold. Build it, then check the English under each block by eye on a few segments before relying on it. Where the bold can't be lined up with a block, show the whole segment's English once, as today.

## Part B: labels

Labels are given per block after splitting. B1 to B4 change how markers are weighed; B6 to B14 add or sharpen labels; B15 to B17 add a second layer (kind of answer, kind of question, speaker). New labels the taxonomy needs: Probe, Diyuk, Shma minah, Mishnah / Baraita, Chiddush (paired with Hava amina), Dchiya.

- **B1.** The opening words count most: a marker in the first three words of a block outweighs one further in (markers further in count 40%, except closing words at the end).
- **B2.** Match whole words (with ו, ד, ה, ל, ש, כ in front), not letters inside other words.
- **B3.** Use Steinsaltz's English lead-in as strong evidence: "The Gemara raises an objection" → Kushya, "The Gemara rejects this proof" → Dchiya, "The Gemara answers" → Terutz.
- **B4.** A block with no marker that comes right after a kushya, probe or ba'aya is a Terutz.
- **B6.** Judge a תא שמע or מיתיבי by what follows: if the next block or the one after answers or deflects it, it is a Kushya; if it ends in שמע מינה, it is a Re'aya.
- **B7.** Give probes their own label: מאי טעמא, מנא הני מילי, מנלן, במאי קמיפלגי, מאי בינייהו, היכי דמי, פשיטא, למה לי, and a block opening with מאי.
- **B8.** Give diyuk its own label: מכלל, דיקא נמי, מדקתני, מדקאמר, אלמא, טעמא ד…, and "apparently" in the English.
- **B9.** Give שמע מינה its own label (Shma minah) instead of Maskana.
- **B10.** Give tannaitic sources their own label (Mishnah / Baraita): תנו רבנן, ת״ר, תניא, תנן, דתנן, כדתניא, ותני עלה, מתני׳.
- **B11.** Pair hava amina with its chiddush: after אי תנא … הוה אמינא or סברוה, the next block (קא משמע לן, תנא) is the Chiddush.
- **B12.** Read the kushya wording: אי הכי and אלא מעתה are a Kushya by reductio; והא, ומי מצית אמרת, ותו, והכתיב, והתניא, מתקיף לה are a Kushya; ליתני / וליתני asks about the Mishnah's wording.
- **B13.** Deflection words make a Dchiya: מי כתיב, X שאני, התם, הא אמר, דילמא.
- **B14.** Label a block Ela (pivot) only when אלא opens it.
- **B15.** Show which kind of answer a Terutz is: okimta (הכא במאי עסקינן, לא צריכא, כגון), distinction (לא קשיא, הא ב… הא ב…), different tannaim (תנאי היא, הא מני), emendation (חסורי מחסרא), re-reading (הכי קאמר), practical difference (איכא בינייהו).
- **B16.** Show which kind of question a Kushya or Probe is: contradiction (רמי, ורמינהו), objection from a tannaitic source (מיתיבי, והתניא), from a verse (והכתיב, מי כתיב), reductio (אי הכי, אלא מעתה), redundancy (למה לי, פשיטא), asks the reason (מאי טעמא), asks the source (מנא הני מילי), not comparable (מי דמי, שאני), a different reading (דילמא).
- **B17.** Mark who speaks in each block: a named Amora (אמר רב X, רבא אמר), a tannaitic source (תנו רבנן, תנן, מתני׳), or the anonymous Gemara (stam).

**Open, not in this build: B5.** A reply to a proof (after re'aya or ta shema) is a Dchiya, and "לא" answering מאי לאו is a Dchiya. On the 15 sugyot it fixes 2 labels and breaks 2 (with the approved set: 137 labels agree without it, 138 with it). It depends on keeping Dchiya apart from Terutz. Leave it out unless David settles it; if he does, it is L5 in engine_v2.py.

## Part C: the explanation under each block

Each block gets a short explanation built from the same rules, so it never claims more than the rules found. Lines are shown only when they have something to say.

- **C1.** Marker line: name the words that gave the label, in Hebrew, with their meaning.
- **C2.** Position line: say where the block stands in the flow.
- **C3.** Target line: link to the earlier block this one acts on (the kushya it answers, the proof it deflects, the statement it explains).
- **C4.** English check line: quote Steinsaltz's lead-in and say whether it agrees.
- **C5.** Kind line: the finer kind from B15 and B16, when there is one.
- **C6.** Doubt line: say when the evidence is weak or two rules disagree, and name the runner-up label.
- **C7.** Standing line: say whether this answer stands or is later dropped (an אלא pivot later retires it), using the app's existing standing-position check.
- **C8.** Speaker line: the speaker layer from B17, with the name when there is one.

## Order of work

1. Add the 15 sugyot as fixtures and a test that runs today's pipeline and checks it matches baseline.py (163 blocks).
2. Add splitting (Part A) to pipeline.ts, one rule at a time, checking the counts against approved.py after each.
3. Add the label rules (Part B) in rules.ts and markers.ts, then the second layers (B15 to B17).
4. Add the explanation lines (Part C) and show them in the block view.
5. Check the totals against the table above, then check a few new sugyot by eye with David.
6. Open a draft pull request with before and after numbers.

## Files in this folder

- approved.py: the approved rule set, runnable; writes approved_measure.json.
- engine_v2.py: every rule as written in the review doc (S1 to S11 = A1 to A11; L rules = B rules, B11 = L12, B12 = L13, B13 = L16, B14 = L17, B15 = L14).
- baseline.py, markers_main.ts: today's app, ported, and the marker file it was ported from.
- evaluate.py, common.py, align.py: scoring against the yardstick.
- rows.json, suggestions.json: the review doc's rows and the suggestions.
- approved_measure.json: the numbers in the table above.
- data/: the 15 test sugyot (source, ai, engine).
