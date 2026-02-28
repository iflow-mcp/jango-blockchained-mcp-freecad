#!/usr/bin/env python3
import asyncio
import subprocess
import json
import sys

async def test_mcp():
    """直接测试MCP服务器"""
    cmd = ["/app/auto-mcp-upload/.venv/bin/python3", "mcp_server.py", "--mode", "fastmcp"]
    
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    
    # 等待启动
    await asyncio.sleep(2)
    
    # 发送initialize请求
    init_req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "1.0"}
        }
    }
    
    proc.stdin.write(json.dumps(init_req).encode() + b'\n')
    await proc.stdin.drain()
    
    # 读取响应
    response_count = 0
    tools_found = False
    
    while response_count < 50:  # 最多读取50行
        try:
            line = await asyncio.wait_for(proc.stdout.readline(), timeout=5.0)
            if not line:
                break
            
            line_str = line.decode().strip()
            if line_str:
                print(f"Received: {line_str[:200]}")  # 只打印前200字符
                
                try:
                    resp = json.loads(line_str)
                    if resp.get("method") == "tools/list" or "tools" in resp.get("result", {}):
                        tools_found = True
                        print(f"✅ Found tools response!")
                        print(f"Full response: {json.dumps(resp, indent=2)}")
                        break
                except json.JSONDecodeError:
                    pass
                    
                response_count += 1
        except asyncio.TimeoutError:
            break
    
    # 发送list_tools请求
    tools_req = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list",
        "params": {}
    }
    
    proc.stdin.write(json.dumps(tools_req).encode() + b'\n')
    await proc.stdin.drain()
    
    # 读取工具列表响应
    while True:
        try:
            line = await asyncio.wait_for(proc.stdout.readline(), timeout=5.0)
            if not line:
                break
            
            line_str = line.decode().strip()
            if line_str:
                print(f"Tools response: {line_str[:300]}")
                
                try:
                    resp = json.loads(line_str)
                    if resp.get("id") == 2:
                        tools = resp.get("result", {}).get("tools", [])
                        print(f"\n✅ Successfully found {len(tools)} tools:")
                        for tool in tools:
                            print(f"  - {tool.get('name')}: {tool.get('description', '')[:50]}")
                        return len(tools) > 0
                except json.JSONDecodeError:
                    pass
        except asyncio.TimeoutError:
            break
    
    proc.terminate()
    await proc.wait()
    return False

if __name__ == "__main__":
    result = asyncio.run(test_mcp())
    sys.exit(0 if result else 1)