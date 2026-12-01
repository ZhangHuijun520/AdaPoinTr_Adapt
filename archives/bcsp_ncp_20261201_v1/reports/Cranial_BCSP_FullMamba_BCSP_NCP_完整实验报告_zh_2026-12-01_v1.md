# Cranial-BCSP-FullMamba · BCSP-NCP 完整实验报告

**Native Coverage Preservation（原生覆盖保持监督）｜结题版 v1｜2026-12-01（北京时间）**

## 摘要

BCSP-NCP 研究在固定 OASG＋LQI 主干、首次粗结构和解码输入的条件下，能否通过训练监督减少精修对原生正确覆盖的损害。P0 在 C、D 两折的既有预测中发现了明显的覆盖交换。历史 SBC 在 C 折共享切壁 J 的 2 mm 新增覆盖 **12.893 个百分点**，同时流失 **12.574 个百分点**，净增只有 **0.319 个百分点**。P1 原数值准入因既有带域项在历史漂移状态超出梯度上界而停止。经确认的增量预算修订使用保存记录确定共同系数，并通过真实加权图零更新验证。正式实验完成 C／D 两折各四个精修实例及五臂统一评价。

加入 NCP 后，J 区 2 mm 原生覆盖流失在 C／D 折分别减少 **0.248／0.277 个百分点**，3 mm 分别减少 **0.320／0.198 个百分点**。完整 T 臂在 D 折优于原生 N，但 C 折 J P95 增加 **0.565 mm**、J Cover@3 下降 **0.957 个百分点**，两项超出原保护线。联合裁决保留机制证据并收束当前 T 配方。

## 1. 背景与实验目的

前序 OASG＋LQI 提供稳定研究母版。SBC 冻结上游后对自由表面 E 和共享切壁 J 施加带域监督。C 折曾出现原生净收益不足与切壁尾部退化。净覆盖率可能掩盖两类变化：恢复原生未覆盖的区域，同时丢失原生已覆盖的区域。本实验在同一参考面上量化这种交换，再训练一个只惩罚原生已覆盖目标越过固定距离阈值的保持项。

1. **P0 诊断**检验覆盖流失的规模、来源广度和对阈值边缘的敏感性。
2. **P1 数值准入**验证新损失的梯度、两折共同系数、加权计算图与训练参考。
3. **C／D 配对验证**隔离普通续训、SBC 带域、NCP 保持及二者组合，分别考察保持机制能否复现和完整组合能否达到原生几何保护要求。

```mermaid
flowchart LR
    A["P0 覆盖流失诊断"] --> B["P1 原准入失败并冻结"]
    B --> C["增量预算核算与真实加权图"]
    C --> D["630例训练参考冻结"]
    D --> E["C／D 配对训练与五臂评价"]
    E --> F["保持机制复现，完整T收束"]
```

## 2. 数据、对照与测量方法

### 2.1 数据及可训练范围

每折 315 个训练病例，105 个开发病例。每个开发折包括 21 个来源、每来源五类缺损。Native 评价固定 8,192 点输入与 8,192 点密点输出。256 个粗点对应 256 个父槽，每槽产生 32 个密点。训练只更新原生 FC 的四张量，共 442,976 个参数。OASG、LQI、粗结构和 FC 输入均冻结。训练使用缓存的 FC 输入，评价从原生输入执行完整模型。

| 臂 | 训练目标 | 每折更新 |
|---|---|---:|
| N | OASG＋LQI 冻结原生母版 | 0 |
| R | 原粗点与密点对称欧氏 Chamfer，记为 L0 | 780 |
| S | L0 ＋ SBC 带域项 | 780 |
| K | L0 ＋ NCP 保持项 | 780 |
| T | L0 ＋ SBC 带域项 ＋ NCP 保持项 | 780 |

每折四个精修臂从本折 N 独立初始化，恢复冻结初态和 CPU／CUDA／Python／NumPy 起始随机状态，使用同一逐批内容顺序。AdamW 学习率 3×10⁻⁵、β=(0.9, 0.999)、ε=10⁻⁸、权重衰减 0.01，梯度裁剪上限 10。每臂 batch 8、20 个 epoch，780 步、6,240 个有效样本曝光和 60 个按批次合同丢弃的位置。粗点 Chamfer 保留在 L0 中，对冻结粗点分支没有 FC 梯度。SBC 带域为 1–3 mm，λband＝0.00398726344172444。两折 K/T 共用 λNCP＝0.09999999403953552。

