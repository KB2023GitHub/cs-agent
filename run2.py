"""启动脚本 - 带日志输出到文件"""
import sys
import os
os.chdir(r"d:\AI\note\cs-agent")
sys.path.insert(0, ".")

try:
    from backend.main import app
    print("App loaded successfully", flush=True)
    print(f"Routes: {len(app.routes)}", flush=True)
except Exception as e:
    with open("startup_error.txt", "w") as f:
        f.write(f"Error: {e}")
    import traceback
    with open("startup_error.txt", "a") as f:
        f.write(traceback.format_exc())
    print(f"Error: {e}", flush=True)
    sys.exit(1)

import uvicorn
print("Starting server on port 8000...", flush=True)
uvicorn.run(app, host="0.0.0.0", port=8000, log_level="debug")