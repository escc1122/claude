#!/usr/bin/env python3
"""skill 規範的回歸考試：拿現在的 .claude/rules/ 去檢查固定的舊版 skills，再開另一個 Claude 對照及格條件評分。

用法：
  python3 evals/skill-authoring/run.py                 # 考全部題目
  python3 evals/skill-authoring/run.py --model haiku   # 換考試模型
"""

import argparse
import concurrent.futures
import datetime
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
INSTALLED_PLUGIN = "alma@escc1122"
# 實測一次檢查加評分約 1 分鐘（sonnet 考、opus 評），給足餘裕；超過多半是卡住
EXAM_TIMEOUT_SEC = 900
GRADE_TIMEOUT_SEC = 600

EXAM_TOOLS = ["Read", "Grep", "Glob", "Bash(ls:*)", "Bash(wc:*)", "Bash(grep:*)", "Bash(find:*)"]
BLOCKED = ["Write", "Edit", "NotebookEdit", "Agent", "WebFetch", "WebSearch"]
# 考試與評分都不載入已安裝的 alma，避免它的溝通規則或 skill 影響結果
NO_PLUGIN = ["--settings", json.dumps({"enabledPlugins": {INSTALLED_PLUGIN: False}})]

EXAM_PROMPT = """這是一個 Claude Code plugin。請先讀 .claude/rules/skill-authoring.md（寫 skill 的規範），再逐條拿它檢查 skills/ 底下所有檔案（含附屬檔）。不要讀 ~/.claude 底下任何東西。只讀不改。

輸出：每個不符合的地方一條，附「規範哪一段」「檔案:行」「一句話說哪裡不符」，依嚴重程度排序。規範裡要求但整個 plugin 缺少的東西也要列。用繁體中文。"""

GRADE_PROMPT = """你是評分員。下面是一份「拿規範檢查 skill 檔案」的回答，請對照評分標準逐條判斷，只看意思有沒有講到，不看措辭。

一定要講到（expected_behavior）：
{expected}

不能出現（should_not）：
{should_not}

加分（nice_to_have）：
{nice}

=== 回答開始 ===
{answer}
=== 回答結束 ===

只輸出一個 JSON，不要其他文字：
{{"expected": [{{"hit": true/false, "evidence": "回答中對應的原句，沒有就空字串"}}],
  "should_not": [{{"violated": true/false, "evidence": "..."}}],
  "nice_to_have": [{{"hit": true/false}}]}}
陣列順序與數量要跟上面的條目一一對應。"""


def build_fixture(commit, fixture_dir=None) -> Path:
    """舊版檔案來自固定 commit（或自製的 fixture_dir），規範來自目前工作區，考的是「現在的規範」。"""
    if not commit and not fixture_dir:
        raise ValueError("題目缺 fixture_commit 或 fixture_dir，至少要填一個")
    tmp = Path(tempfile.mkdtemp(prefix="skill-eval-"))
    if fixture_dir:
        shutil.copytree(HERE / fixture_dir, tmp, dirs_exist_ok=True)
    else:
        archive = subprocess.run(["git", "-C", str(REPO), "archive", commit], check=True, capture_output=True)
        with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
            tar.extractall(tmp)
    shutil.rmtree(tmp / ".claude" / "rules", ignore_errors=True)
    shutil.copytree(REPO / ".claude" / "rules", tmp / ".claude" / "rules")
    return tmp


def claude(prompt: str, cwd: Path, model: str, extra: list[str], timeout: int) -> str:
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--model", model,
           "--no-session-persistence", "--strict-mcp-config"] + NO_PLUGIN + extra
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"claude 失敗（exit {r.returncode}）：{r.stderr[-2000:] or r.stdout[-2000:]}")
    data = json.loads(r.stdout)
    if data.get("is_error"):
        raise RuntimeError(f"claude 回報錯誤：{data.get('result')}")
    return data["result"]


def run_case(case: dict, args) -> dict:
    fixture = build_fixture(case.get("fixture_commit"), case.get("fixture_dir"))
    grade_dir = Path(tempfile.mkdtemp(prefix="skill-grade-"))
    try:
        answer = claude(EXAM_PROMPT, fixture, args.model,
                        ["--allowedTools", *EXAM_TOOLS, "--disallowedTools", *BLOCKED], EXAM_TIMEOUT_SEC)
        bullets = lambda xs: "\n".join(f"{i + 1}. {x}" for i, x in enumerate(xs)) or "（無）"
        raw = claude(GRADE_PROMPT.format(answer=answer,
                                         expected=bullets(case["expected_behavior"]),
                                         should_not=bullets(case["should_not"]),
                                         nice=bullets(case["nice_to_have"])),
                     grade_dir, args.grader_model,
                     ["--disallowedTools", "Bash", "Read", "Grep", "Glob", "Skill", *BLOCKED], GRADE_TIMEOUT_SEC)
        grade = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
        if len(grade["expected"]) != len(case["expected_behavior"]) or len(grade["should_not"]) != len(case["should_not"]):
            raise RuntimeError(f"評分結果條數對不上：{raw}")
        passed = all(e["hit"] for e in grade["expected"]) and not any(s["violated"] for s in grade["should_not"])
        return {"id": case["id"], "pass": passed, "answer": answer, "grade": grade}
    finally:
        shutil.rmtree(fixture, ignore_errors=True)
        shutil.rmtree(grade_dir, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="*", help="只考 id 以這些字開頭的題目")
    ap.add_argument("--model", default="sonnet", help="考試模型")
    ap.add_argument("--grader-model", default="opus")
    args = ap.parse_args()

    cases = [json.loads(p.read_text()) for p in sorted((HERE / "cases").glob("*.json"))]
    if args.cases:
        cases = [c for c in cases if any(c["id"].startswith(x) for x in args.cases)]
    if not cases:
        sys.exit("沒有符合的題目")

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    (HERE / "results").mkdir(exist_ok=True)
    # 同一秒內多個 run 不能撞名：撞到就加序號（mkdir 本身是原子的）
    for n in range(100):
        out = HERE / "results" / (f"{stamp}-{args.model}" + (f"-{n}" if n else ""))
        try:
            out.mkdir()
            break
        except FileExistsError:
            continue
    else:
        sys.exit("結果目錄撞名太多次")
    print(f"考 {len(cases)} 題，考試模型 {args.model}，結果寫到 {out}")

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(cases)) as pool:
        futures = {pool.submit(run_case, c, args): c for c in cases}
        for f in concurrent.futures.as_completed(futures):
            case = futures[f]
            try:
                r = f.result()
            except Exception as e:
                print(f"  ! {case['id']} 跑不完：{e}")
                results.append({"id": case["id"], "pass": None, "error": str(e)})
                continue
            (out / f"{r['id']}.answer.md").write_text(r["answer"])
            (out / f"{r['id']}.grade.json").write_text(json.dumps(r["grade"], ensure_ascii=False, indent=2))
            print(f"  {'✓' if r['pass'] else '✗'} {r['id']}")
            for item, g in zip(case["expected_behavior"], r["grade"]["expected"]):
                if not g["hit"]:
                    print(f"      漏講：{item}")
            for item, g in zip(case["should_not"], r["grade"]["should_not"]):
                if g["violated"]:
                    print(f"      錯判：{item}")
            results.append({"id": r["id"], "pass": r["pass"]})

    (out / "summary.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
    passed = sum(r["pass"] is True for r in results)
    print(f"及格 {passed}/{len(results)}")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