### 2.2 NCP 保持目标

对病例 c 的训练目标行 j，令 s 为冻结的归一化到毫米尺度，原生和当前密点最近距离分别为 $d_j^N$、$d_j(\theta)$。对区域 $r\in\{E,J\}$ 和阈值 $t\in\{2,3\}$ mm，固定集合 $M_{r,t}=\{j\in r:s\,d_j^N\le t\}$。每项对集合内行求 $\max(0,d_j(\theta)-t/s)$ 的均值。空项为零，E2、E3、J2、J3 始终等权除以四，再对批次平均。

原生距离、掩码、标签和尺度冻结并脱离计算图。当前预测在阈值以内可以移动，原生未覆盖行可自由获得新覆盖。训练对面积采样后 G 的区内行等权，开发评分对冻结 A1 实际面元面积加权。保持损失的有限权重与采样差异限定了可作出的保护结论。

### 2.3 评价与配对统计

- 使用冻结物理坐标变换。A1 面元到预测点的最近距离用于 E/J Cover@0.5／1／2／3 和面积加权 P95。反向 A2 P95 由预测点到冻结 A2 参考计算，far20 为距离严格大于 20 mm 的密点比例。CD-L1 与距离按 mm，覆盖率差及 far20 差按百分点（pp）。
- 同一 A1 面元对照原生 N。Gain 为原未覆盖、现在覆盖的面积比例，Loss 为原已覆盖、现在失去的面积比例，Retained 为两臂均覆盖的面积比例。分母为整个对应分区面积，Net＝Gain−Loss。P0 另用 0.05 mm 边界带检查稳健流失；训练沿用无额外边界带的原阈值。
- 严重几何定义为密点 E P95＞20 mm 或 J Cover@2＝0。保留新增、挽回与共同严重病例身份。
- 病例内按面积加权，来源内五病例等权，折内 21 来源等权。每折共用冻结的 2,000 次来源级 bootstrap，并计算逐一剔除来源（LOO）。两折分别报告。
- 正式七组比较为 T−N、T−R、T−S、T−K、K−R、R−N、S−R。T−S 和 K−R 分别量化有、无带域监督时加入保持项的增量。T−K 和 S−R 分别检查有、无保持项时的带域增量。

## 3. P0 覆盖流失诊断

试点固定 C 折 train__001__bilateral 和 D 折 train__004__bilateral。两例完成历史评分回放与面元身份、面积守恒和资源核验。1,784 项审计通过，执行 5.859 秒。全量阶段复用两例，补算 208 例共 624 次 N／R／S 密点 A1 距离，合计覆盖 210 例、630 份既有预测与 31,082,074 个面元。按 C 先筛查、通过后处理 D 的顺序执行。全量执行 151.266 秒，独立审计从保存的原子复核 144,786 项。全量 CD、A2 和 far20 采用冻结历史评分，没有新增模型调用或更新。

| 历史 S 相对 N 的密点覆盖（pp） | C 折 | D 折 |
|---|---:|---:|
| J Gain@2 | 12.893 | 11.654 |
| J Loss@2 | 12.574 | 8.698 |
| J Net@2 | +0.319 | +2.957 |
| J RobustLoss@2 | 11.228 | 7.518 |
| J Gain@3 | 6.741 | 7.456 |
| J Loss@3 | 8.099 | 3.577 |
| J Net@3 | −1.359 | +3.879 |
| J RobustLoss@3 | 7.539 | 3.145 |
| E Gain／Loss／Net@2 | 12.730／10.478／+2.252 | 10.067／8.891／+1.176 |

C 折 G2／G3 通过。J Gain@2 的 LOO 最低 12.632 pp，21/21 来源达到 1 pp 下限。21/21 来源同时达到 J Loss@2／@3 的 0.5 pp 下限，两项 RobustLoss 也均超过 0.5 pp。J@2 在原生 N 有覆盖、普通续训 R 与 SBC S 共同失去的面积分别为 C 9.293 pp、D 6.351 pp。原生 J 最差 5% 固定面元的平均距离在 S 下下降（C −0.552 mm、D −1.088 mm）。固定面元集合的平均值可以改善，而当前分布的 P95 仍恶化。

