---
name: job-application-prep
description: "Job application preparation for Australian employers. Use to assess a job ad for fit or pay; to write or edit a CV, cover letter, selection criteria, short statement (EOI, cadetship, scholarship) or screening answers."
license: MIT
---

# Job Application Prep

Every claim in an application is **traceable**: to the user's career notes or memory store, a document the user gave you, or something they said in this conversation. Plans are written as plans, and qualifiers keep the strength they used.

The user submits. Stop at ready-to-submit unless they authorise submission in this conversation.

## Pick the branch

- **Assess a job**: do Match, then answer.
- **Prepare an application**: do all four steps, for the documents the employer asks for.
- **Edit existing material**: change what the user asked for, keep the rest of their wording, then do Check on the files you touched.

## 1. Match

Read the domain guide for the role: `references/domain_teaching.md`, `references/domain_it.md` or `references/domain_retail.md`. Research the employer from its own site, and keep the source URL for every pay rate, date and programme detail.

Map each requirement to the candidate's evidence and mark it Strong, Partial or Gap.

Done when every requirement in the ad has a row and every gap is stated plainly.

## 2. Facts

Gather the candidate's latest confirmed facts from their career notes, CV files, or memory store (ask once where these live and keep the answer for later runs):

- working rights, clearances and accreditation
- contact details
- the experience that best answers this employer

Ask the user for notice period, earliest start and weekly availability with its date window, unless they have already said. A clearance or visa record older than six months is confirmed with them before use.

Done when each fact is confirmed or on the list of open items.

## 3. Write

Files go in `<applications-dir>/<year>_<employer>_<role>/`. Ask once where `<applications-dir>` lives and keep the answer for later runs; with no preference, use `~/Documents/applications/`. For example:

- `<Name>_CV_<Employer>.tex` and `.pdf`
- `cover_letter_seek.md`, plus `cover_letter_seek.txt` for portal text boxes
- `selection_criteria.md`, `statement.md`

**CV.** Read `references/wulfie_principles.md`, start from `assets/template_cv.tex`, and follow the domain guide's length. Put clearances and working rights at the top. Bold at most one phrase per entry. Subjectless action bullets are normal here.

**Cover letter.** Motivation, then the strongest matches from step 1, then a short close.

**Selection criteria.** One STAR or CAR response per criterion.

**Screening answers.** Reuse the wording confirmed in step 2.

**Motivation and short statements** (EOI, cadetship, scholarship, "why us"):

1. Give the real reason. State a practical motive plainly or leave it out; the genuine match carries the argument.
2. Find out what the programme actually offers, then pick the one or two things most useful to the candidate now and say why.
3. Tie each insight to something they saw or did. Cut a sentence that cannot name its source.
4. Check the argument against their timeline, including placements they will finish before the start date.
5. Promise what they can deliver, and give a hope one sentence.
6. Vary sentence openings: people as subjects where natural, without a run of sentences starting with "I".
7. Stay inside the word limit.

When a fact is ambiguous (supervision level, availability window, where a statement belongs), read `references/pitfalls.md`.

Done when each required document exists and every claim in it is traceable.

## 4. Check

Build the CV with `<SKILL_ROOT>/scripts/build_cv.sh <app-dir> <cv.tex> <cv.pdf> <pages|any>` (`<SKILL_ROOT>` is this skill's directory) and look at `/tmp/cv_check.png` for alignment, page breaks and overflow. A missing font or `xelatex` is a blocker to report, not a reason to substitute.

Read all documents side by side: dates, roles, working rights and availability agree.

Update the user's notes or memory record for this employer and role (if they keep one) with file versions, open items and status (`unsubmitted` until the user says otherwise). Correct any record they corrected today.

Done when the CV has been inspected, the documents agree, and the user has the file list, the open items and the submission status.
