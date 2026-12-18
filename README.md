# session_log

Claude Code 세션이 끝날 때 대화 내용, 요약, 파일 변경사항을 `session_logs/`에 마크다운으로 저장하는 `SessionEnd` 훅입니다. 코드는 [session_log.py](.claude/hooks/session_log.py)에 있습니다.

## 요구 사항

- Claude Code
- `python` 명령으로 실행되는 Python 3 (표준 라이브러리만 사용)

## 설치

1. `session_log.py`를 프로젝트의 `.claude/hooks/` 폴더에 복사합니다.
2. 프로젝트의 `.claude/settings.json`에 아래 설정을 추가합니다. 파일이 이미 있으면 덮어쓰지 말고 `hooks` 항목만 합칩니다.

```json
{
  "hooks": {
    "SessionEnd": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python \"$CLAUDE_PROJECT_DIR/.claude/hooks/session_log.py\"",
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

macOS / Linux에 `python` 명령이 없으면 `python3`로 바꿉니다.

## 저장 결과

파일은 `<프로젝트>/session_logs/YYYY-MM-DD_HHMMSS_<세션 ID 앞 8자리>.md`로 저장됩니다.

| 항목 | 내용 |
| --- | --- |
| 요약 | 요청(각 메시지의 첫 줄, 100자까지), 변경한 파일, 마지막 답변 |
| 파일 변경사항 | `Edit`는 이전/이후 줄, `Write`와 `NotebookEdit`는 작성한 내용 |
| 대화 내용 | 사용자와 Claude의 텍스트 메시지 전체 |

## 동작 방식

- 대화가 없는 세션은 저장하지 않습니다.
- 실패하거나 거절된 수정은 변경사항에서 제외합니다.
- 시스템이 넣은 메시지와 서브에이전트 대화는 제외합니다. `<`로 시작하는 사용자 메시지도 제외됩니다.
- `Bash` 등 명령어로 바꾼 파일은 변경사항에 기록되지 않습니다.

## 주의: 비밀 값

- 파일 이름에 `.env`가 들어간 파일은 **변경 내용만** 생략합니다.
- 대화에 적은 API 키나 다른 파일에 쓴 키는 가려지지 않고 그대로 저장됩니다.
- `session_logs/` 안에 `.gitignore`(`*`)를 만들어 기록이 git에 올라가지 않게 합니다. 기록 파일을 직접 공유할 때는 먼저 내용을 확인하세요.