**P0 结论。** 既有结果支持覆盖交换是跨来源且具有实测规模的问题，足以进入监督验证。覆盖集合并集的可实现性、具体梯度成因和可避免流失的大小，仍需要配对训练回答。

## 4. P1 数值准入与训练参考

| 环节 | 核验结果 |
|---|---|
| 隔离 CPU 验证 | 最终 29 项通过，覆盖阈值零项、空集、零距与并列近邻、原 L0 等价及人工 FC 漂移响应。中间人工断言错误地要求互斥 E/J 掩码同时为真，修订为检查逐行唯一分区。 |
| 原 CUDA 请求 | 两折各五批、N/R/S 三状态，30 次 FC、30 个 L0 图、60 次距离 pair、90 次 autograd.grad，0 backward／0 step。历史漂移状态的原带域项出现 11 条 FC 梯度比超限、5 条 P 梯度比超限，可能重叠。损失值比无超限。原请求判失败，状态恢复和失败记录冻结。 |
| 经确认的增量预算修订 | 保留 N 初态的原带域门及 R/S 历史超限。对新增保持项相对 dense CD、以及 T 相对匹配 S 基线的扰动，按 20%／25%／50% 分别约束损失值、FC 梯度及 P 梯度比例，另记录完整合成梯度。C/R、C/S、D/R、D/S 每组要求至少 4/5 批的新增 FC 梯度比达到 2%。 |
| 保存向量 CPU 核算 | 只用 30 组记录求交。共同区间 [0.0926889726, 0.1]，冻结 FP32 λNCP 为 0.0999999940（编码 3dcccccc）。四个漂移组各 5/5 批达到有效性下限，最弱 D/S 组最低约 2.037%。无新增模型、梯度或 CUDA 调用。 |
| 真实加权图 | 6 次 FC、6 个 L0 图、12 次完整加权图梯度调用，0 backward／0 step。核验 12 组加权目标、24 组 FC/P 向量。最大梯度绝对误差 1.993×10⁻⁸，最大相对 L2 误差 6.697×10⁻⁶，最大完整损失绝对误差 1.647×10⁻⁹。状态与 RNG 恢复通过，观测显存分配峰值约 10.09 GiB。 |
| 正式训练参考 | 新物化 550 例，复用 80 例，两折各 315 例。70 次 FC／70 次距离 pair，560 个物理槽扣除 10 个填充槽。独立核验 630 例参考身份、掩码与复用来源，四组掩码空集计数均为零。完整 Native forward、梯度和更新计数均为零。 |

既有带域超限在加入保持项之前已出现。原门在实际漂移条件下正确拒绝准入。增量预算是在观察到原失败后经明确确认的实质性修订，科学目标、带域权重和评估口径沿用。P1 支持固定批次与参数状态上的数值可行性，精度与全训练轨迹的稳定性由后续实验判断。

冻结的整组执行预算为两折共 20 小时，P1 准备与零更新准入另计，日历截止为北京时间 2026-12-02 23:59。正式矩阵的同一 GPU 时段预算为 6 小时，涵盖训练与预测。按阶段保存原始工件、请求和失败回执，避免让失败尝试覆盖正式产物。八臂训练耗时表仅列成功 worker 的实测时间，整组实际成本还包括失败排查、运输、预测、CPU 评分和审计。

## 5. 训练、预测与冻结证据

正式八个实例均完成 780 步，共 **6,240 次优化器更新、49,920 个有效曝光**。训练冻结审计核验同折初态、起始 RNG、完整批序和批次内容键。R 臂无监测性 autograd 调用，S/K/T 每臂各 10 次，独立于优化更新记账。

| 折 | 臂 | 正式训练秒数 | 最终权重字节数 | 最终 checkpoint SHA256 |
|---|---|---|---|---|
| C | R | 447.802 | 163416218 | b1df283985d270b3bc12d246205272af37175e2883915ed6c0f7b984cd9135cf |
| C | S | 453.456 | 163416218 | 31ca8fbfddc8cd5c8071133500e4a6972276559993d9575e96ad30754c21039d |
| C | K | 464.766 | 163416218 | fd32f80bfa9fa96aaa8e76538ae007ac5dad23069944993a01fdcad114d8325f |
| C | T | 471.217 | 163416218 | 754580dcd900accede5acecf84980a728546f96d1da520e7cb35d070bcbc82c0 |
| D | R | 445.858 | 163416218 | a8fb225bdae1e4dac8fde084bdd3dbcde6fd824cd23e21a704fc83b4c7e4304b |
| D | S | 454.284 | 163416218 | 1dc053e872f81090f4d0998fedd75ceee86fc62dde3e267fe1e1a3b649ced593 |
| D | K | 458.689 | 163416218 | d155fd5fa2a4ec6fd751230e51c5560fc3178a556b33b81e84b82c61b8ef6ceb |
| D | T | 469.588 | 163416218 | 2a11af9a004cd1be0adda8ada8fefce23e41f1669886ed383d6efbc97ce02867 |

