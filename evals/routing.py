"""Export a blind prompt list or score one or more independent 0/1 predictions."""

import argparse
import json
from pathlib import Path


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "answers", nargs="*", help="每轮一个连续 0/1 字符串，与题号顺序一致"
    )
    ns = cli.parse_args()
    cases = json.loads(
        Path(__file__).with_name("routing.json").read_text(encoding="utf8")
    )
    if not ns.answers:
        print(
            json.dumps(
                [dict(id=c["id"], prompt=c["prompt"]) for c in cases],
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    for i, answer in enumerate(ns.answers, 1):
        if len(answer) != len(cases) or set(answer) - {"0", "1"}:
            cli.error(f"第 {i} 轮应有 {len(cases)} 个二进制位")
        fp, fn = [], []
        for item, pred in zip(cases, answer):
            if (pred == "1") != item["should_trigger"]:
                (fp if pred == "1" else fn).append(item["id"])
        print(
            json.dumps(
                dict(
                    trial=i,
                    correct=len(cases) - len(fp) - len(fn),
                    total=len(cases),
                    false_positive=fp,
                    false_negative=fn,
                )
            )
        )


if __name__ == "__main__":
    main()
