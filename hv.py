# hv.py (최종 완성본)
import os
# [필수 방어 1] Windows + PyTorch 로컬 임베딩 OpenMP 충돌 즉사 방지
os.environ['KMP_DUPLICATE_LIB_OK'] = 'True'

import json
import base64
import re
import subprocess # 🚨 [추가] 배치 파일 실행용 모듈
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from google import genai
from google.genai import types
from dotenv import load_dotenv

import base_persona
import coil
import fan
import damper
import his # 🚨 [완벽 분리] 전략 지휘 전담 모듈

# ==========================================
# [계층 1: 시스템 환경 초기화 및 엔진 기동]
# ==========================================
# 🚨 [중복 제거] hv.py 내의 캐시 변수/함수를 모두 삭제하고 his 엔진만 단 1회 가동
his.refresh_md_memory()

load_dotenv()
app = Flask(__name__, static_folder='.', static_url_path='')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024 
CORS(app)

try:
    with open("key.txt", "r", encoding="utf-8") as f:
        api_key = f.read().strip()
    client = genai.Client(api_key=api_key)
    print("✅ API 키 로드 완료")
except Exception as e:
    print("❌ API 키 오류:", e)
    exit()

# ==========================================
# [계층 2: 전술 채팅 및 패턴 분석 엔진 (his.py 위임)]
# ==========================================
@app.route('/tactical_chat', methods=['POST'])
def tactical_chat():
    try:
        body = request.get_json(force=True) or {}
        symptom = body.get('symptom', '')
        model_id = body.get('model', 'models/gemini-2.5-flash')
        part_name = body.get('part', 'Unknown').upper()
        
        site_name = body.get('site', 'Unknown')
        model_name = body.get('model_input', 'AHU')
        
        # 🚨 [핵심 교정] 프론트에서 보낸 사진 데이터를 수신합니다.
        attachments = body.get('attachments', []) 
        
        # 🚨 [핵심 교정] his.py로 attachments를 같이 넘겨줍니다.
        reply = his.get_tactical_reply(client, model_id, symptom, part_name, site_name, model_name, attachments)
        
        return jsonify({"status": "success", "reply": reply})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/get_site_history_fast', methods=['POST'])
def get_site_history_fast():
    try:
        site = (request.get_json() or {}).get('site', '')
        # 🚨 순수 라우터 역할: 하드코딩 탐색 코드를 지우고 his.py에 위임
        history = his.get_site_history(site) 
        return jsonify({"status": "success", "data": history or "기록 없음"})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

# ==========================================
# [계층 3: 정밀 진단 프롬프트 조립 및 실행]
# ==========================================
def generate_dynamic_prompt(part_name, symptom, model_name):
    part_name_upper = part_name.upper()
    part_specific_tips = ""
    
    if "COIL" in part_name_upper or "코일" in part_name:
        part_specific_tips = coil.get_coil_tips(symptom)
    elif "FAN" in part_name_upper or "MOTOR" in part_name_upper or "송풍기" in part_name:
        part_specific_tips = fan.get_fan_tips(symptom)
    elif any(k in part_name_upper for k in ["DAMPER", "FILTER", "CASING", "댐퍼", "필터", "외함"]):
        part_specific_tips = damper.get_damper_tips(symptom)
    else:
        part_specific_tips = "\n[👀 시각 및 일반 부품 판독 지침]\n- 도면 규격을 추출하고 물리적 파손 여부를 표준서와 대조하라.\n"

    # [아키텍처 엄수] 절대 원칙 -> 부품 지침 조립
    core_prompt = base_persona.build_core_prompt(
        model_name, part_name, symptom, part_specific_tips
    )

    formula_protection = r"""
[🚨 수식 출력 절대 원칙]
- 모든 물리 공식은 반드시 표준 LaTeX($$ ... $$) 기호로 감싸십시오.
- 🚨 [중요] JSON 파싱 에러 방지를 위해, 수식 내부의 모든 백슬래시(\)는 반드시 2개(\\)로 입력하십시오. (예: \\propto, \\cdot, \\sqrt)
- 수식 기호($$) 앞뒤에는 공백을 한 칸 두십시오.
"""
    return core_prompt + formula_protection

@app.route('/')
def index():
    return send_from_directory('.', 'HV.html')

