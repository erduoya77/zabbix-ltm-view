# Zabbix F5 VS 流量监控系统

## 功能特性

- 选择主机（F5 设备）
- 多选 VS（Virtual Server）
- 选择时间区间
- 折线图展示多个 VS 汇总后的入/出流量

## 技术栈

- 后端：FastAPI
- 数据来源：Zabbix API
- 前端：HTML + ECharts

## 安装

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 配置环境变量：
```bash
cp .env.example .env
# 编辑 .env 文件，填入你的 Zabbix 配置
```

3. 启动服务：
```bash
python main.py
```

或者使用 uvicorn：
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

4. 访问前端页面：
```
http://localhost:8000
```

## 使用说明

1. 在页面选择 F5 主机
2. 勾选需要监控的 VS
3. 选择时间区间
4. 点击查询，查看汇总后的入/出流量折线图

