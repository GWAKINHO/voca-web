# tests 패키지: unittest 테스트 (아키텍처 §10)
# 테스트 중에는 개발용 data/voca.db 를 건드리지 않도록 임시 DB 경로를 먼저 지정한다.
# config 와 app 은 import 시점에 DB_PATH 를 읽으므로, 이 파일이 가장 먼저 실행되어야 한다.

import atexit
import os
import shutil
import tempfile

_TEST_DIR = tempfile.mkdtemp(prefix="smartvoca-tests-")
os.environ["DB_PATH"] = os.path.join(_TEST_DIR, "test.db")
atexit.register(shutil.rmtree, _TEST_DIR, ignore_errors=True)
