#!/usr/bin/env python3
"""
Gmail Todo Analyzer - Streamlit Application
Gmail의 이메일을 분석하여 할 일을 추출하고 우선순위를 책정합니다.
"""

import streamlit as st
import imaplib
import email
from email.header import decode_header
from datetime import datetime, timedelta
import os
import json
from pathlib import Path
from collections import Counter
import re
import pandas as pd
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Google Gemini API import
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

# Page configuration
st.set_page_config(
    page_title="Gmail Todo Analyzer",
    page_icon="📧",
    layout="wide"
)

st.title("Gmail Todo Analyzer")
st.markdown("Gmail 이메일을 분석하여 할 일을 추출하고 우선순위를 책정합니다")

# Initialize session state
if 'analysis_complete' not in st.session_state:
    st.session_state.analysis_complete = False
    st.session_state.email_address = None
    st.session_state.password = None
    st.session_state.emails = []
    st.session_state.sorted_todos = []
    st.session_state.days_back = 7
    st.session_state.analyzer = None

# 설정 파일 경로
CONFIG_FILE = Path(os.path.expanduser("~/.gmail_config.json"))

def load_api_key():
    """저장된 API 키 로드"""
    api_key = os.getenv("GOOGLE_API_KEY")
    if api_key:
        return api_key

    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, 'r') as f:
                config = json.load(f)
                if 'google_api_key' in config:
                    return config['google_api_key']
        except:
            pass

    return None

# Check API key
api_key = load_api_key()

if not api_key:
    st.warning("⚠️ GOOGLE_API_KEY가 설정되지 않았습니다.")
    st.info("환경 변수 설정 방법:\n1. GOOGLE_API_KEY 환경 변수 설정\n2. 또는 ~/.gmail_config.json 파일에 google_api_key 추가")
    st.stop()

# Initialize Google Gemini client
genai.configure(api_key=api_key)


class GmailAnalyzer:
    """Gmail 분석기"""

    def __init__(self, email_address, password):
        self.email_address = email_address
        self.password = password
        self.imap = None
        self.emails = []

    def connect(self):
        """Gmail IMAP 연결"""
        try:
            self.imap = imaplib.IMAP4_SSL("imap.gmail.com")
            self.imap.login(self.email_address, self.password)
            return True
        except Exception as e:
            return f"연결 실패: {str(e)}"

    def get_recent_emails(self, days=7):
        """최근 N일간의 이메일 가져오기"""
        try:
            self.imap.select("INBOX")

            # 최근 7일 기준 날짜
            since_date = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")

            # 이메일 검색
            status, messages = self.imap.search(None, f'SINCE {since_date}')

            if status != 'OK':
                return []

            email_ids = messages[0].split()

            for email_id in email_ids[-50:]:  # 최근 50개만
                try:
                    status, msg_data = self.imap.fetch(email_id, "(RFC822)")
                    if status == 'OK':
                        msg = email.message_from_bytes(msg_data[0][1])
                        email_info = self._parse_email(msg)
                        if email_info:
                            self.emails.append(email_info)
                except:
                    continue

            return self.emails

        except Exception as e:
            return f"이메일 가져오기 실패: {str(e)}"

    def _parse_email(self, msg):
        """이메일 파싱"""
        try:
            subject = self._decode_header(msg.get("Subject", "No Subject"))
            from_addr = msg.get("From", "Unknown")
            date_str = msg.get("Date", "Unknown")

            # 본문 추출
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        try:
                            body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                            break
                        except:
                            continue
            else:
                try:
                    body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                except:
                    body = msg.get_payload()

            return {
                "subject": subject,
                "from": from_addr,
                "date": date_str,
                "body": body[:500]  # 처음 500자만
            }
        except:
            return None

    def _decode_header(self, header):
        """헤더 디코드"""
        if not header:
            return "No Subject"

        decoded_parts = decode_header(header)
        decoded_str = ""

        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                try:
                    decoded_str += part.decode(encoding or 'utf-8', errors='ignore')
                except:
                    decoded_str += part.decode('utf-8', errors='ignore')
            else:
                decoded_str += str(part)

        return decoded_str

    def close(self):
        """연결 종료"""
        if self.imap:
            self.imap.close()
            self.imap.logout()


