# Submission checkpoints

**Deadline:** Sunday 27 December 2026, before 11:59 PM, submitted on eLearn by the group leader.
Late within 1 week caps the mark at 40%; after that it is a zero.

Last updated: 17 December 2026

## Blocked: waiting on others

- [ ] **Student IDs** for Kung Qing Si Yu and Gabriel Yong Jia Xin Su.
      Both are `[ID]` placeholders in `report/report.tex` (cover table) and on slide 1 of the deck.
- [ ] **Lecturer: single `.py` file or not?** The brief says "Program source file in either .py
      or .ipynb, including .txt files". Ask whether that means one `main.py`, or whether the
      `playlist_manager` package submitted as a zip is fine.
      - If one file: merge the package into `main.py` and update the report's architecture
        section (module diagram, modules table) and slide 4 ("Nine Modules, Nine Tasks").
      - If a zip is fine: no code change.

## Deliverables

| # | Deliverable | Status |
|---|---|---|
| 1 | Report (.pdf) | Drafted (`report/report.pdf`). Needs the IDs and real sample output. |
| 2 | Presentation deck (.pdf) | `.pptx` done (`slides/Music_Playlist_Manager.pptx`). Export to PDF after the IDs are in. |
| 3 | Source code + .txt files | Code done. Sample `.txt` data still to add; final form depends on the lecturer's answer. |
| 4 | Contribution log, signed by each member | Not started. |
| 5 | Signed Declarations and Acceptance | Not started. |
| 6 | Recorded presentation link (access: "Everyone") | Not started. |

## To do once unblocked

- [ ] Add sample data: `songs.txt`, `playlists.txt`, `listening.txt`. `data/` is currently
      git-ignored, so decide whether to ship the samples in the repo or only in the submission.
- [ ] Replace the invented examples in the report with real program output: the menu header
      ("12 songs | 4 playlists") and the section 4.5 display table.
- [ ] Fill in the IDs in the report and the deck, rebuild both, and export the deck to PDF.
- [ ] Draft the contribution log template (member, components, dates, signature). Each member
      fills in their own rows. Contribution is 30 marks, graded per student.
- [ ] Declarations form: write an accurate AI Usage Statement. All three members sign both it
      and the Academic Honesty Acknowledgement.
- [ ] Record the presentation. Each member explains and demos the part they built.
- [ ] Email the lab instructor to book a Week 13 evaluation slot (viva on program logic, file
      handling, validation and errors).
- [ ] Commit `report/` and `slides/`.

## Optional

- [ ] Fix the playlist display's ID column: `display_playlist` uses `max_widths=[3, 6, ...]`, so
      IDs longer than 6 characters are cut to e.g. `LON...`.

## Done

- [x] Program: all required features, plus add playlist, view all songs and the data integrity check.
- [x] Full functional test run (menu options, invalid input, cancel, end of input, corrupted files).
- [x] Repo pushed: https://github.com/medy17/CSC1024_Final_Project
- [x] Report written in LaTeX (19 pages; flowcharts, testing table, challenges).
- [x] Slide deck: 16 slides, Vercel palette, Geist, silk wave backgrounds. Generator in `slides/build/`.
