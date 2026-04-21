# drive_search.py (자동 폴더 감지 통합본 - 수정 완료)
import os.path
import json
from langchain_google_community import GoogleDriveLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from googleapiclient.discovery import build

class DriveKnowledgeBase:
    def __init__(self, credentials_path="credentials.json"):
        self.credentials_path = credentials_path
        self.vector_store = None
        self.embedding_model = HuggingFaceEmbeddings(
            model_name="jhgan/ko-sroberta-multitask",
            model_kwargs={'device': 'cpu'}
        )
        self.persist_directory = "./faiss_db_local"
        self.root_folder_name = "공조자료"
        self.notebooks = {} # 자동 감지된 {폴더명: ID} 저장소

    def get_credentials(self):
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
        creds = None
        if os.path.exists('token.json'):
            creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            with open('token.json', 'w') as token:
                token.write(creds.to_json())
        return creds

    # [수정] 함수를 get_credentials 밖으로 독립시켰습니다.
    def refresh_root_structure(self):
        """'공조자료' 폴더를 찾고 그 하위의 모든 폴더(노트북)를 자동으로 읽어옴"""
        creds = self.get_credentials()
        service = build('drive', 'v3', credentials=creds)
        
        # 1. '공조자료' 폴더 ID 찾기
        res = service.files().list(
            q=f"name = '{self.root_folder_name}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false",
            fields="files(id)"
        ).execute()
        files = res.get('files', [])
        if not files:
            print(f"❌ '{self.root_folder_name}' 폴더를 드라이브에서 찾을 수 없습니다.")
            return None
        
        root_id = files[0]['id']
        
        # 2. 하위 폴더(삼성 점검, AHU 이론 등) 리스트업
        sub_res = service.files().list(
            q=f"'{root_id}' in parents and mimeType = 'application/vnd.google-apps.folder' and trashed = false",
            fields="files(id, name)"
        ).execute()
        
        self.notebooks = {f['name']: f['id'] for f in sub_res.get('files', [])}
        print(f"✅ 자동 감지된 지식 폴더: {list(self.notebooks.keys())}")
        return root_id

    def load_and_index_all(self):
        """루트 폴더 하위의 모든 내용을 한 번에 인덱싱 (재귀적 스캔)"""
        root_id = self.refresh_root_structure()
        if root_id:
            # 전체 스캔 시작
            self.load_and_index(root_id)

    def load_and_index(self, folder_id):
        try:
            creds = self.get_credentials()
            service = build('drive', 'v3', credentials=creds)
            
            print(f"📂 로컬 엔진으로 드라이브 스캔 시작 (ID: {folder_id})")
            
            loader = GoogleDriveLoader(
                folder_id=folder_id, 
                credentials=creds, 
                file_types=["document", "pdf", "sheet", "presentation"],
                recursive=True
            )
            
            documents = loader.load()
            if not documents: 
                print("❌ 파일을 찾지 못했습니다.")
                return

            # 폴더 분류용 캐시
            folder_cache = {}

            def get_folder_type(f_id):
                if not f_id: return "none"
                if f_id in folder_cache: return folder_cache[f_id]
                
                try:
                    f_info = service.files().get(fileId=f_id, fields="name,parents").execute()
                    f_name = f_info.get('name', '')
                    
                    if '매뉴얼' in f_name: 
                        folder_cache[f_id] = "manual"
                        return "manual"
                    if '현장부적합' in f_name:
                        folder_cache[f_id] = "case"
                        return "case"
                    if '현장분석데이터' in f_name:
                        folder_cache[f_id] = "solution_case" # '정답 사례' 마킹
                        return "solution_case"
                    
                    parents = f_info.get('parents', [])
                    if parents:
                        res = get_folder_type(parents[0])
                        folder_cache[f_id] = res
                        return res
                except Exception:
                    pass
                
                folder_cache[f_id] = "none"
                return "none"

            for doc in documents:
                title = doc.metadata.get('title', 'Unknown')
                file_id = doc.metadata.get('id', '')
    
             # [핵심 보강] 추가된 파일의 ID가 날아가지 않도록 메타데이터에 강제 백업
                if not file_id:
                    src = doc.metadata.get('source', '')
                    if src and 'd/' in src: # URL에서 ID 추출 시도
                        file_id = src.split('d/')[-1].split('/')[0]
    
                doc.metadata['file_id'] = file_id # 이 한 줄이 추가 파일의 ID를 보장합니다

                try:
                    file_info = service.files().get(fileId=file_id, fields="name,parents").execute()
                    parents = file_info.get('parents', [])
                    
                    doc_type_marker = "none"
                    parent_name = "Unknown"
                    if parents:
                        p_id = parents[0]
                        doc_type_marker = get_folder_type(p_id)
                        p_info = service.files().get(fileId=p_id, fields="name").execute()
                        parent_name = p_info.get('name', 'Unknown')
                    
                    doc.metadata['doc_type_marker'] = doc_type_marker
                    doc.metadata['parent_folder'] = parent_name
                    doc.page_content = f"### [파일명: {title}] [폴더: {parent_name}]\n{doc.page_content}"
                except Exception:
                    doc.metadata['doc_type_marker'] = "none"
                    doc.metadata['parent_folder'] = "Unknown"

            text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
            splits = text_splitter.split_documents(documents)
            
            print(f"✅ {len(documents)}개 파일 분석 완료. 벡터 DB 구축 중...")
            self.vector_store = FAISS.from_documents(documents=splits, embedding=self.embedding_model)
            self.vector_store.save_local(self.persist_directory)
            print("✅ 로컬 지식 베이스 구축 완료!")
        except Exception as e:
            print(f"❌ 오류: {e}")

    def search(self, query, k=5, folder_keyword=None):
        if not self.vector_store:
            if os.path.exists(self.persist_directory):
                self.vector_store = FAISS.load_local(
                    self.persist_directory, self.embedding_model, allow_dangerous_deserialization=True
                )
            else:
                return ""

        # k=500 저인망 검색 로직 유지
        results = self.vector_store.similarity_search(query, k=500)
        
        filtered_docs = []
       # [drive_search.py] search 함수 내부 필터링 파트 수정
        for doc in results:
            marker = str(doc.metadata.get('doc_type_marker', '')).lower()
            folder = str(doc.metadata.get('parent_folder', 'Unknown')).lower()
            title = str(doc.metadata.get('title', '')).lower()
            
            if folder_keyword:
                fk = folder_keyword.lower() # "현장부적합"
                # 소장님의 원칙: 현장부적합 폴더 하위에 있으면 marker가 "case"임
                fk_en = "case" if fk == "현장부적합" else "manual" if fk == "매뉴얼" else fk
                
                matched = False
                # 1. 직속 부모 이름에 키워드가 있거나
                # 2. 파일 제목에 키워드가 있거나
                # 3. 🚨 [핵심] 상위 조상 추적 결과 marker가 일치하는 경우 (case 등)
                if (fk in folder) or (fk in title) or (marker == fk_en):
                    matched = True
                
                # 🚨 [수정] matched가 True일 때만 실제 결과 리스트에 추가합니다.
                if matched:
                    filtered_docs.append(doc)
            else:
                # 키워드가 없을 때는 전체 추가
                filtered_docs.append(doc)

        if not filtered_docs: return ""

 # drive_search.py 수정 구간
        context_list = []
        seen_file_ids = set() # 🚨 [추가] 이미 추가된 파일 ID를 추적하기 위한 집합

        for doc in filtered_docs:
            # 1. 파일 ID 추출
            file_id = doc.metadata.get('file_id') or doc.metadata.get('id') or ''
            
            # 2. 중복 체크: 이미 목록에 있는 파일이면 건너뜀
            if file_id in seen_file_ids:
                continue
            
            # 3. 새로운 파일이면 목록에 추가하고 ID 기록
            source = doc.metadata.get('title', 'Unknown')
            link = f"https://drive.google.com/file/d/{file_id}/view" if file_id else "링크 없음"
            
            context_list.append(f"📄 SOURCE_FILE: {source}\n🔗 SOURCE_URL: {link}")
            seen_file_ids.add(file_id)
            
            # 4. 소장님이 지정한 개수(k)만큼 차면 중단
            if len(context_list) >= k:
                break
            
        return "\n\n".join(context_list)

if __name__ == "__main__":
    kb = DriveKnowledgeBase()
    # [수정] 특정 ID 대신 자동 감지 로직으로 실행
    kb.load_and_index_all()