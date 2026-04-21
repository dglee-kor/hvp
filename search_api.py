# search_api.py (포트 8082 - 사내 DB 검색 전담 마이크로서비스)
import os
os.environ['KMP_DUPLICATE_LIB_OK'] = 'True'
from flask import Flask, request, jsonify
from flask_cors import CORS
from drive_search import DriveKnowledgeBase
# base_persona는 임포트만 유지하고 변수는 여기서 직접 정의합니다.
import base_persona 

app = Flask(__name__)
CORS(app)

kb = None
try:
    kb = DriveKnowledgeBase()
    print("✅ [Search API] 지식 베이스 엔진 로드 완료")
except Exception as e:
    print("⚠️ [Search API] 지식 베이스 연결 실패:", e)

@app.route('/refresh_kb', methods=['POST'])
def refresh_kb():
    try:
        if kb:
            kb.load_and_index_all() 
            return jsonify({"status": "success"})
        return jsonify({"status": "error", "error": "엔진 미로드"}), 500
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/get_history', methods=['POST'])
def get_history():
    try:
        body = request.get_json(force=True, silent=True) or {}
        model_name = body.get('model', '')
        part_name = body.get('part', '')
        
        # 🚨 [하네스 교정] base_persona.XXXX 대신 여기서 직접 키워드를 정의합니다.
        # 소장님이 정하신 구글 드라이브 폴더명과 일치해야 합니다.
        MANUAL_KEY = "매뉴얼"  # 기술 표준 폴더
        CASE_KEY = "현장부적합"        # 현장 사례 폴더
        MD_KEY = "savemd"                   # 8번 피드백(MD) 데이터 폴더
        
        manual_context, case_context, analysis_context = "", "", ""
        
        if kb:
            base_query = f"#{model_name}-#{part_name} {model_name} {part_name}"
            
            # 🚨 [중요] 변수명을 직접 참조하도록 수정했습니다.
            manual_context = kb.search(base_query, k=5, folder_keyword=MANUAL_KEY)
            case_context = kb.search(base_query, k=5, folder_keyword=CASE_KEY)
            analysis_context = kb.search(base_query, k=5, folder_keyword=MD_KEY)

            # 빈 링크 클렌징
            manual_context = manual_context.replace("📄 SOURCE_URL: 링크 없음\n", "")
            case_context = case_context.replace("📄 SOURCE_URL: 링크 없음\n", "")
            analysis_context = analysis_context.replace("📄 SOURCE_URL: 링크 없음\n", "")

        return jsonify({
            "status": "success", 
            "data": {
                "manual": manual_context or "[관련 사내 기술 표준 없음]",
                "case": case_context or "[관련 과거 유사 사례 없음]",
                "analysis": analysis_context or "[관련 현장 해결 사례(MD) 없음]"
            }
        })
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

 # hv.py 하단부에 추가 (8번 피드백 저장 라우터 아래)
@app.route('/get_site_history_fast', methods=['POST'])
def get_site_history_fast():
    try:
        data = request.get_json(force=True, silent=True) or {}
        site_name = data.get('site', '')
        
        # 소장님의 MD 저장 경로 직접 타격
        base_path = r"G:\내 드라이브\공조자료\savemd\daon"
        
        history_text = ""
        # 🚨 AI 엔진(8082) 도움 없이 8080 서버가 직접 파일을 긁어옵니다.
        if os.path.exists(base_path):
            for root, dirs, files in os.walk(base_path):
                if site_name in root: # 현장명이 포함된 폴더 찾기
                    for file in files:
                        if file.endswith(".md"):
                            with open(os.path.join(root, file), 'r', encoding='utf-8') as f:
                                history_text += f"\n--- [{file}] ---\n" + f.read() + "\n"

        return jsonify({
            "status": "success", 
            "data": history_text or f"'{site_name}' 현장의 과거 기록이 없습니다."
        })
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

if __name__ == '__main__':
    print("🚀 [Search API] 사내 검색 서버 대기 중... (Port: 8082)")
    # 🚨 [최종 해결책] Windows 11 + Python 3.13 환경용 안전 기동 설정
    # debug, reloader를 모두 끄고 호스트를 로컬(127.0.0.1)로 고정합니다.
    from werkzeug.serving import run_simple
    run_simple('127.0.0.1', 8082, app, use_reloader=False, use_debugger=False)