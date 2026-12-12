"""Reproduce a missed constraint and its correction with synthetic data only."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "task_record.py"


def run(directory, command, *args, data=None):
    cli = [sys.executable, str(SCRIPT), command, "--thread", "demo"]
    if command != "read":
        cli.extend(["--root", directory])
    result = subprocess.run(
        cli + list(args), cwd=directory, stdout=subprocess.PIPE, check=True,
        input=json.dumps(data).encode("utf-8") if data is not None else None,
    )
    return json.loads(result.stdout)


def demo(directory):
    print("模拟对话 ① 给 Flutter 订单列表加 CSV 导出，只导出当前页，只改客户端，先别提交。")
    print("         ② 等一下，先解释中文为什么可能乱码。")
    print("         ③ 继续。")
    print("\n只为第 ③ 句写入两版预设理解，模拟同一条消息的纠正。")
    request = {"source_kind": "verbatim", "source_request": "继续。"}
    initial = "继续给 Flutter 订单列表加 CSV 导出。"
    revised = "继续给 Flutter 订单列表加 CSV 导出。只导出当前页，只改客户端，不提交，保留列表原有行为。"
    first = run(directory, "create", "--brief", data=dict(request, task_spec=initial))
    second = run(directory, "create", "--brief", "--supersedes", first["path"],
                 "--stage", "before_remaining_work", data=dict(request, task_spec=revised))
    current = run(directory, "read", second["path"])
    prior = run(directory, "read", current["supersedes"])
    if (prior["task_spec"], current["task_spec"]) != (initial, revised):
        raise RuntimeError("Unexpected task specification after read-back")
    print("- " + prior["task_spec"])
    print("+ " + current["task_spec"])
    print()
    for args, expected in [
        (["--query", "不提交"], [second["path"]]),
        (["--query", "不提交", "--initial-only"], []),
        (["--query", "继续", "--initial-only"], [first["path"]]),
    ]:
        matches = run(directory, "list", *args)
        if [item["path"] for item in matches] != expected:
            raise RuntimeError("Unexpected search result for " + " ".join(args))
        print("{:32}  {} 条".format(" ".join(args), len(matches)))
    print("\n只搜「不提交」会错过漏掉它的初版。用「继续」定位，再看修订。")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="conversation-review-") as tmp:
        demo(tmp)