def generate_html_email(todos, email_count, analysis_days):
    """HTML 형식의 이메일 본문 생성"""

    # 우선순위별 분류
    high_priority = [t for t in todos if t.get("priority") == "높음"]
    medium_priority = [t for t in todos if t.get("priority") == "중간"]
    low_priority = [t for t in todos if t.get("priority") == "낮음"]

    # 통계 계산
    total_time = sum(t.get("estimated_time", 0) for t in todos)

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background-color: #f5f5f5;
                margin: 0;
                padding: 20px;
            }}
            .container {{
                max-width: 900px;
                margin: 0 auto;
                background-color: white;
                border-radius: 10px;
                padding: 40px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }}
            .header {{
                border-bottom: 3px solid #4CAF50;
                padding-bottom: 20px;
                margin-bottom: 30px;
            }}
            .header h1 {{
                color: #2c3e50;
                margin: 0 0 10px 0;
                font-size: 28px;
            }}
            .header p {{
                color: #7f8c8d;
                margin: 5px 0;
            }}
            .stats {{
                display: grid;
                grid-template-columns: 1fr 1fr 1fr;
                gap: 20px;
                margin-bottom: 30px;
            }}
            .stat-box {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 20px;
                border-radius: 8px;
                text-align: center;
            }}
            .stat-box h3 {{
                margin: 0 0 10px 0;
                font-size: 14px;
                opacity: 0.9;
            }}
            .stat-box .number {{
                font-size: 32px;
                font-weight: bold;
            }}
            .priority-section {{
                margin-bottom: 30px;
            }}
            .priority-section h2 {{
                display: flex;
                align-items: center;
                margin: 0 0 15px 0;
                font-size: 20px;
                color: #2c3e50;
            }}
            .priority-high {{ color: #e74c3c; }}
            .priority-medium {{ color: #f39c12; }}
            .priority-low {{ color: #27ae60; }}
            .task-table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 20px;
            }}
            .task-table th {{
                background-color: #34495e;
                color: white;
                padding: 12px;
                text-align: left;
                font-weight: bold;
                border: none;
            }}
            .task-table td {{
                padding: 12px;
                border-bottom: 1px solid #ecf0f1;
            }}
            .task-table tr:hover {{
                background-color: #f8f9fa;
            }}
            .priority-badge {{
                display: inline-block;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 12px;
                font-weight: bold;
            }}
            .badge-high {{ background-color: #e74c3c; color: white; }}
            .badge-medium {{ background-color: #f39c12; color: white; }}
            .badge-low {{ background-color: #27ae60; color: white; }}
            .urgent {{
                color: #e74c3c;
                font-weight: bold;
            }}
            .footer {{
                margin-top: 30px;
                padding-top: 20px;
                border-top: 1px solid #ecf0f1;
                text-align: center;
                color: #7f8c8d;
                font-size: 12px;
            }}
            .no-tasks {{
                text-align: center;
                padding: 20px;
                color: #7f8c8d;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>📋 일일 할 일 분석 보고서</h1>
                <p>분석일시: {datetime.now().strftime('%Y년 %m월 %d일 %H:%M:%S')}</p>
                <p>분석 기간: 최근 {analysis_days}일 ({email_count}개 이메일 분석)</p>
            </div>

            <div class="stats">
                <div class="stat-box">
                    <h3>총 할 일</h3>
                    <div class="number">{len(todos)}</div>
                </div>
                <div class="stat-box">
                    <h3>예상 소요 시간</h3>
                    <div class="number">{total_time//60}h {total_time%60}m</div>
                </div>
                <div class="stat-box">
                    <h3>높은 우선순위</h3>
                    <div class="number">{len(high_priority)}</div>
                </div>
            </div>
    """

    # 높은 우선순위 할 일
    if high_priority:
        html_content += """
            <div class="priority-section">
                <h2 class="priority-high">🔴 높은 우선순위 할 일</h2>
                <table class="task-table">
                    <thead>
                        <tr>
                            <th style="width: 40%">할 일</th>
                            <th style="width: 15%">예상 시간</th>
                            <th style="width: 20%">마감일</th>
                            <th style="width: 25%">긴급도</th>
                        </tr>
                    </thead>
                    <tbody>
        """
        for todo in high_priority:
            task = todo.get('task', '제목 없음')
            time = todo.get('estimated_time', 0)
            deadline = todo.get('deadline', '미정')
            days_left = todo.get('days_left', '')
            urgency = todo.get('urgency', '')

            deadline_str = deadline
            if days_left:
                deadline_str += f" ({days_left})"

            html_content += f"""
                        <tr>
                            <td><strong>{task}</strong></td>
                            <td>{time}분</td>
                            <td>{deadline_str}</td>
                            <td><span class="urgent">{urgency}</span></td>
                        </tr>
            """
        html_content += """
                    </tbody>
                </table>
            </div>
        """

    # 중간 우선순위 할 일
    if medium_priority:
        html_content += """
            <div class="priority-section">
                <h2 class="priority-medium">🟡 중간 우선순위 할 일</h2>
                <table class="task-table">
                    <thead>
                        <tr>
                            <th style="width: 40%">할 일</th>
                            <th style="width: 15%">예상 시간</th>
                            <th style="width: 20%">마감일</th>
                            <th style="width: 25%">긴급도</th>
                        </tr>
                    </thead>
                    <tbody>
        """
        for todo in medium_priority:
            task = todo.get('task', '제목 없음')
            time = todo.get('estimated_time', 0)
            deadline = todo.get('deadline', '미정')
            days_left = todo.get('days_left', '')
            urgency = todo.get('urgency', '')

            deadline_str = deadline
            if days_left:
                deadline_str += f" ({days_left})"

            html_content += f"""
                        <tr>
                            <td>{task}</td>
                            <td>{time}분</td>
                            <td>{deadline_str}</td>
                            <td>{urgency}</td>
                        </tr>
            """
        html_content += """
                    </tbody>
                </table>
            </div>
        """

    # 낮은 우선순위 할 일
    if low_priority:
        html_content += """
            <div class="priority-section">
                <h2 class="priority-low">🟢 낮은 우선순위 할 일</h2>
                <table class="task-table">
                    <thead>
                        <tr>
                            <th style="width: 40%">할 일</th>
                            <th style="width: 15%">예상 시간</th>
                            <th style="width: 20%">마감일</th>
                            <th style="width: 25%">긴급도</th>
                        </tr>
                    </thead>
                    <tbody>
        """
        for todo in low_priority:
            task = todo.get('task', '제목 없음')
            time = todo.get('estimated_time', 0)
            deadline = todo.get('deadline', '미정')
            days_left = todo.get('days_left', '')
            urgency = todo.get('urgency', '')

            deadline_str = deadline
            if days_left:
                deadline_str += f" ({days_left})"

            html_content += f"""
                        <tr>
                            <td>{task}</td>
                            <td>{time}분</td>
                            <td>{deadline_str}</td>
                            <td>{urgency}</td>
                        </tr>
            """
        html_content += """
                    </tbody>
                </table>
            </div>
        """

    html_content += """
            <div class="footer">
                <p>Gmail Todo Analyzer에서 자동으로 생성된 보고서입니다.</p>
                <p>이 이메일에 대한 문의는 앱 개발자에게 문의하세요.</p>
            </div>
        </div>
    </body>
    </html>
    """

    return html_content


def send_email_with_gmail(sender_email, sender_password, recipient_email, todos, email_count, analysis_days):
    """Gmail SMTP를 통해 이메일 발송 (포트 465 및 587 지원)"""
    import sys

    # 입력값 검증
    if not sender_email or not sender_password:
        return False, "이메일 주소와 비밀번호를 확인해주세요."

    if "@gmail.com" not in sender_email:
        return False, "Gmail 계정만 사용 가능합니다. (예: your-email@gmail.com)"

    # 디버그: 시작 로그
    print(f"\n{'='*60}")
    print(f"[이메일 발송 시작]")
    print(f"발신자: {sender_email}")
    print(f"수신자: {recipient_email}")
    print(f"할 일 수: {len(todos)}")
    print(f"{'='*60}\n", file=sys.stderr, flush=True)

    # 포트 시도 (465 먼저, 실패 시 587)
    ports_to_try = [465, 587]

    for port in ports_to_try:
        try:
            print(f"[시도 {port}] SMTP 연결 시도...", file=sys.stderr, flush=True)
            # SMTP 서버 연결
            if port == 465:
                print(f"[시도 {port}] SMTP_SSL 연결...", file=sys.stderr, flush=True)
                server = smtplib.SMTP_SSL("smtp.gmail.com", port, timeout=10)
            else:
                print(f"[시도 {port}] SMTP + STARTTLS 연결...", file=sys.stderr, flush=True)
                server = smtplib.SMTP("smtp.gmail.com", port, timeout=10)
                server.starttls()

            print(f"[시도 {port}] ✓ 연결 성공", file=sys.stderr, flush=True)

            # 로그인 시도
            print(f"[시도 {port}] 로그인 시도...", file=sys.stderr, flush=True)
            server.login(sender_email, sender_password)
            print(f"[시도 {port}] ✓ 로그인 성공", file=sys.stderr, flush=True)

            # 메시지 생성
            print(f"[시도 {port}] 메시지 생성 중...", file=sys.stderr, flush=True)
            message = MIMEMultipart("alternative")
            message["Subject"] = f"[할 일 분석] {datetime.now().strftime('%Y년 %m월 %d일')}"
            message["From"] = sender_email
            message["To"] = recipient_email

            # HTML 본문 생성
            print(f"[시도 {port}] HTML 본문 생성 중...", file=sys.stderr, flush=True)
            html_content = generate_html_email(todos, email_count, analysis_days)

            # HTML 부분 추가
            html_part = MIMEText(html_content, "html", _charset="utf-8")
            message.attach(html_part)
            print(f"[시도 {port}] ✓ 메시지 준비 완료", file=sys.stderr, flush=True)

            # 이메일 발송
            print(f"[시도 {port}] 이메일 발송 중...", file=sys.stderr, flush=True)
            server.sendmail(sender_email, recipient_email, message.as_string())
            print(f"[시도 {port}] ✓ 이메일 발송 완료", file=sys.stderr, flush=True)

            server.quit()
            print(f"\n{'='*60}")
            print(f"[성공] 이메일이 발송되었습니다 (포트: {port})")
            print(f"{'='*60}\n", file=sys.stderr, flush=True)

            return True, f"이메일이 성공적으로 발송되었습니다! (포트: {port})"

        except smtplib.SMTPAuthenticationError as e:
            error_msg = "인증 실패: 이메일 주소 또는 앱 비밀번호가 잘못되었습니다."
            print(f"[시도 {port}] ✗ {error_msg}", file=sys.stderr, flush=True)
            print(f"[시도 {port}] 상세: {str(e)}", file=sys.stderr, flush=True)
            if port == ports_to_try[-1]:
                return False, error_msg + "\n\n[해결 방법]\n1. 앱 비밀번호가 정확한지 확인\n2. 2단계 인증 활성화 여부 확인"
            continue

        except smtplib.SMTPException as e:
            error_msg = f"SMTP 오류: {str(e)}"
            print(f"[시도 {port}] ✗ {error_msg}", file=sys.stderr, flush=True)
            if port == ports_to_try[-1]:
                return False, error_msg
            continue

        except TimeoutError as e:
            error_msg = f"포트 {port}: 연결 시간 초과"
            print(f"[시도 {port}] ✗ {error_msg}", file=sys.stderr, flush=True)
            if port == ports_to_try[-1]:
                return False, error_msg + "\n\n[해결 방법]\n네트워크 연결을 확인해주세요."
            continue

        except Exception as e:
            error_msg = f"포트 {port}: {type(e).__name__}: {str(e)}"
            print(f"[시도 {port}] ✗ {error_msg}", file=sys.stderr, flush=True)
            if port == ports_to_try[-1]:
                return False, f"이메일 발송 실패: {error_msg}"
            continue

    return False, "모든 SMTP 포트 연결 실패. 네트워크와 Gmail 설정을 확인해주세요."


def extract_todos_with_gemini(emails_text):
    """Google Gemini로 할 일 추출"""
    prompt = f"""다음은 이메일 내용입니다. 이 이메일들을 분석하여 다음을 수행해주세요:

1. 해야 할 일(Task/Todo) 추출 - 최소 3개 이상 (높음, 중간, 낮음 각 최소 1개 이상)
2. 각 할 일의 우선순위 책정 (높음/중간/낮음)
3. 예상 소요 시간 (분 단위)
4. 마감일 (있는 경우 YYYY-MM-DD 형식, 명확하지 않으면 "미정")
5. 각 task 간의 선행순서 (어떤 일이 먼저 처리되어야 하는지)
6. 긴급도 (납기까지 남은 일수 또는 "곧")

이메일 내용:
{emails_text[:5000]}

다음 JSON 형식으로 응답해주세요:
{{
  "todos": [
    {{
      "id": 1,
      "task": "할 일 제목",
      "priority": "높음/중간/낮음",
      "estimated_time": 30,
      "deadline": "2025-11-22 또는 미정",
      "days_left": "남은 일수 또는 숫자",
      "source": "이메일 주제",
      "description": "상세 설명",
      "dependencies": [이전에 처리해야 할 task의 id, 없으면 null],
      "urgency": "곧/이번주/이번달/긴급하지않음"
    }}
  ]
}}

반드시 최소 3개 이상의 task를 추출하세요.
JSON 형식만 반환해주세요."""

    try:
        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content(prompt)
        response_text = response.text

        # JSON 추출
        import json
        try:
            # JSON 코드 블록 제거
            json_text = response_text
            if "```json" in json_text:
                json_text = json_text.split("```json")[1].split("```")[0]
            elif "```" in json_text:
                json_text = json_text.split("```")[1].split("```")[0]

            todos = json.loads(json_text)
            return todos.get("todos", [])
        except json.JSONDecodeError:
            return []

    except Exception as e:
        st.error(f"Google Gemini 분석 실패: {str(e)}")
        return []


# Sidebar
with st.sidebar:
    st.header("Gmail 설정")
    st.info("""
    **Gmail 앱 비밀번호 생성 방법:**

    1. https://myaccount.google.com/apppasswords
    2. "Mail"과 "Windows 컴퓨터" 선택
    3. 생성된 16자리 비밀번호 복사
    4. 아래에 입력
    """)

# Main content
st.subheader("Step 1: Gmail 계정 연결")

st.write("**Step 1-1: 계정 정보 입력**")

col1, col2 = st.columns(2)

with col1:
    email_address = st.text_input(
        "📧 Gmail 주소",
        placeholder="your-email@gmail.com",
        help="정규 Gmail 주소 입력 (예: your-email@gmail.com)",
        key="email_input"
    )
    if email_address:
        st.caption(f"✓ 입력됨: {email_address[:20]}..." if len(email_address) > 20 else f"✓ 입력됨: {email_address}")

with col2:
    password = st.text_input(
        "🔑 앱 비밀번호",
        type="password",
        placeholder="16자리 앱 비밀번호 (공백 제거)",
        help="Gmail 앱 비밀번호 입력 (일반 비밀번호 X)\n각 글자는 *로 표시됩니다",
        key="password_input"
    )
    if password:
        st.caption(f"✓ 입력됨: {'*' * len(password)} ({len(password)}자)")
    else:
        st.caption("입력 중... 각 글자는 * 로 표시됩니다")

days_back = st.slider(
    "분석 기간",
    min_value=1,
    max_value=30,
    value=7,
    help="최근 몇 일의 이메일을 분석할지 선택"
)

# Check if analysis button is clicked or already completed
analysis_button_clicked = st.button("이메일 분석 시작", type="primary", use_container_width=True)

if analysis_button_clicked or (st.session_state.analysis_complete and email_address and password):
    if analysis_button_clicked:
        # New analysis requested
        if not email_address or not password:
            st.error("이메일 주소와 비밀번호를 입력해주세요.")
        else:
            with st.spinner("Gmail에서 이메일을 가져오는 중..."):
                analyzer = GmailAnalyzer(email_address, password)

                # 연결
                result = analyzer.connect()
                if result is not True:
                    st.error(result)
                    st.stop()

                # 이메일 가져오기
                emails = analyzer.get_recent_emails(days=days_back)

                if isinstance(emails, str):
                    st.error(emails)
                    analyzer.close()
                    st.stop()

                if not emails:
                    st.warning(f"최근 {days_back}일간의 이메일이 없습니다.")
                    analyzer.close()
                    st.stop()

                st.success(f"✓ {len(emails)}개의 이메일을 가져왔습니다.")

            # 이메일 정보 표시
            st.subheader("Step 2: 이메일 요약")

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("총 이메일 수", len(emails))
            with col2:
                st.metric("분석 기간", f"{days_back}일")
            with col3:
                st.metric("발신자 수", len(set(e["from"] for e in emails)))

            # 이메일 미리보기
            with st.expander("이메일 목록 보기"):
                for i, email_info in enumerate(emails, 1):
                    st.write(f"**{i}. {email_info['subject']}**")
                    st.caption(f"발신자: {email_info['from']} | {email_info['date']}")
                    st.divider()

            # Google Gemini로 할 일 추출
            st.subheader("Step 3: AI 기반 할 일 추출")

            with st.spinner("Google Gemini가 할 일을 추출하는 중..."):
                # 이메일을 텍스트로 변환
                emails_text = ""
                for email_info in emails:
                    emails_text += f"""
제목: {email_info['subject']}
발신자: {email_info['from']}
날짜: {email_info['date']}
내용: {email_info['body']}
---
"""

                # Google Gemini로 분석
                todos = extract_todos_with_gemini(emails_text)

            if not todos:
                st.warning("추출된 할 일이 없습니다.")
                analyzer.close()
                st.stop()

            st.success(f"✓ {len(todos)}개의 할 일을 추출했습니다.")

            # 우선순위별 정렬
            priority_order = {"높음": 0, "중간": 1, "낮음": 2}
            sorted_todos = sorted(
                todos,
                key=lambda x: priority_order.get(x.get("priority", "낮음"), 2)
            )

            # Session state에 데이터 저장
            st.session_state.analysis_complete = True
            st.session_state.email_address = email_address
            st.session_state.password = password
            st.session_state.emails = emails
            st.session_state.sorted_todos = sorted_todos
            st.session_state.days_back = days_back
            st.session_state.analyzer = analyzer

            # 분석 후 연결 종료
            analyzer.close()

    # Display results if analysis is complete (on all reruns after analysis)
    if st.session_state.analysis_complete:
        # 할 일 표시
        st.subheader("Step 4: 추출된 할 일")

        # 탭으로 표시
        tab1, tab2, tab3 = st.tabs(["전체", "높은 우선순위", "통계"])

        with tab1:
            st.write("### 모든 할 일")

            # 표 데이터 준비
            table_data = []
            for i, todo in enumerate(st.session_state.sorted_todos, 1):
                priority = todo.get("priority", "정보 없음")
                task = todo.get("task", "제목 없음")
                time = todo.get("estimated_time", 0)
                deadline = todo.get("deadline", "미정")
                days_left = todo.get("days_left", "")
                urgency = todo.get("urgency", "")
                source = todo.get("source", "")
                description = todo.get("description", "")
                dependencies = todo.get("dependencies", [])

                # 우선순위별 아이콘
                priority_icon = "🔴" if priority == "높음" else "🟡" if priority == "중간" else "🟢"

                # dependencies 표시
                deps_str = f"Task {dependencies}" if dependencies and dependencies != [None] else "-"

                # 마감일과 남은일수 합침
                deadline_str = deadline
                if days_left:
                    deadline_str += f" ({days_left})"

                table_data.append({
                    "순번": i,
                    "우선순위": f"{priority_icon} {priority}",
                    "할 일": task,
                    "긴급도": urgency,
                    "예상시간(분)": time,
                    "마감일": deadline_str,
                    "선행작업": deps_str,
                    "출처": source,
                    "설명": description
                })

            # DataFrame 생성 및 표시
            df_table = pd.DataFrame(table_data)
            st.dataframe(df_table, use_container_width=True, hide_index=True)

        with tab2:
            high_priority = [t for t in st.session_state.sorted_todos if t.get("priority") == "높음"]

            if high_priority:
                st.write(f"### 높은 우선순위 할 일 ({len(high_priority)}개)")

                # 표 데이터 준비
                high_table_data = []
                for idx, todo in enumerate(high_priority, 1):
                    task = todo.get('task', '제목 없음')
                    deadline = todo.get('deadline', '미정')
                    days_left = todo.get('days_left', '')
                    time = todo.get('estimated_time', 0)
                    urgency = todo.get('urgency', '')
                    description = todo.get('description', '')
                    dependencies = todo.get('dependencies', [])
                    source = todo.get('source', '')

                    # 마감일과 남은일수 합침
                    deadline_str = deadline
                    if days_left:
                        deadline_str += f" ({days_left})"

                    # dependencies 표시
                    deps_str = f"Task {dependencies}" if dependencies and dependencies != [None] else "-"

                    high_table_data.append({
                        "순번": idx,
                        "할 일": task,
                        "긴급도": urgency,
                        "마감일": deadline_str,
                        "예상시간(분)": time,
                        "선행작업": deps_str,
                        "출처": source,
                        "설명": description
                    })

                # DataFrame 생성 및 표시
                df_high_table = pd.DataFrame(high_table_data)
                st.dataframe(df_high_table, use_container_width=True, hide_index=True)
            else:
                st.info("높은 우선순위의 할 일이 없습니다.")

        with tab3:
            st.write("### 통계 및 요약")

            # 우선순위별 통계
            priority_counts = {}
            priority_times = {}
            for todo in st.session_state.sorted_todos:
                p = todo.get("priority", "정보 없음")
                priority_counts[p] = priority_counts.get(p, 0) + 1
                priority_times[p] = priority_times.get(p, 0) + todo.get("estimated_time", 0)

            # 통계 표
            stats_data = []
            total_tasks = 0
            total_time = 0
            for priority in ["높음", "중간", "낮음"]:
                count = priority_counts.get(priority, 0)
                time = priority_times.get(priority, 0)
                total_tasks += count
                total_time += time

                priority_icon = "🔴" if priority == "높음" else "🟡" if priority == "중간" else "🟢"

                stats_data.append({
                    "우선순위": f"{priority_icon} {priority}",
                    "할 일 개수": count,
                    "예상 소요 시간(분)": time,
                    "예상 소요 시간": f"{time//60}시간 {time%60}분" if time > 0 else "-"
                })

            # 통계 표 표시
            st.write("**우선순위별 통계**")
            df_stats = pd.DataFrame(stats_data)
            st.dataframe(df_stats, use_container_width=True, hide_index=True)

            # 전체 통계
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("총 할 일 개수", total_tasks)
            with col2:
                st.metric("예상 총 소요 시간", f"{total_time//60}시간\n{total_time%60}분")
            with col3:
                if total_tasks > 0:
                    st.metric("평균 소요 시간", f"{total_time//total_tasks}분")
                else:
                    st.metric("평균 소요 시간", "-")

            # 차트
            st.write("**우선순위별 할 일 개수**")
            priority_data = {
                "🔴 높음": priority_counts.get("높음", 0),
                "🟡 중간": priority_counts.get("중간", 0),
                "🟢 낮음": priority_counts.get("낮음", 0)
            }

            st.bar_chart(priority_data)

            # 우선순위별 소요 시간 차트
            st.write("**우선순위별 예상 소요 시간**")
            priority_time_data = {
                "🔴 높음": priority_times.get("높음", 0),
                "🟡 중간": priority_times.get("중간", 0),
                "🟢 낮음": priority_times.get("낮음", 0)
            }

            st.bar_chart(priority_time_data)

        # 다운로드
        st.subheader("Step 5: 결과 다운로드")

        # JSON 다운로드
        json_data = {
            "analysis_date": datetime.now().isoformat(),
            "email_count": len(st.session_state.emails),
            "analysis_days": st.session_state.days_back,
            "todos": st.session_state.sorted_todos
        }

        st.download_button(
            label="할 일 목록 다운로드 (JSON)",
            data=json.dumps(json_data, ensure_ascii=False, indent=2),
            file_name=f"todos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
            use_container_width=True
        )

        # CSV 다운로드
        import csv
        import io

        csv_buffer = io.StringIO()
        writer = csv.DictWriter(
            csv_buffer,
            fieldnames=["순번", "우선순위", "할 일", "긴급도", "예상시간(분)", "마감일", "남은일수", "선행작업", "출처", "설명"]
        )
        writer.writeheader()

        for idx, todo in enumerate(st.session_state.sorted_todos, 1):
            writer.writerow({
                "순번": idx,
                "우선순위": todo.get("priority", ""),
                "할 일": todo.get("task", ""),
                "긴급도": todo.get("urgency", ""),
                "예상시간(분)": todo.get("estimated_time", ""),
                "마감일": todo.get("deadline", ""),
                "남은일수": todo.get("days_left", ""),
                "선행작업": todo.get("dependencies", "") if todo.get("dependencies") and todo.get("dependencies") != [None] else "",
                "출처": todo.get("source", ""),
                "설명": todo.get("description", "")
            })

        st.download_button(
            label="할 일 목록 다운로드 (CSV)",
            data=csv_buffer.getvalue(),
            file_name=f"todos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True
        )

        # 이메일 발송
        st.divider()
        st.subheader("Step 6: 이메일 발송")

        st.info("분석 결과를 HTML 형식으로 이메일로 발송합니다. 로그인한 Gmail 계정으로 발송됩니다.")

        # 이메일 발송 버튼
        if st.button("이메일 발송 (HTML)", type="primary", use_container_width=True):
            with st.spinner("이메일을 발송하는 중... (약 5-10초 소요)"):
                # 이메일 발송 시도 (session_state에서 데이터 가져오기)
                success, message = send_email_with_gmail(
                    st.session_state.email_address,
                    st.session_state.password,
                    st.session_state.email_address,
                    st.session_state.sorted_todos,
                    len(st.session_state.emails),
                    st.session_state.days_back
                )

                if success:
                    st.success(f"✅ {message}")
                    st.balloons()
                else:
                    st.error(f"❌ 발송 실패: {message}")

                    # 문제 해결 가이드
                    with st.expander("이메일 발송 실패 시 확인 사항", expanded=True):
                        st.markdown("""
                            ### 확인 항목 (우선순위대로):

                            **1️⃣ 앱 비밀번호 확인**
                            - Gmail 앱 비밀번호는 일반 비밀번호와 다릅니다
                            - 공백을 포함한 16자리 전체를 정확히 입력했는지 확인
                            - 만료되었을 수 있으니 새로 생성 후 시도
                            - 생성 주소: https://myaccount.google.com/apppasswords

                            **2️⃣ 2단계 인증 확인**
                            - Gmail 2단계 인증이 반드시 활성화되어야 함
                            - 2단계 인증 미설정 시: https://myaccount.google.com/security 에서 설정
                            - 설정 후 앱 비밀번호 재생성

                            **3️⃣ Gmail 보안 설정**
                            - Google 계정에서 "보안 수준이 낮은 앱의 액세스" 확인
                            - 필요시 활성화: https://myaccount.google.com/lesssecureapps

                            **4️⃣ 네트워크 확인**
                            - 인터넷 연결 상태 확인
                            - 방화벽/프록시 설정 확인
                            - VPN 사용 중이면 비활성화 후 시도

                            **5️⃣ 이메일 주소 형식**
                            - Gmail 주소가 @gmail.com으로 끝나는지 확인
                            - 타이핑 오류 확인 (공백, 특수문자 등)

                            ### 여전히 실패할 경우:
                            위의 모든 항목을 확인했는데도 실패하면,
                            다른 Email 기반 솔루션(Outlook 등)로의 전환을 고려하세요.
                            """)

else:
    st.info("Gmail 계정을 입력하고 '이메일 분석 시작' 버튼을 클릭하세요.")

# Footer
st.divider()
st.markdown("""
### 📝 사용 방법

1. **Gmail 앱 비밀번호 생성**
   - https://myaccount.google.com/apppasswords
   - Mail, Windows PC 선택
   - 생성된 16자리 비밀번호 복사

2. **계정 입력**
   - Gmail 주소와 앱 비밀번호 입력
   - 분석 기간 선택 (기본 7일)

3. **분석 시작**
   - "이메일 분석 시작" 버튼 클릭
   - Google Gemini가 자동으로 할 일 추출

4. **결과 확인**
   - 우선순위별 할 일 확인
   - JSON 또는 CSV로 다운로드

**보안:** 비밀번호는 서버에 저장되지 않으며, 분석 중에만 사용됩니다.
**모델:** Google Gemini (고성능 멀티모달 AI 모델)
""")