@app.route('/diagnose', methods=['POST'])
def diagnose():
    try:
        body = request.get_json(force=True, silent=True) or {}
        model_name = body.get('model', 'AHU') 
        symptom = body.get('symptom', '')
        ui_selection = body.get('ai_model', 'gemini-3.1-flash-lite')
        part_name = body.get('part', '').upper()
        attachments = body.get('attachments', []) 
       
        prompt = generate_dynamic_prompt(part_name, symptom, model_name)
        
        ai_contents = [prompt]
        for att in attachments:
            ai_contents.append(types.Part.from_bytes(
                data=base64.b64decode(att['data']),
                mime_type=att.get('mime_type', 'application/pdf')
            ))

        model_map = {
            "gemini-3.1-pro-preview": "models/gemini-3.1-pro-preview",
            "gemini-3.1-flash-lite-preview": "models/gemini-3.1-flash-lite-preview",
            "gemini-2.5-flash": "models/gemini-2.5-flash",
            "gemini-2.5-pro": "models/gemini-2.5-pro"
        }
        selected_model = model_map.get(ui_selection, ui_selection)

        print(f"🚀 AI 물리 엔진 가동 ({selected_model})...")
        response = client.models.generate_content(
            model=selected_model,
            contents=ai_contents, 
            config=types.GenerateContentConfig(temperature=0.1, max_output_tokens=8192, response_mime_type="application/json")
        )

        try:
            # 🚨 [아키텍처 정상화]
            # application/json 모드를 사용하므로 AI는 무조건 완벽한 JSON을 보장합니다.
            # 정규식(re.search), replace 등 멀쩡한 JSON을 망가뜨리던 기형적인 땜질 코드를 모두 영구 삭제합니다.
            parsed_json = json.loads(response.text, strict=False)
            return jsonify({"status": "success", "data": parsed_json})
            
        except Exception as parse_err:
            # 파싱 실패 시에만 최후의 수단으로 방어막 가동
            print(f"⚠️ JSON 파싱 실패, 로그 기록 중...")
            with open("broken_json_log.txt", "w", encoding="utf-8") as f:
                f.write(response.text)
            
            # 방어막 데이터는 기존 구조 유지
            parsed_json = {
                "primary_fault": "AI 데이터 형식 오류 (JSON Error)",
                "probability": "0%",
                "web_cause": {
                     "problem": "데이터 파싱 중 충돌이 발생했습니다.",
                     "cause": f"에러 상세: {parse_err}",
                     "solution": "A. 내부 조치\n1. [재시도] 다시 진단 버튼을 눌러주십시오."
                },
                "schematic_data": {
                    "node1": {"title": "오류", "status": "발생", "state": "danger"},
                    "node2": {"title": "중단", "status": "파싱", "state": "warning"},
                    "node3": {"title": "대기", "status": "조치", "state": "danger"},
                    "node4": {"title": "실패", "status": "결과", "state": "danger"}
                },
                "final_verdict": {"severity": "ERROR", "recommendation": "로그 파일을 확인하십시오."}
            }
            return jsonify({"status": "success", "data": parsed_json})

    except Exception as e:
        # 아예 서버 통신 자체가 끊기는 등 치명적 시스템 오류 시
        print(f"🚨 시스템 치명적 오류: {str(e)}")
        return jsonify({"status": "error", "error": str(e)}), 500

# (이하 파일 입출력 라우터 생략 없이 그대로 유지)
def get_save_dir(site_name):
    base_drive = r"G:\내 드라이브"
    if not os.path.exists(base_drive):
        user_home = os.path.expanduser("~")
        base_drive = os.path.join(user_home, "Google Drive", "내 드라이브")
    save_dir = os.path.join(base_drive, "공조자료", "현장분석데이터", site_name)
    os.makedirs(save_dir, exist_ok=True)
    return save_dir

@app.route('/save_file', methods=['POST'])
def save_file():
    try:
        data = request.get_json(force=True, silent=True) or {}
        filename = data.get('filename', 'Diagnosis.json')
        content = data.get('content')
        save_dir = get_save_dir(content['meta'].get('site', 'Unknown'))
        with open(os.path.join(save_dir, filename), "w", encoding="utf-8") as f:
            json.dump(content, f, ensure_ascii=False, indent=4)
        return jsonify({"status": "success", "path": save_dir})
    except Exception as e: return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/save_pdf', methods=['POST'])
