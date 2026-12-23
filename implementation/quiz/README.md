# ai_quiz

Generates a family pub quiz from the question banks in `config/`, as sheets for the quizmaster to read out: each question with its answer beneath, and a clue in between where the bank has one.

## Usage

Run from the repo root.

```bash
uv run --package ai-quiz ai-quiz-generate
```

| Option | Effect | Default |
|---|---|---|
| `--out DIR` | Output folder | `~/Documents/__ai/ai_event/quiz`, plus the theme name if one is given |
| `--theme NAME` | Use the themed banks in `config/NAME/` | the main banks in `config/` |
| `--count N` | Questions per round | all |
| `--seed S` | Shuffle each round; the same seed gives the same quiz | bank order |
| `--category NAME` | Include only this round; repeatable | all |

For example, `--count 10 --seed xmas` gives a shorter, shuffled quiz, and `--theme christmas` gives the Christmas quiz.

## Output

- `<category>.html`: one sheet per round. Open it in a browser and print.
- `quiz.html`: all selected rounds, each starting on a new page.
- `quiz.txt`: the same in plain text, to paste into an email.

A run overwrites `quiz.html` and `quiz.txt` with the selected rounds only.

## Question banks

Each `config/*.yaml` file is one round. A subfolder such as `config/christmas/` holds the rounds for a theme. A leading number sets the round order and is not part of the category name (`1_films.yaml` is `films`).

```yaml
title: "Round heading"
instructions: "How to score it."
questions:
  - question: "..."   # required
    clue: "..."       # optional; printed under the question
    answer: "..."     # required
    detail: "..."     # optional
    note: "..."       # optional
    source: "..."     # required; kept in the bank, not printed
```
