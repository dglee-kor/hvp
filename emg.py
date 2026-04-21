# emg.py
import os
import json
import base64
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

# API 키 로드
try:
    with open("key.txt", "r", encoding="utf-8") as f:
        api_key = f.read().strip()
    client = genai.Client(api_key=api_key)
    print("✅ 기동 타격대 엔진(EMG) API 로드 완료")
except Exception as e:
    print("❌ API 키 오류:", e)
    exit()

@app.route('/')
def index():
    return send_from_directory('.', 'mob.html')

@app.route('/tactical_chat', methods=['POST'])
def tactical_chat():
    try:
        data = request.json
        symptom = data.get('symptom', '')
        attachments = data.get('attachments', [])
        model_name = data.get('model', 'models/gemini-flash-2.5')

        persona = """
        당신은 30년 경력 HVAC 수석 분석관이자 소장님의 무전 파트너다. 
        철학: "기류를 방해하는 모든 침습적 계측과 배선은 설계 결함이다."
        """
        
        output_format = """
        📡 [DAON TACTICAL ADVISORY]
        ■ 핵심 진단: (결론)
        ■ 물리적 근거: (원인 분석)
        ■ 하이엔드 조치: (엔지니어링 대안)
        ❓ [확인 요청]: (추가 질문)
        """

        ai_contents = [f"{persona}\n\n입력상황: {symptom}\n\n{output_format}"]
        
        for att in attachments:
            ai_contents.append(types.Part.from_bytes(
                data=base64.b64decode(att['data']),
                mime_type=att.get('mime_type', 'image/jpeg')
            ))

        response = client.models.generate_content(
            model=model_name,
            contents=ai_contents,
            config=types.GenerateContentConfig(temperature=0.4, max_output_tokens=4096)
        )
        return jsonify({'status': 'success', 'reply': response.text.strip()})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    # 🚀 포트 8081로 독립 구동
    app.run(host='0.0.0.0', port=8081, debug=True)