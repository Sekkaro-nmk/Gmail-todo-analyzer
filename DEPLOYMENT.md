# 배포 가이드

이 문서는 GitHub에 프로젝트를 배포하는 방법을 설명합니다.

## GitHub 저장소 생성

1. GitHub에 로그인
2. 새 저장소 생성 (Repository name: `gmail-todo-analyzer`)
3. 저장소를 Public 또는 Private으로 설정

## 로컬 Git 저장소 초기화

```bash
# 프로젝트 폴더로 이동
cd C:\Users\user\Desktop\gmail-todo-analyzer

# Git 저장소 초기화
git init

# 원격 저장소 추가 (GitHub 저장소 URL 사용)
git remote add origin https://github.com/YOUR_USERNAME/gmail-todo-analyzer.git
```

## 파일 커밋 및 푸시

```bash
# 모든 파일 추가
git add .

# 커밋
git commit -m "Initial commit: Gmail Todo Analyzer"

# 메인 브랜치로 푸시
git branch -M main
git push -u origin main
```

## 중요: 커밋 전 확인사항

다음 파일들은 **절대 커밋하지 마세요**:

- `.gmail_config.json` (API 키 포함)
- `*.env` 파일
- `__pycache__/` 폴더
- `venv/` 폴더

`.gitignore` 파일이 이미 이러한 파일들을 제외하도록 설정되어 있습니다.

## GitHub Actions (선택사항)

자동 배포를 원한다면 `.github/workflows/deploy.yml` 파일을 생성할 수 있습니다.

## 환경 변수 설정 (GitHub Secrets)

GitHub 저장소에서 Settings > Secrets > Actions로 이동하여 다음 시크릿을 추가:

- `GOOGLE_API_KEY`: Google Gemini API 키

## 배포 후 사용자 안내

README.md 파일에 다음 정보가 포함되어 있습니다:

- 설치 방법
- 실행 방법
- API 키 설정 방법
- 사용 방법

