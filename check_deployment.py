#!/usr/bin/env python3
"""
LightRAG 部署验证脚本
用于检查所有服务是否正常运行
"""

import sys
import requests
import time

def check_service(name, url, timeout=5):
    """检查服务是否可用"""
    try:
        response = requests.get(url, timeout=timeout)
        if response.status_code == 200:
            print(f"✅ {name}: 正常运行")
            return True
        else:
            print(f"❌ {name}: 返回状态码 {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"❌ {name}: 无法连接")
        return False
    except requests.exceptions.Timeout:
        print(f"❌ {name}: 连接超时")
        return False
    except Exception as e:
        print(f"❌ {name}: 错误 - {e}")
        return False

def main():
    print("=" * 50)
    print("LightRAG 部署验证")
    print("=" * 50)
    print()
    
    services = [
        ("Frontend", "http://localhost"),
        ("Backend API", "http://localhost:8001/health"),
        ("Lsky Pro", "http://localhost:8000"),
    ]
    
    results = []
    for name, url in services:
        results.append(check_service(name, url))
    
    print()
    print("=" * 50)
    
    if all(results):
        print("✅ 所有服务正常运行！")
        print()
        print("访问地址：")
        print("  - 前端界面: http://localhost")
        print("  - 后端 API: http://localhost:8001")
        print("  - API 文档: http://localhost:8001/docs")
        print("  - 图床管理: http://localhost:8000")
        return 0
    else:
        print("❌ 部分服务异常，请检查日志：")
        print("  docker compose logs")
        return 1

if __name__ == "__main__":
    sys.exit(main())
