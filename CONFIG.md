# 配置说明

## 环境变量配置

创建 `.env` 文件（参考 `.env.example`）：

```env
ZABBIX_URL=http://your-zabbix-server/zabbix/api_jsonrpc.php
ZABBIX_USER=your_username
ZABBIX_PASSWORD=your_password
```

### 配置说明

- `ZABBIX_URL`: Zabbix API 的完整 URL，通常是 `http://your-zabbix-server/zabbix/api_jsonrpc.php`
- `ZABBIX_USER`: Zabbix 登录用户名
- `ZABBIX_PASSWORD`: Zabbix 登录密码

## 监控项命名规则

系统会自动识别 F5 VS 流量监控项，支持的命名模式：

### Key 命名格式（标准格式）：
- **入流量**：`bigip.vserver.{VS_NAME}.in.bytes.rate`
- **出流量**：`bigip.vserver.{VS_NAME}.out.bytes.rate`

其中 `{VS_NAME}` 是 VS 的实际名称。

### 示例：
- `bigip.vserver.net.in.bytes.rate` - VS 名称为 `net` 的入流量
- `bigip.vserver.net.out.bytes.rate` - VS 名称为 `net` 的出流量
- `bigip.vserver.web01.in.bytes.rate` - VS 名称为 `web01` 的入流量
- `bigip.vserver.web01.out.bytes.rate` - VS 名称为 `web01` 的出流量

### 方向识别：
- **入流量**：key 中包含 `.in.bytes.rate`
- **出流量**：key 中包含 `.out.bytes.rate`

## 数据查询策略

- **短时间范围（≤7天）**：使用 `history.get` API，获取详细的历史数据
- **长时间范围（>7天）**：使用 `trend.get` API，获取趋势数据（平均值）

## 使用建议

1. **监控项配置**：确保 F5 监控项的 key 或 name 中包含 VS 名称和流量方向标识
2. **权限要求**：Zabbix 用户需要有读取监控项和历史数据的权限
3. **性能优化**：查询长时间范围时，系统会自动使用 trend 数据以提高性能

## 故障排查

### 问题：找不到 VS 监控项
- 检查监控项的 key 或 name 是否包含 VS 相关关键词
- 检查监控项是否包含流量相关关键词（Traffic、Bytes、In、Out 等）
- 查看浏览器控制台的错误信息

### 问题：查询无数据
- 检查选择的时间区间是否有数据
- 检查 Zabbix 中该监控项是否有历史数据
- 检查监控项的状态是否正常（Enabled）

### 问题：VS 名称提取不正确
- 根据实际的监控项命名规则，调整 `extractVSNames` 函数中的正则表达式
- 或者直接修改后端 `main.py` 中的匹配逻辑

