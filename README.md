# 전기공사 미니 ERP (Flask)

개인 전기공사업자를 위한 간단한 웹 프로그램입니다.

## 주요 기능
- 로그인 (단일 비밀번호)
- 프로젝트 관리 (고객/주소/유형/상태/견적/입금/마감일/메모)
- 자재 관리 (프로젝트 연결, 수량/단가 → 자동 합계)
- 대시보드 KPI (프로젝트 수, 총 견적, 입금, 자재 총액)

## 설치
1) Python 3.10+ 설치
2) 압축 해제 후 폴더로 이동:
```bash
cd electricerp
```
3) 가상환경(선택) & 라이브러리 설치:
```bash
python -m venv .venv
# Windows PowerShell
. .venv/Scripts/Activate.ps1
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```
4) 환경설정
`.env.example`을 복사해 `.env`로 저장하고 값을 수정하세요.
- `FLASK_SECRET`: 임의의 긴 문자열
- `APP_PASSWORD`: 로그인 비밀번호

5) 실행
```bash
# 최초 DB 생성 (선택, 첫 실행 시 자동 생성됨)
flask --app app.py init-db

# 앱 실행
flask --app app.py run
# 또는
python app.py
```
기본 포트: http://localhost:5000

## 배포 팁
- Windows: `python app.py`로 로컬에서 사용
- 외부접속: 포트포워딩 또는 클라우드(VPS)에서 `gunicorn`/`waitress`로 서비스
- 백업: `electricerp.db` 파일을 주기적으로 복사

## 커스터마이즈 아이디어
- 사진 업로드(현장 전/후)
- 작업 체크리스트 (접지/절연저항/안전기기 등)
- 입금 스케줄/미수 알림
- PDF 견적/거래명세서 출력
