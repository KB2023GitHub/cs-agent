"""调试 kb_manager 导入"""
import sys
import traceback

sys.path.insert(0, r"d:\AI\note\cs-agent")

log = []
try:
    log.append("importing config...")
    from backend.config import config
    log.append("config OK")
    
    log.append("importing langchain_text_splitters...")
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    log.append("langchain_text_splitters OK")
    
    log.append("importing langchain_community.document_loaders...")
    from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader, UnstructuredMarkdownLoader
    log.append("document_loaders OK")
    
    log.append("importing langchain_huggingface...")
    from langchain_huggingface import HuggingFaceEmbeddings
    log.append("HuggingFaceEmbeddings OK")
    
    log.append("importing chromadb...")
    from chromadb import PersistentClient
    log.append("PersistentClient OK")
    
    log.append("importing langchain_chroma...")
    from langchain_chroma import Chroma
    log.append("Chroma OK")
    
    log.append("ALL OK - importing kb_manager...")
    from backend.kb_manager import kb_manager
    log.append("kb_manager imported successfully")
    
except Exception as e:
    log.append(f"ERROR: {e}")
    log.append(traceback.format_exc())

with open(r"d:\AI\note\cs-agent\kb_debug.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(log))