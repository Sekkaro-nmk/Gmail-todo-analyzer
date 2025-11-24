# Gmail Todo Analyzer

Gmail 이메일을 분석하여 할 일을 추출하고 우선순위를 책정하는 Streamlit 애플리케이션입니다.

## 주요 기능

- 📧 Gmail IMAP을 통한 이메일 자동 수집
- 🤖 Google Gemini AI를 활용한 할 일 자동 추출
- 📊 우선순위별 할 일 분류 및 통계
- 📥 JSON/CSV 형식으로 결과 다운로드
- 📨 HTML 형식의 분석 보고서 이메일 발송

## 설치 방법

### 1. 저장소 클론

```bash
git clone <repository-url>
cd gmail-todo-analyzer
```

### 2. 가상 환경 생성 (권장)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. 의존성 설치

```bash
pip install -r requirements.txt
```

## 실행 방법

### 환경 변수 설정

Google Gemini API 키를 환경 변수로 설정하세요:

```bash
# Windows (PowerShell)
$env:GOOGLE_API_KEY="your-api-key-here"

# Windows (CMD)
set GOOGLE_API_KEY=your-api-key-here

# macOS/Linux
export GOOGLE_API_KEY="your-api-key-here"
```

또는 `~/.gmail_config.json` 파일을 생성하여 설정할 수 있습니다:

```json
{
  "google_api_key": "your-api-key-here"
}
```

### 애플리케이션 실행

```bash
streamlit run gmail_todo_analyzer.py
```

브라우저에서 자동으로 열리며, 기본 주소는 `http://localhost:8501`입니다.

## 사용 방법

1. **Gmail 앱 비밀번호 생성**
   - https://myaccount.google.com/apppasswords 접속
   - "Mail"과 "Windows 컴퓨터" (또는 사용 중인 기기) 선택
   - 생성된 16자리 비밀번호 복사

2. **계정 정보 입력**
   - Gmail 주소 입력
   - 앱 비밀번호 입력
   - 분석 기간 선택 (기본 7일)

3. **이메일 분석 시작**
   - "이메일 분석 시작" 버튼 클릭
   - Google Gemini가 자동으로 할 일 추출

4. **결과 확인 및 다운로드**
   - 우선순위별 할 일 확인
   - JSON 또는 CSV로 다운로드
   - 이메일로 분석 보고서 발송

## 필요한 API 키

### Google Gemini API

1. https://makersuite.google.com/app/apikey 접속
2. API 키 생성
3. 환경 변수 `GOOGLE_API_KEY`에 설정하거나 `~/.gmail_config.json` 파일에 저장

## 시스템 요구사항

- Python 3.8 이상
- Gmail 계정 (2단계 인증 활성화 필요)
- Google Gemini API 키

## 의존성

- `streamlit`: 웹 애플리케이션 프레임워크
- `pandas`: 데이터 처리 및 분석
- `google-generativeai`: Google Gemini API 클라이언트

## 보안 주의사항

- **앱 비밀번호 사용**: 일반 Gmail 비밀번호가 아닌 앱 비밀번호를 사용해야 합니다.
- **API 키 보호**: API 키는 환경 변수나 설정 파일에 저장하고, Git에 커밋하지 마세요.
- **비밀번호 저장**: 비밀번호는 서버에 저장되지 않으며, 분석 중에만 메모리에 보관됩니다.

## 문제 해결

### 이메일 발송 실패

1. **앱 비밀번호 확인**: 16자리 앱 비밀번호가 정확한지 확인
2. **2단계 인증**: Gmail 2단계 인증이 활성화되어 있는지 확인
3. **네트워크**: 방화벽이나 VPN 설정 확인

### API 키 오류

1. 환경 변수 `GOOGLE_API_KEY`가 올바르게 설정되었는지 확인
2. API 키가 유효한지 확인
3. `~/.gmail_config.json` 파일 형식이 올바른지 확인

## 라이선스

이 프로젝트는 개인 사용 목적으로 제공됩니다.

## 기여

이슈 및 풀 리퀘스트를 환영합니다!

