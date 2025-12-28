import os
import subprocess
import time
import webbrowser
import sys

def main():
    print("正在启动词频统计服务...")
    
    # 启动 Flask 服务
    try:
        if sys.platform == 'win32':
            # Windows: 在新窗口启动服务
            subprocess.Popen(['cmd', '/k', 'py app.py'], creationflags=subprocess.CREATE_NEW_CONSOLE)
        else:
            # Linux/Mac: 后台启动服务
            subprocess.Popen(['python3', 'app.py'])
        
        # 等待服务启动
        print("等待服务启动...")
        time.sleep(5)
        
        # 打开浏览器
        print("正在打开浏览器...")
        webbrowser.open('http://127.0.0.1:5000')
        
        print("\n服务已启动！浏览器已自动打开。")
        print("服务在独立窗口中运行，关闭该窗口即可停止服务。")
        
    except Exception as e:
        print(f"启动失败: {e}")
        input("按回车键退出...")

if __name__ == '__main__':
    main()