每折 525 次 Native forward，两折合计 1,050 次，零参数更新。每折归档 530 个成员，包含 525 份预测和五份执行证据，归档及各成员独立核验。五臂 FC 输入、粗点、父槽和 token 索引逐例一致。各臂预测前后模型状态与 RNG 记录相符。每折统一 CPU 评分生成 525 行模型记录、1,050 项粗／密阶段记录及 105 行历史原生一致性回放。审计重算全部七组比较及 21 来源汇总，历史原生回放评分误差为零。联合裁决复核两折审计列出的 28 份评分和执行证据。

## 6. 正式 C／D 两折结果

### 6.1 五臂密点指标

| 折 | 臂 | E Cover@2 % | J Cover@2 % | J Cover@3 % | E P95 mm | J P95 mm | CD-L1 mm | far20 % | 严重例 |
|---|---|---|---|---|---|---|---|---|---|
| C | N | 70.438 | 57.496 | 76.438 | 4.980 | 6.682 | 2.880 | 1.176 | 2 |
| C | R | 71.787 | 53.935 | 72.522 | 5.200 | 7.571 | 2.626 | 1.016 | 2 |
| C | S | 72.691 | 57.815 | 75.080 | 5.078 | 7.329 | 2.641 | 1.032 | 2 |
| C | K | 71.919 | 54.792 | 73.223 | 5.148 | 7.447 | 2.624 | 1.019 | 2 |
| C | T | 72.832 | 58.161 | 75.481 | 5.043 | 7.246 | 2.641 | 1.033 | 2 |
| D | N | 66.260 | 49.428 | 66.802 | 6.088 | 9.222 | 3.045 | 1.719 | 3 |
| D | R | 66.556 | 48.961 | 67.988 | 5.854 | 8.997 | 2.985 | 1.722 | 3 |
| D | S | 67.436 | 52.385 | 70.681 | 5.677 | 8.621 | 2.978 | 1.758 | 3 |
| D | K | 66.570 | 49.291 | 68.192 | 5.853 | 8.995 | 2.987 | 1.720 | 3 |
| D | T | 67.470 | 52.670 | 70.864 | 5.664 | 8.588 | 2.976 | 1.759 | 3 |

### 6.2 覆盖保持效应

| 对比 | 折 | J Loss@2（95% CI） | J Loss@3（95% CI） | J Gain@2 | J Gain@3 | J Net@2 | J Net@3 |
|---|---|---|---|---|---|---|---|
| T−S | C | −0.248 [−0.351, −0.155] | −0.320 [−0.414, −0.243] | +0.098 | +0.082 | +0.346 | +0.402 |
| T−S | D | −0.277 [−0.333, −0.226] | −0.198 [−0.247, −0.145] | +0.009 | −0.015 | +0.285 | +0.183 |
| K−R | C | −0.587 [−0.702, −0.463] | −0.610 [−0.710, −0.507] | +0.270 | +0.092 | +0.857 | +0.702 |
| K−R | D | −0.404 [−0.478, −0.330] | −0.313 [−0.380, −0.239] | −0.075 | −0.108 | +0.330 | +0.205 |

两折、两个训练阈值及两个配对下，J Loss 的来源级区间均在零以下。T−S 的 J Cover@2 收益为 C +0.346 pp、D +0.285 pp。D 折 J Gain@2 只增加 0.008 pp，净改善主要来自流失减少。K−R 在 D 折 J Gain@2／@3 分别下降 0.075／0.108 pp，流失降幅更大，净覆盖仍改善。E 区 Loss 点估计也均下降，效应较小。T−S 在 D 折 E Cover@3 净降约 0.011 pp。

### 6.3 完整 T 臂的收益与保护

