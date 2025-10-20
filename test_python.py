print("Python环境测试")
print("当前工作目录:", __file__)
import sys
print("Python版本:", sys.version)
print("模块搜索路径:", sys.path)

# 尝试导入已安装的包
try:
    import flask
    print("Flask版本:", flask.__version__)
except ImportError:
    print("无法导入Flask包")

try:
    import redis
    print("Redis包已安装")
except ImportError:
    print("无法导入Redis包")

try:
    from dotenv import load_dotenv
    print("python-dotenv包已安装")
except ImportError:
    print("无法导入python-dotenv包")