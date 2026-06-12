"""逐步测试导入"""
import sys
import os

os.chdir(r"d:\AI\note\cs-agent")
sys.path.insert(0, r"d:\AI\note\cs-agent")

log_path = r"d:\AI\note\cs-agent\import_log.txt"

def log(msg):
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    print(msg)

# 清空日志
with open(log_path, "w") as f:
    f.write("")

log("=== 开始导入测试 ===")

try:
    log("1. 导入 backend.config...")
    from backend.config import config
    log(f"   配置加载成功: model={config.get('llm.model_name')}")
except Exception as e:
    log(f"   错误: {e}")
    import traceback
    log(traceback.format_exc())

try:
    log("2. 导入 backend.kb_manager...")
    from backend.kb_manager import kb_manager
    log("   kb_manager 导入成功")
except Exception as e:
    log(f"   错误: {e}")
    import traceback
    log(traceback.format_exc())

try:
    log("3. 导入 backend.retriever...")
    from backend.retriever import hybrid_retriever
    log("   hybrid_retriever 导入成功")
except Exception as e:
    log(f"   错误: {e}")
    import traceback
    log(traceback.format_exc())

try:
    log("4. 导入 backend.graph...")
    from backend.graph import chat_graph
    log("   chat_graph 导入成功")
except Exception as e:
    log(f"   错误: {e}")
    import traceback
    log(traceback.format_exc())

try:
    log("5. 导入 backend.main...")
    from backend.main import app
    routes = [r.path for r in app.routes]
    log(f"   main 导入成功, routes: {routes}")
except Exception as e:
    log(f"   错误: {e}")
    import traceback
    log(traceback.format_exc())

log("=== 导入测试完成 ===")