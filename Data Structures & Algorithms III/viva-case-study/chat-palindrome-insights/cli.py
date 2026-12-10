"""Find the longest palindrome in a message, or get insights over a chat file (one message per line).

    python3.12 cli.py "Was it a car or a cat I saw?"
    python3.12 cli.py --rule exact "Was it a car or a cat I saw?"
    python3.12 cli.py --file data/sample_chat.txt
    python3.12 cli.py --json "Madam, I'm Adam"
"""
import argparse
import json
import sys
from pathlib import Path

from palindrome import RULES, analyse, chat_insights


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text", nargs="?", help="the message (omit to read stdin)")
    ap.add_argument("--rule", choices=RULES, default="letters",
                    help="letters (default): only letters and digits count, case ignored; exact: every character counts")
    ap.add_argument("--file", help="a chat file, one message per line: prints chat insights")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    a = ap.parse_args()

    if a.file:
        messages = [line for line in Path(a.file).read_text(encoding="utf-8").splitlines() if line.strip()]
        out = chat_insights(messages, a.rule)
        if a.json:
            print(json.dumps(out, ensure_ascii=False, indent=2))
            return
        print(f"{out['with_palindrome']} of {out['messages']} messages hold a palindrome of "
              f"{out['min_letters']}+ letters (rule: {out['rule']})")
        for r in out["top"]:
            print(f"  {r['letters']:>3} letters  [{r['start']}, {r['end']}]  {r['palindrome']!r}  in  {r['message']!r}")
        return

    text = a.text if a.text is not None else sys.stdin.read().rstrip("\n")
    r = analyse(text, a.rule)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    elif r["start"] < 0:
        print(f"no palindrome: the message has no {'characters' if a.rule == 'exact' else 'letters or digits'}")
    else:
        print(f"longest palindrome: {r['palindrome']!r}")
        print(f"start {r['start']}, end {r['end']} (inclusive), {r['letters']} compared characters, rule: {r['rule']}")


if __name__ == "__main__":
    main()
