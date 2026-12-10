# DVA-C03 Trainer

A study site for the **AWS Certified Developer – Associate (DVA-C03)** exam. Live at **https://sachinthagem-max.github.io/dva-trainer/**

| Page | What it does |
|---|---|
| [Home](index.html) | Day streak, daily goal, activity calendar, today's plan, readiness per domain, export/import progress |
| [Memory palace](palace.html) | 642 spaced-repetition cards in 25 rooms over 4 floors (one per domain), recall and multiple-choice modes, look-alike pairs, numbers |
| [80/20 guide](guide.html) | Decision rules, traps and numbers per domain, with RCU/WCU, Lambda concurrency, SQS backlog and Kinesis shard calculators |
| [Gap analysis](gaps.html) | What older DVA-C02 notes missed for DVA-C03 |
| [Exam mode](exam.html) | 390 practice questions: 65-question timed mocks weighted like the exam, quick 10s by domain, and a mistake deck |

Domain weights (DVA-C03): Development 30% · Security 26% · Testing and Deployment 22% · Troubleshooting and Optimization 22%.

## How it works

Plain static HTML, CSS and JavaScript, no build step. Progress is stored in your browser's `localStorage`; use **Export / Import progress** on the Home page to move it between devices.

`tools/` holds the generators: `tools/qparse.py` turns a practice-test export into `questions.json`, and `tools/deck/` builds the memory-palace cards (`build_data.py` then `render.py`).
