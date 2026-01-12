"""
Zabbix API 客户端
"""
import httpx
from typing import List, Dict, Optional
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()


class ZabbixClient:
    def __init__(self):
        self.url = os.getenv("ZABBIX_URL", "http://localhost/zabbix/api_jsonrpc.php")
        self.user = os.getenv("ZABBIX_USER", "")
        self.password = os.getenv("ZABBIX_PASSWORD", "")
        self.token: Optional[str] = None
        self.client = httpx.AsyncClient(timeout=30.0)

    async def _request(self, method: str, params: Dict) -> Dict:
        """发送 Zabbix API 请求"""
        payload = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
            "id": 1
        }
        
        if self.token:
            payload["auth"] = self.token

        response = await self.client.post(self.url, json=payload)
        response.raise_for_status()
        result = response.json()
        
        if "error" in result:
            raise Exception(f"Zabbix API Error: {result['error']}")
        
        return result.get("result")

    async def login(self):
        """登录 Zabbix"""
        result = await self._request("user.login", {
            "username": self.user,
            "password": self.password
        })
        self.token = result
        return result

    async def get_hosts(self, hostname: Optional[str] = None) -> List[Dict]:
        """获取主机列表"""
        params = {
            "output": ["hostid", "host", "name"],
            "selectInterfaces": ["interfaceid", "ip"]
        }
        
        if hostname:
            params["search"] = {"host": hostname}
            params["searchWildcards"] = True

        return await self._request("host.get", params)

    async def get_items_by_host(self, hostid: str, key_pattern: Optional[str] = None) -> List[Dict]:
        """获取主机的监控项"""
        params = {
            "output": ["itemid", "name", "key_", "hostid", "units"],
            "hostids": [hostid]
        }
        
        if key_pattern:
            params["search"] = {"key_": key_pattern}
            params["searchWildcards"] = True

        return await self._request("item.get", params)

    async def get_history(
        self, 
        itemids: List[str], 
        time_from: int, 
        time_to: int,
        history_type: int = 0  # 0=float, 3=uint64
    ) -> List[Dict]:
        """获取历史数据"""
        params = {
            "itemids": itemids,
            "time_from": time_from,
            "time_till": time_to,
            "history": history_type,
            "output": "extend",
            "sortfield": "clock",
            "sortorder": "ASC"
        }
        result = await self._request("history.get", params)
        return result if result else []

    async def get_trend(
        self,
        itemids: List[str],
        time_from: int,
        time_to: int
    ) -> List[Dict]:
        """获取趋势数据（用于长时间范围）"""
        params = {
            "itemids": itemids,
            "time_from": time_from,
            "time_till": time_to,
            "output": "extend",
            "sortfield": "clock",
            "sortorder": "ASC"
        }
        result = await self._request("trend.get", params)
        return result if result else []

    async def close(self):
        """关闭连接"""
        if self.token:
            try:
                await self._request("user.logout", [])
            except:
                pass
        await self.client.aclose()