| 对比 | C J Cover@2（pp，95% CI） | C J P95（mm） | C CD-L1（mm） | D J Cover@2（pp，95% CI） | D J P95（mm） | D CD-L1（mm） |
|---|---|---|---|---|---|---|
| T−N | +0.665 [−0.885, +2.040] | +0.565 | −0.239 | +3.242 [+2.379, +4.076] | −0.635 | −0.069 |
| T−R | +4.225 [+3.709, +4.762] | −0.325 | +0.015 | +3.709 [+3.286, +4.110] | −0.410 | −0.009 |
| T−S | +0.346 [+0.196, +0.497] | −0.083 | +0.000 | +0.285 [+0.217, +0.360] | −0.034 | −0.001 |
| T−K | +3.369 [+2.977, +3.793] | −0.201 | +0.018 | +3.379 [+3.001, +3.741] | −0.407 | −0.010 |
| K−R | +0.857 [+0.709, +1.009] | −0.124 | −0.003 | +0.330 [+0.240, +0.417] | −0.002 | +0.001 |
| R−N | −3.560 [−5.132, −2.202] | +0.890 | −0.254 | −0.467 [−1.137, +0.233] | −0.225 | −0.060 |
| S−R | +3.879 [+3.436, +4.346] | −0.242 | +0.015 | +3.423 [+3.031, +3.809] | −0.376 | −0.008 |

C 折 T−N 的 J Cover@2 仅提升 0.665 pp，13/21 来源改善，95% 区间跨零，低于旧 SBC 对原生净收益采用的 +2.00 pp 参照。J P95 上升 0.565 mm（原线 ≤+0.25 mm），J Cover@3 下降 0.957 pp（原线 ≥−0.50 pp）。D 折 T−N 的 J Cover@2 提升 3.242 pp，19/21 来源改善，J P95 下降 0.635 mm。D 折通过联合裁决核对的旧保护线。T 在 J@2 仍流失 C 12.326 pp、D 8.421 pp 的原生覆盖。

每折五臂严重病例集合相同。C 折为 053 frontoorbital、107 parietotemporal，D 折为 037 random_1、079 frontoorbital、087 frontoorbital。两折均无新增或挽回。严重病例数不变与局部覆盖、尾部误差变化可以同时出现。

T−R 和 T−K 在两折均明显提高 J Cover@2，但包含带域项的共同贡献。S−R 在两折的 J Cover@2 分别提高 3.879 和 3.423 pp，显示带域项已提供大部分覆盖提升。NCP 在带域背景下的额外贡献应以 T−S 理解。K−R 与 T−S 的效应大小有差别，这里没有单独检验两种监督的交互效应。五臂粗结构逐例固定，正式差异发生于密点输出，现有证据不能进一步指认造成流失或挽回的局部生成过程。

## 7. 出现的问题与证据局限

| 问题 | 影响及处理 |
|---|---|
| 原数值门与漂移状态不匹配 | 历史 R/S 状态已经触及带域梯度上界。保留旧失败，按经确认的增量预算做一次保存向量核算，再独立验证真实加权图。共同可行区间偏窄，D/S 有效性最弱。 |
| R_C 启动链多次受阻 | 依次暴露依赖绑定、隔离源码加载、provider 传递导入、依赖元数据读取及 checkpoint 保存后回读的缺口。v5 已写出初态文件，回读计算哈希时失败，训练计数为零。随后在实际守卫下同时验证初态和最终权重的真实写入／关闭／回读，v6 完成正式 R_C。失败尝试保留，效应比较使用正式成功实例。 |
| 早期回归覆盖不足 | 早期分别检查守卫和保存，未覆盖二者组合。启动回归需连同传递导入、元数据和 checkpoint 完整生命周期验证。数值验证中的人工掩码断言也曾因忽略 E/J 互斥而失败。 |
| 保持目标的覆盖范围有限 | 约束只针对 2／3 mm 原生正集，对阈值内距离、反向误差、密度与拓扑没有直接项。有限权重下原生流失依然较大。现有结果未定位具体父槽、梯度方向或形态变量对 C 折退化的贡献。 |
| 正式晋级规则有缺口 | 已有几何保护线和原生净收益参照。冻结材料未找到 NCP 专属最小 Loss 改善、Gain 非劣界或 T 相对四参照的完整专属数值表。P0 的门面向历史 S−N，不能用于事后判定 T−S。 |
| 泛化范围 | 两折为开发集验证，折间数据与母版条件不同。来源级区间刻画当前训练条件下的来源变异。独立数据、跨种子及临床确认仍缺失，严重几何指标只作研究代理。 |

