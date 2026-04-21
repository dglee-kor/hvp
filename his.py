# his.py
import os
import base_persona
from datetime import datetime
from google import genai
from google.genai import types

# 전역 메모리 캐시
MD_CACHE_STORAGE = ""
LOADED_FILE_COUNT = 0

def refresh_md_memory():
    """G드라이브 MD 파일을 스캔하여 메모리에 적재"""
    global MD_CACHE_STORAGE, LOADED_FILE_COUNT
    base_path = r"G:\내 드라이브\공조자료\savemd\daon"
    
    temp_context = ""
    count = 0
    if os.path.exists(base_path):
        for root, dirs, files in os.walk(base_path):
            for file in files:
                if file.endswith(".md"):
                    try:
                        with open(os.path.join(root, file), 'r', encoding='utf-8') as f:
                            temp_context += f"\n--- [파일명: {file}] ---\n{f.read()}\n"
                            count += 1
                    except: pass
    MD_CACHE_STORAGE = temp_context
    LOADED_FILE_COUNT = count
    return count

def get_tactical_reply(client, model_id, symptom, part_name, site_name, model_name="AHU", attachments=None):
    if attachments is None:
        attachments = []
        
    global MD_CACHE_STORAGE
    persona = base_persona.get_base_persona()
    rules = base_persona.get_tactical_chat_rules()
    
    site_tag = site_name.replace(' ', '')
    part_name_upper = part_name.upper()
    part_tag = f"#{part_name_upper}" # 예: #FAN
    
    # 1. 사내 이력 필터링 (부품 태그 기준)
    focused_history = ""
    for block in MD_CACHE_STORAGE.split("--- [파일명:"):
        if part_tag in block:
            focused_history += f"\n--- [파일명: {block}"

    # 2. 물리 엔진 가동 (fan.py 호출)
    import fan 
    
    # [강화] 일반 팁이 아니라 fan.py에 정의된 '강력한 물리 지침'을 소환합니다.
    tactical_directives = ""
    if "팬" in part_name or "FAN" in part_name_upper:
        # fan.py에 get_tactical_directives 함수가 정의되어 있어야 합니다.
        tactical_directives = fan.get_tactical_directives(symptom) 

    # 3. 통합 전술 프롬프트 조립 (중복 제거 및 지침 강화)
    prompt = f"""
{persona}
{rules}

[🆘 전략 지휘 분석 조건]
- 대상 현장: {site_name}
- 대상 부위: {part_name}
- 상황 보고: {symptom}

[🚨 최우선 공학 지침 - 반드시 이 규칙에 근거하여 답변할 것]
{tactical_directives if tactical_directives else "30년 HVAC 현장 전문가의 물리적 직관을 가동하여 답변하라."}

[지휘 계통 지시사항]
1. 일반적인 공학 상식보다 위 [최우선 공학 지침]에 적힌 물리 법칙($$L_w \\propto N^5$$ 등)을 우선하여 답변하라.
2. 사진 하단의 라벨(예: SA팬, 흡입구)을 보고, 해당 부위의 물리적 간섭을 핀셋으로 지적하라.
3. 소장님의 질문에 대해 수치와 공식($$N, P_s, L_w$$ 등)을 사용하여 정량적으로 압박하라.
4. 아래 사내 이력은 답변의 '근거'로만 훑어보고 첨언하라.

[📘 참조용 사내 현장 이력]
{focused_history if focused_history else "해당 부위 이력 없음. 위 물리 지침으로만 대응할 것."}
"""

    # 4. 멀티모달 컨텐츠 구성 (텍스트 + 라벨링된 사진들)
    ai_contents = [prompt]
    if attachments:
        import base64
        for att in attachments:
            # [전술 포인트] 사진 데이터 바로 앞에 라벨(이름)을 삽입하여 AI가 무엇인지 인지하게 함
            label = att.get('label', '미지정 현장사진')
            ai_contents.append(f"\n[참조 사진 명칭: {label}]\n") 
            
            ai_contents.append(types.Part.from_bytes(
                data=base64.b64decode(att['data']),
                mime_type=att.get('mime_type', 'image/jpeg')
            ))

    # 5. AI 엔진 구동 (텍스트와 누적된 모든 사진을 한 번에 전송)
    response = client.models.generate_content(
        model=model_id, 
        contents=ai_contents, 
        config=types.GenerateContentConfig(temperature=0.2)
    )
    return response.text

def get_site_history(site_name):
    """특정 현장의 과거 이력을 직접 탐색"""
    base_path = r"G:\내 드라이브\공조자료\savemd\daon"
    history = ""
    if os.path.exists(base_path):
        for root, dirs, files in os.walk(base_path):
            for file in files:
                if site_name.replace(' ','') in file.replace(' ','') and file.endswith(".md"):
                    with open(os.path.join(root, file), 'r', encoding='utf-8') as f:
                        history += f"\n--- [{file}] ---\n{f.read()}\n"
    return history