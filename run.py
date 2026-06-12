"""启动脚本"""
import uvicorn
from backend.main import app

if __name__ == "__main__":
    print("启动智能客服系统...")
    print("API 文档: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")