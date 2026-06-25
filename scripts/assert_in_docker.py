import os
import sys


def assert_running_in_docker():
    if not os.path.exists("/.dockerenv"):
        print("[ERROR] 이 스크립트는 Docker 컨테이너 내부에서만 실행해야 합니다.")
        print("[ERROR] 호스트 Ubuntu에서 직접 실행하지 마세요.")
        print("[ERROR] 실행 방법: docker exec gemma4-t17-finetune bash -lc 'cd /workspace && python <script>'")
        sys.exit(1)


def assert_workspace():
    if os.getcwd() != "/workspace":
        print("[ERROR] 현재 경로는 /workspace 여야 합니다.")
        print(f"[ERROR] 현재 경로: {os.getcwd()}")
        sys.exit(1)
