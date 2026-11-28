# assetcheck — 资产清单校验 CLI

对 IT 资产清单（CSV / JSON）做自动化合规校验的命令行工具：Go 1.23，**仅标准库**，无第三方依赖。

对应需求：猿急送 160472「资产清单校验 CLI（Go）」演示实现。

## 校验规则

| 代码 | 级别 | 说明 |
|---|---|---|
| MISSING_FIELD | 错误 | 必填字段（asset_id、name、ip、owner）为空 |
| DUP_ASSET_ID | 错误 | 资产编号重复 |
| BAD_IP | 错误 | IP 不是合法 IPv4 |
| DUP_IP | 错误 | IP 地址重复分配 |
| BAD_MAC | 警告 | MAC 不是合法 MAC-48 格式 |
| IP_OUT_OF_SUBNET | 警告 | 指定 `--subnet` 时 IP 不在任何允许网段内 |
| BAD_DATE | 警告 | 日期不是 YYYY-MM-DD |
| WARRANTY_EXPIRED | 警告 | 保修到期日早于参考日期（`--today`，默认今天） |
| EOL_OS | 警告 | 操作系统已停止支持（Win7/8、WS2008/2012、CentOS 6/7、Ubuntu 16.04/18.04） |
| BAD_STATUS | 警告 | 状态不在 in_use / idle / repair / retired 内 |
| BAD_TYPE | 警告 | 类型不在 server / network / printer / endpoint / other 内 |

退出码：`0` 无错误（警告可存在）／`1` 存在错误／`2` 用法或 IO 错误。

## 运行

```bash
go build -o assetcheck ./cmd/assetcheck
./assetcheck --input sample_assets.csv --today 2026-01-01
./assetcheck --input sample_assets.csv --today 2026-01-01 --subnet 192.168.1.0/24 --json-out report.json
go test ./...
```

输入格式由扩展名决定（`.csv` / `.json`），JSON 为对象数组、键名与 CSV 表头一致：
`asset_id,name,type,ip,mac,os,owner,department,location,purchase_date,warranty_end,status`

## 示例输出（sample_assets.csv，18 行，预置 8 处问题）

```text
资产清单校验报告
总行数: 18
错误数: 4
警告数: 4
错误:
[行 8] asset_id=PC-001 字段=asset_id DUP_ASSET_ID: 资产编号与第 6 行重复
[行 9] asset_id=PC-004 字段=ip DUP_IP: IP 地址与第 6 行重复
[行 10] asset_id=PC-005 字段=ip BAD_IP: IP 地址不是有效的 IPv4 地址
[行 13] asset_id=PC-006 字段=owner MISSING_FIELD: 必填字段 owner 不能为空
警告:
[行 7] asset_id=PC-002 字段=os EOL_OS: 操作系统已停止生命周期支持
[行 11] asset_id=PRN-002 字段=mac BAD_MAC: MAC 地址不是有效的 MAC-48 格式
[行 12] asset_id=SRV-003 字段=warranty_end WARRANTY_EXPIRED: 设备保修已到期
[行 14] asset_id=PC-007 字段=status BAD_STATUS: 状态必须是 in_use、idle、repair 或 retired
```

结构为 Go 标准布局：`cmd/assetcheck` 为适配层（参数、文件 IO、退出码），`internal/asset` 为领域层（模型、规则、报告）。校验逻辑与文件 IO 解耦（`Validate(records, opts)`），规则均有单元测试覆盖。
