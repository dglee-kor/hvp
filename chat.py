# chat.py
import base_persona

def get_tactical_prompt(symptom):
    identity = base_persona.get_base_persona()
    chat_rules = base_persona.get_tactical_chat_rules() # 채팅용만 호출
    return f"{identity}\n{chat_rules}\n\n[현장 상황]: {symptom}"