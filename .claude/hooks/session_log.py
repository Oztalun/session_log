"""SessionEnd 훅: 대화 내용, 요약, 파일 변경사항을 session_logs/에 저장한다."""
import json
import sys
from datetime import datetime
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parents[2] / "session_logs"
EDIT_TOOLS = {"Edit", "Write", "NotebookEdit"}


def read_transcript(path):
    talk, edits, failed = [], [], set()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        role = entry.get("type")
        if role not in ("user", "assistant"):
            continue
        if entry.get("isMeta") or entry.get("isSidechain") or entry.get("isCompactSummary"):
            continue
        content = entry["message"]["content"]
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        for block in content:
            if block["type"] == "text":
                text = block["text"].strip()
                # "<"로 시작하는 사용자 메시지는 시스템이 넣은 태그라서 뺀다.
                if text and not (role == "user" and text.startswith("<")):
                    talk.append((role, text))
            elif block["type"] == "tool_use" and block["name"] in EDIT_TOOLS:
                edits.append((block["id"], block["name"], block["input"]))
            elif block["type"] == "tool_result" and block.get("is_error"):
                failed.add(block["tool_use_id"])
    # 실패하거나 거절된 수정은 실제 변경이 아니므로 제외한다.
    return talk, [(name, args) for i, name, args in edits if i not in failed]


def file_of(args):
    return args.get("file_path") or args.get("notebook_path")


def change_block(name, args):
    path = file_of(args)
    head = f"### {name}: {path}"
    if ".env" in Path(path).name:
        return f"{head}\n\n(API 키 보호를 위해 내용 생략)"
    if name == "Edit":
        diff = [f"- {x}" for x in args["old_string"].splitlines()]
        diff += [f"+ {x}" for x in args["new_string"].splitlines()]
        body = "\n".join(diff)
    else:
        body = args.get("content") or args.get("new_source", "")
    return f"{head}\n\n~~~~\n{body}\n~~~~"


def build_log(talk, edits, reason):
    requests = [f"- {text.splitlines()[0][:100]}" for role, text in talk if role == "user"]
    files = [f"- {p}" for p in dict.fromkeys(file_of(args) for _, args in edits)]
    answers = [text for role, text in talk if role == "assistant"]
    names = {"user": "사용자", "assistant": "Claude"}
    parts = [
        f"# 세션 기록 {datetime.now():%Y-%m-%d %H:%M} (종료 사유: {reason})",
        "## 요약",
        "### 요청",
        "\n".join(requests),
        "### 변경한 파일",
        "\n".join(files) or "없음",
        "### 마지막 답변",
        answers[-1] if answers else "없음",
        "## 파일 변경사항",
        "\n\n".join(change_block(*e) for e in edits) or "없음",
        "## 대화 내용",
        "\n\n".join(f"**{names[role]}**: {text}" for role, text in talk),
    ]
    return "\n\n".join(parts) + "\n"


def main():
    data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    talk, edits = read_transcript(data["transcript_path"])
    if not talk:
        return
    LOG_DIR.mkdir(exist_ok=True)
    # 대화에 비밀 값이 섞일 수 있으므로 기록 폴더 전체를 git에서 제외한다.
    (LOG_DIR / ".gitignore").write_text("*\n", encoding="utf-8")
    name = f"{datetime.now():%Y-%m-%d_%H%M%S}_{data['session_id'][:8]}.md"
    (LOG_DIR / name).write_text(build_log(talk, edits, data.get("reason", "")), encoding="utf-8")


if __name__ == "__main__":
    main()
