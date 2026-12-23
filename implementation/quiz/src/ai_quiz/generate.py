"""Generate printable and emailable quizmaster sheets from the YAML question banks."""
import argparse
import random
import re
import sys
from html import escape
from pathlib import Path

import yaml

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"
DEFAULT_OUT = "~/Documents/__ai/ai_event/quiz"
REQUIRED = ("question", "answer", "source")

CSS = """
body { font-family: Arial, Helvetica, sans-serif; font-size: 18pt; line-height: 1.35;
       max-width: 46rem; margin: 0 auto; padding: 1rem; color: #000; background: #fff; }
h2 { font-size: 24pt; margin-bottom: 0.2em; break-after: avoid; }
.instructions { font-style: italic; margin-top: 0; break-after: avoid; }
.q { break-inside: avoid; margin: 0 0 1em; }
.q p { margin: 0; }
.answer { font-weight: bold; }
.extra { font-size: 15pt; }
.clue { font-style: italic; }
section + section { break-before: page; }
@media print { body { max-width: none; padding: 0; } }
"""


class QuizError(Exception):
    """A bank or option problem to report to the user."""


def _blank(value: object) -> bool:
    return value is None or not str(value).strip()


def load_bank(path: Path) -> dict:
    """Read one bank and check that everything the sheets need is present."""
    try:
        bank = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise QuizError(f"{path.name}: not valid YAML: {exc}") from exc
    if not isinstance(bank, dict):
        raise QuizError(f"{path.name}: expected title, instructions and questions")
    for field in ("title", "instructions", "questions"):
        if _blank(bank.get(field)) or not bank[field]:
            raise QuizError(f"{path.name}: missing '{field}'")
    if not isinstance(bank["questions"], list):
        raise QuizError(f"{path.name}: 'questions' must be a list")
    for number, entry in enumerate(bank["questions"], 1):
        if not isinstance(entry, dict):
            raise QuizError(f"{path.name}: entry {number} is not a set of fields")
        for field in REQUIRED:
            if _blank(entry.get(field)):
                raise QuizError(f"{path.name}: entry {number} is missing '{field}'")
    return bank


def find_banks(config_dir: Path) -> dict[str, Path]:
    """Map category name to bank file, in filename order (a leading number sets the order)."""
    banks = {re.sub(r"^\d+_", "", p.stem): p for p in sorted(config_dir.glob("*.yaml"))}
    if not banks:
        raise QuizError(f"no question banks found in {config_dir}")
    return banks


def select(banks: dict[str, dict], count: int | None, seed: str | None) -> dict[str, dict]:
    """Shuffle each round when seeded, then keep the first `count` questions."""
    rounds = {}
    for category, bank in banks.items():
        questions = list(bank["questions"])
        if seed is not None:
            random.Random(f"{seed}:{category}").shuffle(questions)
        rounds[category] = {**bank, "questions": questions[:count]}
    return rounds


def _extras(entry: dict) -> list[str]:
    lines = []
    if not _blank(entry.get("detail")):
        lines.append(str(entry["detail"]))
    if not _blank(entry.get("note")):
        lines.append(f"Note: {entry['note']}")
    return lines


def _html_round(bank: dict) -> str:
    parts = [
        "<section>",
        f"<h2>{escape(str(bank['title']))}</h2>",
        f'<p class="instructions">{escape(str(bank["instructions"]))}</p>',
    ]
    for number, entry in enumerate(bank["questions"], 1):
        parts.append('<div class="q">')
        parts.append(f"<p>{number}. {escape(str(entry['question']))}</p>")
        if not _blank(entry.get("clue")):
            parts.append(f'<p class="clue">Clue: {escape(str(entry["clue"]))}</p>')
        parts.append(f'<p class="answer">Answer: {escape(str(entry["answer"]))}</p>')
        parts.extend(f'<p class="extra">{escape(line)}</p>' for line in _extras(entry))
        parts.append("</div>")
    parts.append("</section>")
    return "\n".join(parts)


def render_html(title: str, rounds: list[dict]) -> str:
    body = "\n".join(_html_round(bank) for bank in rounds)
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{escape(title)}</title>\n<style>{CSS}</style>\n</head>\n"
        f"<body>\n{body}\n</body>\n</html>\n"
    )


def render_text(rounds: list[dict]) -> str:
    blocks = []
    for bank in rounds:
        blocks.append(f"== {bank['title']} ==\n{bank['instructions']}")
        for number, entry in enumerate(bank["questions"], 1):
            lines = [f"{number}. {entry['question']}"]
            if not _blank(entry.get("clue")):
                lines.append(f"   Clue: {entry['clue']}")
            lines.append(f"   Answer: {entry['answer']}")
            lines.extend(f"   {line}" for line in _extras(entry))
            blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"


def generate(
    out: Path,
    categories: list[str] | None = None,
    count: int | None = None,
    seed: str | None = None,
    theme: str | None = None,
) -> dict[Path, int]:
    """Write the sheets and return each file written with its question count."""
    if count is not None and count < 1:
        raise QuizError("--count must be 1 or more")
    paths = find_banks(CONFIG_DIR / theme if theme else CONFIG_DIR)
    unknown = [name for name in categories or [] if name not in paths]
    if unknown:
        raise QuizError(
            f"unknown category: {', '.join(unknown)}. Available: {', '.join(paths)}"
        )
    # Load every selected bank before writing, so a bad entry leaves no partial output.
    banks = {
        name: load_bank(path)
        for name, path in paths.items()
        if not categories or name in categories
    }
    rounds = select(banks, count, seed)

    everything = list(rounds.values())
    total = sum(len(bank["questions"]) for bank in everything)
    sheets = {
        f"{name}.html": (render_html(str(bank["title"]), [bank]), len(bank["questions"]))
        for name, bank in rounds.items()
    }
    sheets["quiz.html"] = (render_html("Quiz", everything), total)
    sheets["quiz.txt"] = (render_text(everything), total)

    out.mkdir(parents=True, exist_ok=True)
    written = {}
    for filename, (content, questions) in sheets.items():
        (out / filename).write_text(content, encoding="utf-8")
        written[out / filename] = questions
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate quizmaster sheets for a pub quiz")
    parser.add_argument(
        "--out", help=f"Output folder (default: {DEFAULT_OUT}, or its THEME subfolder)"
    )
    parser.add_argument("--theme", help="Use the question banks in this subfolder of config")
    parser.add_argument("--count", type=int, help="Questions per round (default: all)")
    parser.add_argument("--seed", help="Shuffle the questions; the same seed gives the same quiz")
    parser.add_argument(
        "--category", action="append", help="Round to include; repeatable (default: all)"
    )
    args = parser.parse_args()
    out = Path(args.out or Path(DEFAULT_OUT, args.theme or "")).expanduser()
    try:
        written = generate(out, args.category, args.count, args.seed, args.theme)
    except (QuizError, OSError) as exc:
        sys.exit(f"Error: {exc}")
    for path, questions in written.items():
        print(f"{path}  ({questions} questions)")


if __name__ == "__main__":
    main()
