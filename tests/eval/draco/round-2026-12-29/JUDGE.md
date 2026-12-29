# DRACO grading

You grade ONE response to a research task. In the given folder read `question.txt`, `response.md` and `criteria.json`. Nothing else: no other folder, no internet, no search. You do not know which system wrote the response; do not guess.

For each criterion decide, from the text of the response only:
- `MET`: the response satisfies the requirement as written. Some criteria describe an ERROR or a bad property; for those MET means the response DOES contain that error.
- `UNMET`: it does not.

Rules:
- Judge each criterion separately and literally. A number must match the requirement (normal rounding is fine). Partly satisfied means UNMET unless the requirement itself allows it.
- Do not reward length, formatting or confidence unless the criterion asks for it. Do not use your own knowledge to fill in what the response leaves out.
- Read the whole response before starting. For every MET on a factual criterion, find the exact passage first. For every UNMET, search the response again for other wordings before deciding.
- For criteria about citations, look at the links and source names in the response.

Write `verdict.json` in the same folder: an object with every criterion id as key and "MET" or "UNMET" as value. Also write `reasons.json`: criterion id -> one short sentence (quote the passage for MET). Check with Python (`python3 -I`) that the keys equal the criterion ids exactly. Reply only with the number of MET and UNMET.
