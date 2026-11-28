# paperassist — AI 论文科研助理（文献组织原型）

面向研究者的文献调研助手原型：Python 3.10+，**仅标准库、完全离线、结果确定性**。功能定位是文献的**组织、检索与综述材料准备**（抽取式，不做生成式代写）：

- **检索**：按主题词对本地论文库加权打分检索（标题 ×3 / 关键词 ×2 / 摘要 ×1）
- **比较矩阵**：一键生成 Markdown 对比表（方法 / 数据集 / 关键结果 / 局限）
- **研究简报**：相关文献、方法分布、常用数据集、关键结果、待解决问题（取自各论文局限字段）
- **优先阅读清单**：按被引量（log）与新近程度排序并给出建议理由

摘要后端留有可替换接口（`LLMBackend`），默认抽取式后端离线可用，后续可接大模型做生成式综述。包结构分层：`paperassist/model.py`、`corpus.py`（语料加载）、`search.py`（加权检索）、`brief.py`（矩阵/简报/阅读清单）、`backends.py`（摘要后端）、`cli.py`（命令行适配）。

对应需求：猿急送 160504「AI 论文科研助理」演示实现。`papers.json` 为 8 篇网络入侵检测 / 图学习安全方向的**示例语料**（标题与摘要为演示数据）。

## 运行

```bash
python3 -m paperassist search graph intrusion detection --top 3
python3 -m paperassist matrix
python3 -m paperassist brief open world intrusion detection
python3 -m paperassist reading
python3 -m unittest test_paperassist -v   # 6 个测试
```

## 示例输出（search）

```text
找到 3 篇相关文献。
1. Graph Neural Signals for Practical Intrusion Detection（2024，Secure Networks Workshop）— 匹配分数：18
2. Stress Testing Graph Intrusion Models against Adversarial Flows（2024，Conference on Robust Cyber Systems）— 匹配分数：15
3. Temporal Graph Tracking for Evolving Network Attacks（2023，International Network Defense Forum）— 匹配分数：12
```

## 示例输出（brief 节选）

```text
# 研究简报：open world intrusion detection

## 相关文献（5 篇）
- Open-World Intrusion Detection through Adaptive Rejection（2025，Symposium on Adaptive Security）— Unknown-attack recall increased by 14.7 points while known-class accuracy remained above 91%.
...

## 方法分布
- 图学习：2 篇
- 自监督：1 篇
- 联邦学习：1 篇
- 其他：1 篇
```
