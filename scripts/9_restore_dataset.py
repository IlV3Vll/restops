from pathlib import Path
import subprocess
import sys


PROJECT_DIR = Path(__file__).resolve().parent.parent
DUMP_FILE = PROJECT_DIR / "restaurant_ops.dump"


def main() -> int:
    if not DUMP_FILE.is_file():
        print(f"백업 파일을 찾을 수 없습니다: {DUMP_FILE}")
        print("restaurant_ops.dump를 프로젝트 폴더에 복사한 뒤 다시 실행하세요.")
        return 1

    print("주의: 복원 과정에서 대상 DB의 기존 테이블과 데이터가 교체될 수 있습니다.")
    print(f"대상 DB: restaurant_ops (Docker 서비스 db)\n백업 파일: {DUMP_FILE}")
    if "--yes" not in sys.argv[1:]:
        answer = input("계속하려면 RESTORE를 입력하세요: ").strip()
        if answer != "RESTORE":
            print("복원을 취소했습니다.")
            return 0

    command = [
        "docker",
        "compose",
        "exec",
        "-T",
        "db",
        "pg_restore",
        "-U",
        "owner",
        "-d",
        "restaurant_ops",
        "--clean",
        "--if-exists",
        "--no-owner",
        "--no-privileges",
    ]

    try:
        with DUMP_FILE.open("rb") as dump_file:
            result = subprocess.run(
                command,
                cwd=PROJECT_DIR,
                stdin=dump_file,
                check=False,
            )
    except FileNotFoundError:
        print("docker 명령을 찾을 수 없습니다. Docker Desktop이 설치되어 실행 중인지 확인하세요.")
        return 1

    if result.returncode != 0:
        print(f"복원에 실패했습니다. 종료 코드: {result.returncode}")
        return result.returncode

    print("복원 완료")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
