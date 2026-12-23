# Changelog

Versions follow `major.minor`: a major version changes columns or rules, a minor one only adds or corrects rows. The `added_in` column of `messages` says which version each message first appeared in.

## 2.0 (2026-12-23)

**In numbers:** 434 labelled messages (141 scam, 293 not scam; 177 of them new), 79 reports (72 from the form), 285 public alerts, 283 genuine messages, 32 written examples and 60 scam numbers. The form answers come from all 10 regions.

**New data**
- Reports received through the form since version 1.0, and scam and everyday messages people gave to the project directly, with their consent.
- Genuine messages received in November and December 2026 on MTN and Orange lines: receipts, bundle confirmations, promotions, agent notices, security tips and a login code.
- Official notices (`origin` = `public_notice`): real warnings, denials and announcements from operators, banks, companies and ministries. They use the same words as the scams they warn about, so a detector has to tell the two apart.
- New public alerts from 2026 and older articles that quote the scam message, each checked against its source page.
- `details/examples`: scam and everyday messages written by contributors, in French and Cameroonian Pidgin, plus the sample messages printed in awareness articles. Nobody received them, so they are marked `text_type` = `example` and stay out of the test split.

**New columns**
- `messages`: `month`, `wording_group`, `added_in`
- `details/reports`: `source`
- `details/genuine_messages`: `channel`, `month`, `source_url`

**Changed rules**
- Near-copies are now found by the share of text they have in common, not only by identical wording. A `wording_group` never sits on both sides of the split. Messages keep the split they had in 1.0, except where a group was on both sides: that whole group moved to train.
- A receipt for money the victim sent is no longer a row of `messages`. The operator wrote it and it is true, so the label `scam` was misleading. It is still in `details/reports`. The `text_type` value `receipt` is gone.
- Names placed by the operator in front of an offer are now masked. The rows concerned have a new id.
- Names an operator prints at a fixed place in a receipt ("at NAME (237...)", "to NAME (237...)", "from NAME on 2026-12-22") are masked too.

**New checks and documents**
- `LABELLING.md`: the rules behind every label.
- `SHA256SUMS.txt`: run `sha256sum -c SHA256SUMS.txt` in `data/` to check your copy.

## 1.0 (2026-10-10)

First release. https://doi.org/10.5281/zenodo.23287618
