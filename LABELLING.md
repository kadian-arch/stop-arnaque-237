# Labelling guideline

How a message gets its label. Anyone who reviews or re-labels this dataset follows the same rules.

## 1. Is it a scam?

`scam`: the message is part of an attempt to take money, codes, an account or personal details by deceiving the reader.

`not_scam`: the message is what it says it is, from the sender it names or from an ordinary person. A pushy advert, a lottery run by an operator or a loan reminder is still `not_scam` when it is genuine.

Decide from the message and from what is known about its source, in this order:

1. **The source states it.** A fact-checker, an operator, a ministry or the person who lost money says it was a scam. A person shares a message their operator really sent.
2. **The message asks for something no genuine sender asks for**: a PIN or code, a fee before a prize, job, visa or loan is paid, money returned to a different number, a code to dial to "cancel" something.
3. **The message claims something that can be checked and is false**: a recruitment the company denies, a credit that never reached the balance, a government page at a free address.

If none of these settles it, the message is left out. It is never labelled by guess.

## 2. Cases that look alike

| Case | Label | Why |
|---|---|---|
| "You have received 25,000 XAF..." typed by a person, balance unchanged | `scam` | A copy of the operator's notice, sent to make the reader "return" money |
| The same wording sent by the operator after a real transfer | `not_scam` | The notice is true |
| Receipt of the money the victim sent | not in `messages` | The operator wrote it and it is true. It stays in `details/reports` as proof of the loss |
| "Never share your PIN. Call 8460" from the operator | `not_scam` | It warns and asks for nothing |
| A ministry or company denying a fake recruitment | `not_scam` | The fake advert it denies is the scam and has its own row |
| An investment page paying 30% a day with referral levels | `scam` | The return is impossible and new members pay the old ones |
| A forwarded scholarship that exists on the organisation's own site | `not_scam` | Checked at the source |
| Somebody asks a relative for money in plain words | `not_scam`, unless the source says the account or identity was false | Asking is not deceiving |

## 3. Which kind of scam?

Codes are in [TAXONOMY.md](TAXONOMY.md). Give every kind that the message itself shows, the main one first. Two rules avoid most mistakes:

- The **story** and the **demand** are separate kinds. A fake job that asks for a file fee is `fake_job` and `advance_fee`.
- Label the message, not everything the person has ever met. When a reporter ticked four or more kinds and the text does not narrow them down, `multi_scam` is true.

## 4. Text type

- `verbatim`: the words as received. Cuts made by the source are shown as (…).
- `retold`: the person's own account, mostly of calls.
- `example`: written to show what such a message looks like, by a contributor or by an awareness page. Nobody received it. Examples are kept in their own table and never used in the test split.

## 5. Checks

1. Each row is read against its source (screenshot, page or form answer) by the project lead.
2. Two other people label a random sample without seeing the existing label, the source or each other's answers. Cohen's kappa is computed on their answers and published in `annotations/`. This check has not been run for version 2.0.
3. Every disagreement is looked at again with the source. If the label was wrong it is corrected. If the rule was unclear this guideline is.