## 8. 结题裁决

1. **P0 的问题假设成立。** 既有预测确有跨来源的原生覆盖流失，C 折的新覆盖收益被大规模流失抵消。
2. **保持机制在两折开发集复现。** T−S 和 K−R 均显示 J 区 2／3 mm 原生覆盖流失减少。叠加到 SBC 的实际增量较小，预设最小有价值效应与 Gain 非劣仍未裁决。
3. **完整 T 臂收束。** C 折低于原生净收益参照并触及两条旧保护线，D 折的提升无法改变逐折判定。本轮保留机制发现、全部对照和失败证据，当前配方不晋级。本报告基于冻结证据，未新增训练、预测、评分或病例分析。

## 9. 主要证据

- [P0 修订计划](BCSP-NCP-P0_原生覆盖恢复与流失诊断_正式实验计划_2026-11-30_v2.md) · SHA256 `4b014c3fa1d770eb328f77b082b9e0de8b441e2d43cd7545c926b365ec2b44de`
- [P0 试点正式审计](bcsp_ncp_p0_20261130_v2/pilot2_post_freeze_audit_v1/formal_pilot2_freeze_receipt_v1.json) · SHA256 `b64ac62fe74979b408618b747866152baaa2d47aa2ad7133977a9adc6dd55784`
- [P0 全量正式审计](bcsp_ncp_p0_20261130_v2/full_post_freeze_audit_v1/formal_full_freeze_receipt_v1.json) · SHA256 `b9cf8c45ddb31188d11001828952be0277365ee134f95a2447ac85b04213c12c`
- [P0 全量独立科学汇总](bcsp_ncp_p0_20261130_v2/full_post_freeze_audit_v1/independent_scientific_summary_v1.json) · SHA256 `e5a30bbb8af85ff6256c71db90041a2f79260599549550c8029350068d085c40`
- [保持目标与时间锁](bcsp_ncp_p0_20261130_v2/p1_target_time_lock_v1/NCP_保持目标与整组时间边界锁定_v1.md) · SHA256 `0a47cfc07ae4b72fdf185b12e4644ce0852a083ad23e787ff865cbdad075599e`
- [P1 隔离 CPU 验证](bcsp_ncp_p0_20261130_v2/p1_isolated_cpu_v1/manual_CPU_v3/CPU_contract_receipt_v1.json) · SHA256 `00096f117d1504521279b782718974dcb0c95706db9028e20a66c361f58609b2`
- [P1 原失败冻结](bcsp_ncp_p0_20261130_v2/p1_cuda_preparation_v1/post_CUDA_failure_freeze_audit_v1/formal_failure_audit_and_attribution_summary_v1.json) · SHA256 `ebd3f0aa561b1704cd0ce62646d16a4ede2a8b4c71884e4047efb7f6a2377b1b`
- [P1 增量预算修订确认](bcsp_ncp_p0_20261130_v2/p1_cuda_preparation_v1/incremental_budget_amendment_v1/accepted_incremental_budget_amendment_v1.json) · SHA256 `a9df643882ced15e5ffb9b8fea37346bf7c8a35f6424c1b68efb1c9a41000692`
- [P1 保存向量独立核算](bcsp_ncp_p0_20261130_v2/p1_cuda_preparation_v1/incremental_budget_amendment_v1/post_CPU_freeze_audit_v1/formal_CPU_freeze_audit_receipt_v1.json) · SHA256 `4260f8050add35e6c820e29ecb8859c38db0bd60d3def96cacac269ecf50bcf9`
- [P1 真实加权图审计](bcsp_ncp_p0_20261130_v2/p1_cuda_preparation_v1/weighted_graph_preparation_v1/post_CUDA_freeze_audit_v1/formal_weighted_CUDA_freeze_audit_receipt_v1.json) · SHA256 `d8411ce9243f125fc94ce5308950cf8d78f17d73b3c6e77719e96957498b53af`
- [630例参考物化审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/reference550_materialization_preparation_v1/post_materialization_freeze_audit_v1/formal_materialization_freeze_receipt_v1.json) · SHA256 `ac883c296e6fcdabf9fffa94acfe98fcff29af4115128aac95f52a594af78a7e`
- [两折共用训练合同](bcsp_ncp_p0_20261130_v2/training_preparation_v1/NCP_twofold_shared_training_contract_v1.json) · SHA256 `dbb202857f117b978acbd87fab0760f1b95586c6c68804bdc9fdd115d813dbee`
- [R_C v5 双路径工程失败核查](bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/metadata_binding_revision_v5/post_training_failure_checkpoint_audit_v5/checkpoint_IO_review_zh.md) · SHA256 `ddf187525c5138f319d7eaf20a42538bb318cbf5cc0c9a65e869fbfc6cfca46e`
- [K_C 正式训练审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/k_c_pair_preparation_v1/post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json) · SHA256 `ad8b6dd791fdd91f04f956e0672ff769574951e2d48194c0911d8ecfa0586ea8`
- [K_D 正式训练审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/k_d_pair_preparation_v1/post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json) · SHA256 `6cda246d163074b926c4f56be829f3d1be4bf9e34a40d27f88dc7835a152b050`
- [R_C 正式训练审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/checkpoint_readback_revision_v6/post_training_freeze_audit_v6/formal_post_training_freeze_receipt_v6.json) · SHA256 `0279060e4e1ae143682707cda4d34baea5385fdcb940aaec6b932d38acb9b663`
- [R_D 正式训练审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_d_preparation_v1/post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json) · SHA256 `c58c873c984cc75df37c11140894837fff495b5592e551cbf9e1a724fad8137c`
- [S_C 正式训练审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/s_c_pair_preparation_v1/post_training_freeze_audit_v1/verified_attempt_v2/formal_post_training_freeze_receipt_v1.json) · SHA256 `2133659dc76744fc152cc9a7f872249e19e114754258ccf44621de2afb379fd5`
- [S_D 正式训练审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/s_d_pair_preparation_v1/post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json) · SHA256 `2d19faf78ab99a75f1abef5cf149abc766b4ff488b6dbebb9b48d21185a6f55b`
- [T_C 正式训练审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/t_c_pair_preparation_v1/post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json) · SHA256 `b5c6916cba8bb938eb9db56c871f4fea75d2cb339c52f3050958783892ba676c`
- [T_D 正式训练审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/t_d_pair_preparation_v1/post_training_freeze_audit_v1/formal_post_training_freeze_receipt_v1.json) · SHA256 `078b31917bb2e2e6d726835a4238145b94dd13949cd42733a928dc6d728210b3`
- [C 折预测审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/c_native525_preparation_v1/post_prediction_freeze_audit_v1/formal_post_prediction_freeze_receipt_v1.json) · SHA256 `713142422b3c1dbf7dfee2ceadb6c2288e52982e60e1a7c37acdfc45b5f1543e`
- [D 折预测审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/d_native525_preparation_v1/post_prediction_freeze_audit_v1/formal_post_prediction_freeze_receipt_v1.json) · SHA256 `bfb6ef3cb9829e67192f702286b5abe9e1c39a928314cfb26a89825649915641`
- [C 折评分审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/c_native525_preparation_v1/cpu_scoring_preparation_v1/post_score_freeze_audit_v1/formal_post_score_freeze_receipt_v1.json) · SHA256 `2e821b20b43a9dadf36161f5a3272517848fe585d939af8a980062054d695959`
- [D 折评分审计](bcsp_ncp_p0_20261130_v2/training_preparation_v1/d_native525_preparation_v1/cpu_scoring_preparation_v1/post_score_freeze_audit_v1/formal_post_score_freeze_receipt_v1.json) · SHA256 `01ca0d4fdfaced7b1bd5b7b23c46f60bbf3e7ba1760410230f9be58eac58d900`
- [C／D 联合裁决](bcsp_ncp_p0_20261130_v2/training_preparation_v1/BCSP_NCP_CD_联合裁决与去留记录_zh_v1.md) · SHA256 `8ce87db3ec9800475498397756daefda9a8c18966378316e054c89ff3791e4d4`
- [SBC 原保护线 §9](BCSP-SBC_阶段隔离分区带域覆盖监督_正式实验计划_2026-11-28_v2.md) · SHA256 `1ef1cfc23a49d5ef2438af0c3d1814826c6d6c16cbe5f782dde90d8bdd36fd02`

