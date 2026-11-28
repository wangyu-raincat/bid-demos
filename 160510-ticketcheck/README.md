# ticketcheck — 操作票唱票智能校核（核心引擎原型）

电力操作票的智能校核原型：Python 3.10+，**仅标准库**。完整产品形态为「微信小程序 + 大模型结构化 + 语音唱票」，本原型实现其中的**核心校核引擎**：

1. **结构化解析**：纸质格式操作票文本 → 结构化步骤（设备 + 动作）
2. **规则校核**：按电气安全操作规则检查顺序与安全措施
3. **唱票复诵核对**：把复诵文本与票面步骤逐项对齐，报漏项 / 错序 / 错设备 / 错动作

对应需求：猿急送 160510「操作票唱票智能校核工具」演示实现。

## 校核规则

| 代码 | 说明 |
|---|---|
| R1_ORDER_OPEN | 拉开隔离开关前未先拉开对应断路器（同编号配对） |
| R1_ORDER_CLOSE | 合上断路器前未先合上对应隔离开关 |
| R2_GROUND_NO_VERIFY | 装设接地线 / 合接地刀闸前未在同设备族验电 |
| R3_DUPLICATE | 同设备同动作重复出现 |
| R4_MISSING_SAFETY | 许可开工前缺少验电或接地措施 |
| R5_UNKNOWN_DEVICE | 步骤设备不在票面设备清单中 |

复诵核对问题代码：MISMATCH_DEVICE / MISMATCH_ACTION / MISSING_STEP / EXTRA_STEP。

## 运行

```bash
python3 -m ticketcheck check samples/ticket_ok.txt        # 正确票：0 违规，退出码 0
python3 -m ticketcheck check samples/ticket_bad.txt       # 错误票：5 项违规，退出码 1
python3 -m ticketcheck readback samples/ticket_ok.txt samples/readback_bad.txt
python3 -m unittest test_ticketcheck -v                   # 5 个测试
```

票面格式：首三行为 `操作票编号：` / `操作任务：` / `设备清单：`，其后每行一步 `序号. 步骤文本`，步骤含一个设备名与一个动作（拉开 / 合上 / 检查 / 验电 / 装设接地线 / 拆除接地线 / 挂牌 / 摘牌），可含 `许可开工` 标记步。

## 示例输出（ticket_bad.txt）

```text
校核结果：
  [R1_ORDER_OPEN] 步骤1：步骤1拉开隔离开关“1011隔离开关”前，未先拉开对应断路器“101断路器”。
  [R3_DUPLICATE] 步骤3：步骤3重复执行“拉开101断路器”。
  [R2_GROUND_NO_VERIFY] 步骤4：步骤4执行接地操作“合上1013接地刀闸”前，未在同一设备或设备族上验电。
  [R5_UNKNOWN_DEVICE] 步骤5：步骤5使用的设备“102断路器”不在设备清单中。
  [R4_MISSING_SAFETY] 步骤6：许可开工步骤6前缺少安全措施：验电。
共发现5项违规。
```

## 示例输出（复诵核对，预置错设备 + 漏项各一处）

```text
复诵问题：
  [MISMATCH_DEVICE] 第1项设备不一致：应为“101断路器”，复诵为“102断路器”。
  [MISSING_STEP] 第4项复诵缺失，应为“验电1013接地刀闸”。
汇总：票面步骤6项，匹配4项，问题2项。
```

包结构分层：`ticketcheck/model.py`（数据模型）、`parser.py`（票面解析）、`rules.py`（安全规则）、`readback.py`（复诵核对）、`cli.py`（命令行适配）。规则以代码内规则函数实现，可按场站规程扩展（新增规则 = 新增一个检查函数并注册）；大模型结构化层可替换当前文本解析器，接口即 `parse_ticket` 的输出结构。