def save_pdf():
    try:
        data = request.get_json(force=True, silent=True) or {}
        pdf_bytes = base64.b64decode(data.get('pdf_data'))
        save_dir = get_save_dir(data.get('site', 'Unknown'))
        with open(os.path.join(save_dir, data.get('filename', 'Report.pdf')), "wb") as f:
            f.write(pdf_bytes)
        return jsonify({"status": "success", "path": save_dir})
    except Exception as e: return jsonify({"status": "error", "error": str(e)}), 500

@app.route('/load_file', methods=['POST'])
def load_file():
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.attributes("-topmost", True)
        root.withdraw() 
        base_drive = r"G:\내 드라이브"
        if not os.path.exists(base_drive):
            base_drive = os.path.join(os.path.expanduser("~"), "Google Drive", "내 드라이브")
        file_path = filedialog.askopenfilename(parent=root, initialdir=os.path.join(base_drive, "공조자료", "현장분석데이터"), title="현장분석데이터 불러오기", filetypes=[("JSON 분석 파일", "*.json")])
        root.destroy() 
        if not file_path: return jsonify({"status": "cancel"})
        with open(file_path, "r", encoding="utf-8") as f: content = json.load(f)
        return jsonify({"status": "success", "data": content})
    except Exception as e: return jsonify({"status": "error", "error": str(e)}), 500

# 🚨 검색 엔진(8082 포트) 강제 기동 라우터
@app.route('/wake_search_engine', methods=['POST'])
def wake_search_engine():
    try:
        # 🚨 [소켓 충돌 방지] 부모의 찌꺼기 정보를 제거하여 자식의 10038 에러를 방어합니다.
        env = os.environ.copy()
        env.pop("WERKZEUG_RUN_MAIN", None)
        env.pop("WERKZEUG_SERVER_FD", None)
        
        # 깨끗한 환경에서 배치 파일 기동
        subprocess.Popen(["start", "start_search.bat"], shell=True, env=env) 
        return jsonify({"status": "success", "msg": "검색 엔진 기동 명령 완료"})
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500

# ==========================================
# [계층 4: 데이터 관리 라우터 (MD/PDF)]
# ==========================================
@app.route('/save_md', methods=['POST'])
def save_md():
    try:
        data = request.get_json(force=True, silent=True) or {}
        meta = data.get('meta', {}); diag = data.get('data', {}); wc = diag.get('web_cause', {})
        site = meta.get('site', 'Unknown'); model = meta.get('model', 'Unknown'); part = meta.get('part', 'Unknown')
        
        # 🚨 [아키텍처 복구] 파일명과 허브 이름에 # 태그 강제 삽입
        hub = f"#{model}-#{part}"
        
        full_text = (meta.get('symptom', '') + wc.get('problem', '') + wc.get('cause', '')).lower()
        tag = "부식" if "부식" in full_text else "진동_소음" if "진동" in full_text else "기타_증상"
        
        md_text = f"""---
aliases: ["{hub} ({site})"]
tags: ["{model}", "{part}", "현장리포트"]
---
# ⚙️ 핵심 설비 허브: [[{hub}]]

### 🛠️ 엔지니어링 지식 계통 (Engineering Spine)
- **종속 현장**: [[{site}]]
- **파생 증상**: [[{tag}]]
- **적용 솔루션**: [[특수코팅]]

---
## 📝 진단명: {diag.get('primary_fault', 'N/A')}

### [1. 현상 분석]
{wc.get('problem', 'N/A')}

### [2. 원인 분석]
{wc.get('cause', 'N/A')}

### [3. 엔지니어링 해결책]
{wc.get('solution', 'N/A')}

### 💡 현장 조치 피드백
> **실제 조치:** {meta.get('actualAction', '기록 없음')} 
"""
        
        base_path = r"G:\내 드라이브\공조자료\savemd\daon"
        os.makedirs(base_path, exist_ok=True)
        
        # 🚨 [파일명 교정] 소장님 지시대로 #태그가 포함된 파일명 생성
        clean_site = site.replace(' ','')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{hub}-{clean_site}-{timestamp}.md"
        
        full_path = os.path.join(base_path, filename)
        
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(md_text)
            
        # 🚨 [오류 교정] his 모듈에 있는 함수를 호출하도록 수정 (NameError 방어)
        his.refresh_md_memory() 
        
        return jsonify({"status": "success", "path": filename})
    except Exception as e: 
        return jsonify({"status": "error", "error": str(e)}), 500

# 🚨 주의: 여기에 있던 하드코딩된 /get_site_history_fast 라우터는 
# 위쪽(59라인)에 이미 his.py 위임 버전이 있으므로 완전히 삭제했습니다.

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)