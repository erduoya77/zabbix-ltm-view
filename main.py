"""
FastAPI 主应用
"""
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import asyncio
import re
from zabbix_client import ZabbixClient

app = FastAPI(title="Zabbix F5 VS 流量监控")

# 挂载静态文件目录
app.mount("/static", StaticFiles(directory="static"), name="static")


class QueryRequest(BaseModel):
    hostid: str
    vs_names: List[str]  # VS 名称列表
    time_from: int  # Unix 时间戳
    time_to: int  # Unix 时间戳


@app.get("/", response_class=HTMLResponse)
async def index():
    """返回前端页面"""
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/api/hosts")
async def get_hosts(hostname: Optional[str] = None):
    """获取主机列表"""
    client = ZabbixClient()
    try:
        await client.login()
        hosts = await client.get_hosts(hostname)
        #过滤主机名包含 ltm 的
        hosts = [host for host in hosts if "ltm" in host["name"]]
        return {"hosts": hosts}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()


@app.get("/api/hosts/{hostid}/vs")
async def get_host_vs(hostid: str):
    """获取主机的 VS 名称列表"""
    client = ZabbixClient()
    try:
        await client.login()
        items = await client.get_items_by_host(hostid)
        
        # 从监控项的 key 中提取 VS 名称
        # 格式：bigip.vserver.net.in.bytes.rate[/Common/T3adwEgg6.ltm.vs.back]
        # VS 名称在方括号内：/Common/T3adwEgg6.ltm.vs.back
        vs_names = set()
        
        for item in items:
            key = item.get("key_", "")
            
            # 匹配 bigip.vserver.*.in.bytes.rate[...] 或 bigip.vserver.*.out.bytes.rate[...]
            if not key.startswith("bigip.vserver.") or (".in.bytes.rate" not in key and ".out.bytes.rate" not in key):
                continue
            
            # 提取方括号内的 VS 名称,并且不要前面的/Common/以及末尾的]
            match = re.search(r'\[([^\]]+)\]', key)
            if match:
                vs_name = match.group(1).replace('/Common/','')
                vs_names.add(vs_name)
        
        return {"vs_names": sorted(list(vs_names))}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()


@app.post("/api/query")
async def query_traffic(request: QueryRequest):
    """查询流量数据"""
    client = ZabbixClient()
    try:
        await client.login()
        
        # 获取主机的所有监控项
        all_items = await client.get_items_by_host(request.hostid)
        
        # 根据 VS 名称匹配监控项
        # 格式：bigip.vserver.net.in.bytes.rate[/Common/T3adwEgg6.ltm.vs.back]
        # VS 名称在方括号内
        matched_items = {}
        
        for item in all_items:
            key = item.get("key_", "")
            itemid = item.get("itemid")
            
            # 检查是否符合 bigip.vserver.*.in.bytes.rate[...] 或 bigip.vserver.*.out.bytes.rate[...] 格式
            if not key.startswith("bigip.vserver.") or (".in.bytes.rate" not in key and ".out.bytes.rate" not in key):
                continue
            
            # 提取方括号内的 VS 名称
            match = re.search(r'\[([^\]]+)\]', key)
            if not match:
                continue
            
            vs_name_from_key = match.group(1)
            
            # 检查是否匹配请求中的 VS 名称
            for vs_name in request.vs_names:
                if "/Common/" +vs_name == vs_name_from_key:  # 精确匹配
                    if vs_name not in matched_items:
                        matched_items[vs_name] = {"in": None, "out": None}
                    
                    # 判断是入流量还是出流量
                    if ".in.bytes.rate" in key:
                        matched_items[vs_name]["in"] = itemid
                    elif ".out.bytes.rate" in key:
                        matched_items[vs_name]["out"] = itemid
                    break
        
        # 收集所有需要查询的 itemid（确保是字符串类型）
        all_itemids = []
        itemid_to_vs_map = {}  # {itemid: {vs_name, direction}} 用于反向查找
        
        for vs_name, vs_data in matched_items.items():
            if vs_data["in"]:
                itemid_str = str(vs_data["in"])
                all_itemids.append(itemid_str)
                itemid_to_vs_map[itemid_str] = {"vs_name": vs_name, "direction": "in"}
            if vs_data["out"]:
                itemid_str = str(vs_data["out"])
                all_itemids.append(itemid_str)
                itemid_to_vs_map[itemid_str] = {"vs_name": vs_name, "direction": "out"}
        
        if not all_itemids:
            return {
                "data": {
                    "in": [],
                    "out": []
                },
                "message": "未找到匹配的监控项"
            }
        
        # 判断使用 history 还是 trend
        time_range = request.time_to - request.time_from
        use_trend = time_range > 86400 * 7  # 超过 7 天使用 trend
        
        if use_trend:
            history_data = await client.get_trend(all_itemids, request.time_from, request.time_to)
        else:
            # 流量数据通常是 uint64 类型（history_type=3），先尝试 uint64
            # 如果没数据，再尝试 float 类型（history_type=0）
            history_data = await client.get_history(all_itemids, request.time_from, request.time_to, history_type=3)
            if not history_data or len(history_data) == 0:
                # 如果 uint64 没有数据，尝试 float
                history_data = await client.get_history(all_itemids, request.time_from, request.time_to, history_type=0)
        
        # 按时间戳汇总数据
        time_data_map = {}  # {timestamp: {in: value, out: value}}
        
        for record in history_data:
            # itemid 可能是字符串或数字，统一转换为字符串比较
            record_itemid = str(record.get("itemid", ""))
            clock = int(record.get("clock", 0))
            
            # 跳过无效数据
            if not record_itemid or clock == 0:
                continue
            
            # 从映射中查找对应的 VS 和方向
            vs_info = itemid_to_vs_map.get(record_itemid)
            if not vs_info:
                continue
            
            direction = vs_info["direction"]
            
            # trend 数据使用 value_avg，history 数据使用 value
            if use_trend:
                value = float(record.get("value_avg", 0))
            else:
                # history 数据可能在不同的字段中，尝试多个字段
                value = float(record.get("value", 0) or record.get("value_min", 0) or record.get("value_avg", 0) or 0)
            
            # 初始化时间点数据
            if clock not in time_data_map:
                time_data_map[clock] = {"in": 0, "out": 0}
            
            # 累加对应方向的值
            time_data_map[clock][direction] += value
        
        # 转换为数组格式，按时间排序
        sorted_times = sorted(time_data_map.keys())
        in_data = [[time * 1000, time_data_map[time]["in"]] for time in sorted_times]
        out_data = [[time * 1000, time_data_map[time]["out"]] for time in sorted_times]
        
        return {
            "data": {
                "in": in_data,
                "out": out_data
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        await client.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

