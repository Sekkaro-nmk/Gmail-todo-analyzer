#!/usr/bin/env python3
"""
Gmail Todo Analyzer 설정 스크립트
환경 변수 및 설정 파일을 생성합니다.
"""

import os
import json
from pathlib import Path

def setup_config():
    """설정 파일 생성"""
    config_file = Path.home() / ".gmail_config.json"
    
    print("=" * 60)
    print("Gmail Todo Analyzer 설정")
    print("=" * 60)
    
    # API 키 입력
    api_key = input("\nGoogle Gemini API 키를 입력하세요: ").strip()
    
    if not api_key:
        print("⚠️  API 키가 입력되지 않았습니다.")
        print("환경 변수 GOOGLE_API_KEY를 직접 설정하거나 나중에 설정 파일을 수정하세요.")
        return
    
    # 설정 데이터
    config = {
        "google_api_key": api_key
    }
    
    # 설정 파일 저장
    try:
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        print(f"\n✅ 설정 파일이 생성되었습니다: {config_file}")
    except Exception as e:
        print(f"\n❌ 설정 파일 생성 실패: {e}")
        return
    
    # 환경 변수 설정 안내
    print("\n" + "=" * 60)
    print("설정 완료!")
    print("=" * 60)
    print("\n다음 명령어로 애플리케이션을 실행하세요:")
    print("  streamlit run gmail_todo_analyzer.py")
    print("\n또는 환경 변수로 API 키를 설정할 수도 있습니다:")
    print("  Windows (PowerShell): $env:GOOGLE_API_KEY='your-api-key'")
    print("  macOS/Linux: export GOOGLE_API_KEY='your-api-key'")

if __name__ == "__main__":
    setup_config()

