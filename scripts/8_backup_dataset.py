from pathlib import Path
import os
import subprocess
import sys


PROJECT_DIR = Path(__file__).resolve().parent.parent
BACKUP_FILE = PROJECT_DIR / "restaurant_ops.dump"
TEMP_FILE = PROJECT_DIR / "restaurant_ops.dump.tmp"


def main() -> int:
    assume_yes = "--yes" in sys.argv[1:]

    if BACKUP_FILE.exists() and not assume_yes:
        print(f"백업 파일이 이미 있습니다: {BACKUP_FILE}")
        answer = input("기존 파일을 새 백업으로 바꾸려면 BACKUP을 입력하세요: ").strip()
        if answer != "BACKUP":
            print("백업을 취소했습니다.")
            return 0

    command = [
        "docker",
        "compose",
        "exec",
        "-T",
        "db",
        "pg_dump",
        "-U",
        "owner",
        "-d",
        "restaurant_ops",
        "-Fc",
    ]

    try:
        with TEMP_FILE.open("wb") as backup_file:
            result = subprocess.run(
                command,
                cwd=PROJECT_DIR,
                stdout=backup_file,
                check=False,
            )
    except FileNotFoundError:
        TEMP_FILE.unlink(missing_ok=True)
        print("docker 명령을 찾을 수 없습니다. Docker Desktop이 설치되어 실행 중인지 확인하세요.")
        return 1

    if result.returncode != 0:
        TEMP_FILE.unlink(missing_ok=True)
        print(f"백업에 실패했습니다. 종료 코드: {result.returncode}")
        return result.returncode

    os.replace(TEMP_FILE, BACKUP_FILE)
    print(f"백업 완료: {BACKUP_FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
