# Cranial-BCSP-FullMamba · BCSP-LGCS-P0
## 薄层表面邻域保真度审查（Surface Neighborhood Fidelity Audit）

- 日期：2026-11-29（项目北京时间口径）
- 版本：v1.0；状态：`PROPOSED_SPEC_HOLD`（拟议规格，尚未执行、尚未正式注册）
- 研究基座：冻结 OASG＋LQI（不是 CISC/RBSS/EJTC/SBC 的派生候选）
- 研究性质：训练来源上的零优化器更新、原生运行时审计与离线几何机制检验
- 唯一交付：是否具备设计 LGCS 网络模块的前置证据。**不训练 LGCS，不新增网络参数，不修改 OASG 权重，不进行候选模型精度排名。**
- 原探索截止：2026-11-30 23:59（北京时间）。到时未完成则记录 HOLD/STOP，不自动延期；任何后续正式训练需要单独规格与批准。

> 本文的阈值、样本预算、诊断算法是拟议的预注册研究决策，不是历史实测值、最优超参数或临床标准。报告和重点论文已经查阅，真实服务器源码、原始体素、逐面索引、checkpoint、设备及底层回执未在撰写时独立核验。不能把本文当作已通过的执行回执。P0 通过只授权设计一个候选规格，不授权训练，也不证明 LGCS 能改善补全。

## 0. 执行摘要

本轮不从“双骨板感知 Mamba 应该有效”出发，而是检验三个必要条件：

1. **现象存在**：真实 OASG 编码器局部算子所消费的邻接中，是否反复出现物理距离近、残骨离散表面路径远，且具有对向表面证据的连接？
2. **可选择性操纵**：仅使用冻结的残骨 8192 点，能否可靠地估计局部表面方向，并在保持中心、候选邻居、有效样本数及原生分支不变的条件下，比各向同性权重更选择性地降低上述连接的相对聚合质量？
3. **任务相关性**：上述现象及操纵是否也出现在靠近真实共享切壁的观测邻域中？它与原生 Q/Dense 的几何误差关系如何？相关性只作观察，不能证明因果。

采用 Fold D 的 63 个训练来源。预先固定两个各 15 例、互斥来源的训练诊断组（每组五类各 3 例）；先 P0a 工程核验与合成几何单测，再 P0b 首组，全部通过才 P0c 第二组确认。至多 30 个真实病例、至多 34 次完整 Native forward（30 个病例各 1 次＋首两病例各 2 次身份复核），0 loss、0 backward、0 optimizer step。优先使用已存在的严格绑定历史原生预测和真实邻域 trace，若满足身份可少执行 forward；不得用重新构造的 KNN 替代实际邻接。

本轮的“L”仅是离线方向权重，不是新模型；“C”仅是离线匹配各向同性权重；“R”仅指实际原生邻接/冻结母版。没有 L/C 网络 forward，不得生成虚假的 L−R E P95 或 J Cover@2 等补全精度结果。

```mermaid
flowchart TD
  A[冻结母版、源码、Fold D 训练来源清单] --> B[固定 15+15 病例与配置]
  B --> C[原生 Native trace: 真实邻接/中心/行身份/Q/P]
  B --> D[D-only 8192 点: 法向估计与离线权重 C/L]
  B --> E[独立 CPU 几何参考: D 暴露面/图/面身份]
  C --> F[原生边集合]
  D --> G[方向可靠性/ESS 匹配]
  E --> H[图绕行/对向骨内连接标签]
  F --> I[合并只读诊断]
  G --> I
  H --> I
  I --> J[切壁附近支持、原生误差描述、资源审查]
  J --> K{首组全部通过?}
  K -- 否 --> X[停止或证据 HOLD]
  K -- 是 --> M[第二组同规格确认]
  M --> N{全部通过?}
  N -- 否 --> X
  N -- 是 --> P[LGCS_DESIGN_READY_ONLY]
  P --> Q[另立 R/C/L 正式规格，不自动训练]
```

## 1. 历史依据与需要证伪的假设

### 1.1 现有事实（项目报告层级证据）

| 实验 | 报告中支持的结论 | 对 P0 的约束 |
|---|---|---|
| OASG-SF（11-25） | C/D seed1、D seed2、固定 D2 权重 SkullFix：密 E P95 B→A 为 11.61→4.98、10.83→5.06、9.03→6.09、10.00→4.94 mm，四组 6/6 门通过 | 保留现有主线；不把新的几何合理性当作改进效果 |
| OASG D2 037 random_1 | A 粗 E P95 38.70 mm、粗质心 29.37 mm、回转半径比 0.64；密 E P95 30.03 mm，而密 far20 仅 0.17% | 欠覆盖不等于离群；尚无证据将其归因于骨板混叠 |
| SCQ-FV（11-24） | F 的 C/D E P95 差为 −3.654/+0.660 mm，J 覆盖 +8.031/+5.476 pp；D 反向 A2 P95 +5.154 mm，6 例新增严重；固定权重 6 例错配对空间对应敏感 | 空间对应可用不代表净收益，避免后置 Q 修正 |
| PCAT/FCSP（11-19~21） | 固定 G2 粗结构的 B1−B0 E 恢复增量仅 C +0.226、D +0.350 pp，原生保护失败；PCAT 未支持共同的多父重叠假说 | 不能假设固定粗结构就能解决密点问题 |
| CISC（11-26） | D 切壁条件 I−U J 覆盖 −5.78 pp；支持可读出但生成效果失败 | 几何信息可辨识不等于模型能利用 |
| RBSS（11-27） | 镜像配对有效；S−R E P95 +0.9637 mm、J P95 +1.898 mm；原冷路径约 6.3 倍；FAIL_STOP | 不改变扫描顺序；完整冷路径成本必须单列 |
| EJTC（11-28） | J−R/T 的 J 覆盖 +3.2929/+4.2842 pp；J−T 粗 far20 +0.390625 pp、E 覆盖 −0.877242 pp；FAIL_STOP | 监督有收益仍可能破坏其他表面 |
| SBC（11-29） | 固定 Q/FC 输入，D S−N J 覆盖 +2.956697 pp，C +0.318854 pp，C J P95 +0.647669 mm、J Cover@3 −1.358570 pp；两折 S−B 分别 +1.638362/+1.754211 pp；跨条件未通过 | 不再扫描 SBC；几何分布权衡不等于已证实 Encoder 信息损失 |

历史结果使用不同母版、随机流、loss 或实验干预，不作跨实验配对排名。C/D 开发来源已大量曝光，不能继续用其误差选择参数、候选中心或病例。本轮不能宣称存在“首次局部特征信息混叠导致 037 失效”的既定事实。

### 1.2 假设、操作定义、反证条件

- H1（邻域暴露）：在一个预先按源码规则确定的编码器局部聚合调用中，实际非自环邻接存在可观的、重复的“骨内对向表面图绕行”代理。若比例低、不能可靠分类或仅孤立病例出现，不支持本轮薄层动机。
- H2（几何可用）：D-only 双尺度方向估计在具有可靠参考的局部表面上有足够覆盖率与方向精度；对向表面相对于图局部连续邻接能够被选择性降权，且不是简单缩小邻域。若方向不可靠、C/L 有效邻域无法匹配、或者同表面/切壁支持受到损害，停止。
- H3（任务相关性前置）：近共享切壁的真实观测中心也存在非微小、可操纵的上述现象；并非只在远离缺损的完好骨区。与原生误差的相关分析为辅助描述，不承担因果裁决。
- H4（成本与可复现性）：仅基于点云的方向及权重路径不需要图、体素、G、训练标签或 GPU 外部在线拟合；在第二组不同来源复用完全相同规则。CPU 离线图审计成本不等于候选部署成本。

本研究的反证范围是“指定母版、指定实际邻接、冻结 V1 点数、当前方向估计与权重规格”。不能否定所有法向、测地距离、层间建模或 Mamba 设计。P0 中既不能证明模型性能会改善，也不能证明原生网络已经丢失信息。必须保留“跨表面信息可能对厚度和切壁有益”的反假设。

## 2. 文献核查与原创性边界（截至 2026-11-29）

本节聚焦用户清单中与局部几何、颅骨薄层结构直接相关的论文，并补充高度相关的 2026 工作；并非 91 篇逐篇系统综述。标注证据层次，摘要未报告的实现不作推断。可用源见末尾索引。

| 文献 | 核验层次 | 与 P0 的关系及边界 |
|---|---|---|
| Wodzinski 等，High-Resolution Cranial Defect Reconstruction by Iterative, Low-Resolution, Point Cloud Completion Transformers，MICCAI 2023 [L1] | 公开摘要/会议题录 | 支持颅骨点集多分辨率研究动机；不是本 BCSP V1 完整骨块协议，不能直接比较精度 |
| Thickness and Design Features of Clinical Cranial Implants，2024 [L2] | PubMed 摘要 | 临床植入体厚度和边缘设计重要；不能将缺失骨块自然厚度等同于设计植入体厚度 |
| SkullBreak/SkullFix 数据集 [L3] | 发布论文链接及项目原报告 | 支持合成缺损基准；患者级独立性需单独核验 |
| AutoImplant 2021 overview，2023 [L4] | PubMed 摘要 | 说明临床可用性和计算效率需要独立考察 |
| Plausible but Unimplantable，2026-10 [L5] | arXiv 摘要，预印本 | 指出所测试点密度下厚度难以从预测点读出；不能外推至所有点云或本 BCSP 的真实临床表现 |
| CompletionMamba，TIP 2025 [L6] | 用户提供全文，第4–5页 §III-A | Local Mamba 使用欧氏 KNN；Shape-aware Mamba 融合全局形状；Seed Generator 以观测坐标残差生成缺失点。一般 Local-Global Mamba 和坐标锚残差均已有先例 |
| Mamba3D，ACM MM 2024 [L7] | 官方题录及公开摘要 | 局部几何增强和双向 SSM 已有先例 |
| Hierarchical Feature Learning for Medical Point Clouds via State Space Model，MICCAI 2025 [L8] | 会议页面/公开评述 | 医学点云层级与嵌套结构、扫描策略已有研究；不是当前 BCSP 补全任务 |
| FusionMamba，Information Fusion 2026 [L9] | 出版摘要/题录 | 局部几何与全局上下文联合建模已存在；不能仅靠双分支主张原创性 |
| BuildingComSSSM，2026 [L10] | 出版摘要 | 面向任务几何的 Mamba 补全已有先例 |
| A multi-space consistency learning framework，2026 在线 [L11] | 出版摘要 | 局部 Patch 表达、结构传播图及全局排序已有研究 |
| Manifold-Aware Point Cloud Completion via Geodesic-Attentive Hierarchical Feature Learning，IJCAI 2026 [L12] | 官方论文页面/公开文本摘要 | 直接针对欧氏邻域的曲面捷径，包含测地邻域、关系注意力及位置编码。是 LGCS 最重要的近邻工作之一，不能宣称首次发现该问题或首次引入测地约束 |
| Geometry-Consistent Robust Learning for Sparse Point Cloud Reconstruction，Computers & Graphics 2026 [L13] | 出版摘要/预览 | 薄结构及近邻表面受各向同性邻域影响，研究各向异性方向；任务为神经隐式重建，不直接证明当前点云补全有效 |
| Density-Aware Multi-Level Geometry Enhancement for Mamba-Based Point Cloud Classification，2026-09 [L14] | 官方全文页面的摘要/方法概述 | 支持在序列化之前增强局部 Token 的研究方向；分类不是补全 |
| ORE-Mamba，2026-11-09 [L15] | PubMed/PMC 摘要与方法概述 | 几何分支 LGAM 结合欧氏局部关系和双向 SSM；通用局部几何—全局传播不是新概念 |
| OmniMamba、DyReMamba（2026）[L16–17] | 出版摘要 | 细粒度局部表示、序列重排均已有研究；RBSS 负结果使本轮不改扫描顺序 |

**原创性边界：** 即使 P0 阳性，也只能支撑“在指定颅骨完整边界表示中，实际局部邻接存在可复现的骨内对向表面绕行代理，且 D-only 方向权重能够选择性地改变其聚合支持”。后续候选的潜在差异是保留原空间关系、对薄层表面连续性额外编码、接入观测锚定的无全局 Attention Mamba 补全；不主张发明 PCA 法向、测地距离、各向异性核、局部全局融合，也不主张已识别解剖内外板或板障组织。对照 IJCAI 2026 的测地方法需在后续论文归因阶段完成，P0 的参考图只是测量工具，不是网络模块。

## 3. 不可变数据、母版、病例选择与权限

### 3.1 BCSP-GeoV1 合同

- 输入 $X=\partial D$ 的 8192 个物理面积加权暴露面采样点；输出目标 $\partial G=E_G\cup J_G$ 的 8192 点。$D$ 为残骨实体，$G$ 为被切除实体骨块，$J_G$ 是共享切壁面而非 rim 线。另记 $J_D$ 为 D 上与 G 六邻接共享的对应切壁面，其余 D 暴露面记 $E_D$。两套分区不能混用。
- 原 V1 点序、采样种子/方式、体素掩码、暴露面身份、NRRD 仿射和 D-only 归一化全部不改。坐标在计算参考图、PCA 距离和评分时转换到冻结世界 mm。使用真实仿射 $x=A v+b$，不得将非轴向/非各向同性情形简化为固定 voxel spacing。
- 输入仅为有序 8192×3 float32 原生张量及原必要坐标元数据；不添加体素法向、J 标签、GT、密集扫描、完整骨或额外点作为网络输入。图、面、D/G 相邻关系仅供独立 CPU 诊断，不能计算候选权重。
- SkullBreak 84 来源×5=420；D 训练 63 来源315例，D 开发21来源105例；C/D 训练来源重叠42，开发互斥。本轮只访问 D 训练清单。禁止读取 C/D 开发评分、SkullFix、MUG500+、封存测试等以决定 P0。
- D 训练数据中的某些来源可能在 C 开发出现；它们在本轮仍按 D 训练身份使用，禁止读取其 C 开发预测或误差。两个 P0 组来源互斥并不意味着独立测试数据，两组均参与过 D 母版训练。

### 3.2 冻结母版

仅使用 OASG-SF Fold D、A 臂、model seed `2026112102`、coarse head seed `2026112402`、step3900 的冻结权重。原因：该母版此前预定用于 SkullFix 迁移，不根据本轮历史误差重新选优。预期总参数 39,907,012；256 观测锚及 Q，32 子点/父槽，8192 dense。

核验真实 checkpoint、源码 commit（或完整树 SHA256）、配置、历史冻结索引、模型键和 buffer；strict load 禁止缺失/额外键。真实代码必须确认 `grouper`、FPS、局部图算子、Mamba 入口、OASG 和 LQI 的实际消费者。报告记载 8192→512→256 的 FPS 流程以及保留几何 KNN/MLP/max 局部图；**并未给出本轮实际所有邻居张量和邻域 K，故不得预填。**

同时做只读有效 loss 审计：OASG 原报告描述 coarse+dense CD；EJTC 有 `loss_sparse=0`、`fine_coverage_weight=1` 等有效配置；SBC 桥接 L0 含冻结 Q 的 CD 常数。三者不能互证历史源码细节。记录母版实际 loss 文件、系数及日志证据；若缺失，记 `LOSS_AUDIT_HOLD_FOR_FUTURE_TRAINING`。P0 本身无 loss/反传；只要母版/前向身份明确，该缺口不阻止几何只读审查，但必须阻止后续正式训练授权。

### 3.3 预选病例（禁止挑选失败病例）

由经核验的 Fold D 训练来源清单生成两组：A（pilot）和 B（confirmation），各 15 个互异来源，各五类缺损 3 个；总共 30 个不同来源，每个来源只取 1 个病例。固定缺损类别顺序 `bilateral, frontoorbital, parietotemporal, random_1, random_2`（实际键名以原 manifest 校验映射）。不人为选 037、093、046，也不依据已知误差排除它们；只有确定性抽样抽中才纳入。

确定性算法（不依赖平台 RNG 实现）：对全部 63 个来源的规范化 ID（保留原前导零、UTF-8）计算 SHA256(`LGCS-P0-v1|2026112901|`+source_id)，按十六进制摘要升序、ID 为并列次键排序。取前30，顺序位置 0–14 为 A，15–29 为 B；各组内第 `i` 个来源使用 `types[i % 5]`。生成两个名单、manifest 内容哈希、来源排除清单及配置哈希，先冻结再读取任何局部指标。若缺原始病例或身份不一致不补抽，记 DATA_HOLD。B 组的具体几何结果不得在 A 组裁决前读取。

可选历史病例研究不属于本计划；不得用开发失败病例补足本轮样本数。原生误差只对这30例训练病例在几何结果冻结后离线评分；存在训练内乐观偏差。

### 3.4 分离三种运输包与执行权限

| 包 | 内容 | 使用者 | 禁止 |
|---|---|---|---|
| X-native | 输入点、有序 ID、D-only 变换、模型配置 | GPU trace/点云权重 | G、A1/A2、面 ID、D/G 体素、J 标签 |
| D-ref | 原始 D mask、仿射、V1 行—暴露面绑定；必要的 G mask 仅作独立 J_D 标签 | CPU 离线几何参考 | 输入给模型或点云权重函数 |
| G-score | G、A1/A2 及面积、E/J 标签 | CPU 原生误差评分 | 候选参数、中心选择、前向输入 |

流程：X-native trace/权重文件先冻结 → CPU reference 独立冻结 → 按 case ID/输入哈希/行索引只读连接 → 最后允许 G-score。J_D 仅在参考侧六邻接判断；所有方向权重禁止依赖它。正式训练（如果未来批准）只能使用 X-native 的几何信息。

## 4. P0a：真实邻域捕获与身份准入

### 4.1 先审源码，不看病例结果

列出从输入到第一层全局 Mamba 之前的所有实际局部聚合调用（含动态图、采样、gather、相对坐标、MLP、pool）。静态记录模块路径、执行序号、输入/输出 shape、邻域生成空间（XYZ 或 feature-space）、供体集合、K、索引语义、padding/self 策略、聚合形式、是否直接消费原始点，以及后续是否重用该邻域。区分名称含 attention 的局部几何图和真实内容注意力，不靠模块名判断。

**主审查调用选择规则：** 在真实计算执行顺序中，选取进入第一全局 SSM 之前的第一个使用物理点坐标产生局部邻接、且邻域 gather 后实际发生局部特征聚合、中心及供体均可经明确索引追溯到原8192输入行的非平凡调用（至少有4个有效非自环供体/中心的预期结构）。不要求它是512或256层，必须记录实际位置。若不存在或无法追溯，`INTERFACE_HOLD`，不通过临时改造网络创造候选阶段。其他调用仅作描述（如 512→256）；不得因其中某阶段捷径比例更高而替代主调用。若在同一执行序号出现并列，以实际代码调用顺序为准。

对于纯 feature-space 邻接，可在次要分析中记录其空间投影，但不得称它为欧氏 KNN。若某中心不是原始采样行而是均值/插值坐标，不得用最近原点猜测面身份；该调用不能作为主调用。辅助统计只能记录真实来源支撑集合，不为虚拟中心强行赋一个面 ID。

### 4.2 运行时捕获最小合同

对实际索引生成函数及实际 gather 消费者做无副作用 hook/只读 trace；不返回替换张量。对每条中心—供体边同时保存：

```text
case_id, X_sha256, stage_id, call_ordinal,
center_slot, donor_slot, center_input_row, donor_input_row,
center_xyz_normalized, donor_xyz_normalized,
valid_mask, padding_mask, self_mask, duplicate_mask,
native_rank, native_index_dtype, native_tensor_shape,
actual_gather_sha256, coordinate_frame_id
```

同时保存 FPS 各级的真实 parent index、Memory F/S 顺序哈希、Q、P（可选 Z/H 仅必要时），记录参数、buffer、Python/NumPy/Torch CPU/CUDA RNG 前后哈希。真实 gather 特征可抽查验证，不需要导出整个模型所有中间张量。

- `idx512`、`idx256_in512` 等是逻辑名，必须以真实算子核对；若两级为子集映射，则 `idx256_in8192=idx512[idx256_in512]`。不准从浮点坐标近邻重建原行 ID。
- 对 trace 的 gather 值、实际 consumer 中位置及索引进行逐边验证；原行映射 100% 一致，不能仅核对形状。若具有不可见 CUDA 内核，需要在不改变运算语义的边界导出其真实索引；无法导出就 HOLD。
- 自环按**行身份**判断而非坐标距离；相同坐标的不同输入行保留记录，几何分类中零/近零物理距离归 unknown。padding 排除；同一中心重复供体边须记录：主统计只对唯一真实供体行计一次（保留第一次原秩），并同时披露重复边的实际消费比例及按原多重性计算的敏感性结果。若重复比例>5% 或重复机制不明，HOLD，不能把去重统计冒充实际权重。
- 本计划的离线权重以去重后的实际非自环集合为测量对象，不声称复现原 max pooling 或图聚合计算。主集合为空的中心不删除，记录空邻域/unknown。

### 4.3 原生等价性与运行预算

使用 A 组名单前两例（无额外选择）。每例 1 次无 hook 原生、2 次相同输入的 hook forward；其中首个 hook 是该例正式 trace；因此总预算 30+4=34 个完整 forward。另可用现有同身份、同配置历史 trace 替换对应调用；不额外补跑。先完成这两例检查，再处理 A 组其余病例。所有调用 `model.eval()`、`torch.inference_mode()`、batch1、FP32、AMP/TF32 off，禁增强、BNCal、注册 optimizer、loss、backward、step、精修、重新训练或 GT 配准。

以相同设备/driver/软件版本为优先。所有参数和 buffer 前后逐字节一致；RNG 不得被 hook 消耗（若原生本身随机，须先记录并恢复固定 RNG，仍不能稳定回放则 HOLD）。索引/中心/点顺序精确相同，Q/P 首先要求逐字节一致；仅在浮点后端已记录的非确定性情况下允许固定逐元素 `atol=1e-6, rtol=1e-5`（归一化坐标）且最大世界点位移≤0.001 mm，不能通过 Chamfer 接近掩盖顺序错配。任何超限拒绝进入正式诊断。设备变化需在运行前记录差异，不在看到几何结果后接受偏离。

### 4.4 软件单元测试（仅人工几何，非患者数据）

| 单测 | 应验证内容 |
|---|---|
| 单平面点阵、同面两采样点 | 方向稳定；图局部路径短；不误标骨内对向层 |
| 闭合薄盒/双平面由切壁连接 | 跨厚度相对面存在图绕行；骨内弦成立；邻近侧壁的短路径不能标为强绕行 |
| 两个彼此接近但不相连的盒 | 不能把图不可达直接当无限测地距离；组件未知/空气间隙单列 |
| U 形薄片或相邻折面 | 欧氏近、图远可以来自曲率或折叠，不自动成为骨内对向层 |
| 斜仿射/各向异性 voxel | 物理面积、距离、法向与共享边权正确 |
| 对角接触、非流形边、FOV 边界 | 不跨不确定边建立强标签；unknown 保留 |
| 重复点、零距离、等距并列 | 确定性索引/归约、不 NaN、不静默去除样本 |
| 两尺度 PCA 退化/球面/混合平行层 | 不把高平面性等同单层可靠；回退正确 |
| C/L 核相同（rho=0 或 beta=0） | 权重逐元素一致，ESS 差0，无伪操纵 |
| ESS 匹配可达及不可达 | 匹配误差达约束；无法匹配时明示无效，不改变 K |
| 人工加入错误面键或行序 | hash / exact replay 必须拒绝 |

测试可以用小型 numpy/scipy 脚本；不需要模型训练、GPU 或真实数据。合成测试用于核验算法逻辑，不用于调整真实病例上的阈值。

## 5. 独立参考：V1 暴露面与物理图绕行代理

### 5.1 采样面身份精确回放

优先读取原 V1 保存的每行面键（占据体素索引、暴露方向、采样面内部参数及原始行号）；如果未存，使用原 V1 代码、种子、RNG、面枚举顺序与仿射精确重放 8192 行。逐行坐标必须按原冻结 dtype/序列化规则一致，面键应指向真实 D 暴露面，采样点在面内（容差按原坐标精度预先核验）。核验源 mask、affine、归一化、采样代码、点数组与 reference face table 哈希。不可用最近面猜测替代，不可重新随机采样，不可将 G 的 E/J 行标签复用为 D 面键。

D 暴露面来自六邻接占据—非占据转换。FOV 外侧暴露面保留但标记。离线 J_D 只在对面相邻体素属于 G 时标记（同仿射体素网格；不重采样或配准）；G/D 若缺身份或网格不一致，任务相关性阶段 HOLD。无需重新构建高分辨率临床 mesh。

### 5.2 物理表面图的确定规格

节点：D 的所有暴露 voxel 面，以 `(voxel_i,voxel_j,voxel_k,axis,sign)` 作为唯一键。用 doubled integer lattice 表示半格点角和完整边，确保同一边精确匹配；只连接共享完整边的面，不按浮点坐标容差或欧氏近邻连接。

- 每个面中心 `c_f`、四角及面面积按 $x=A v+b$ 转到世界坐标；若切向基向量为 a,b，面积 $a_f=\|a\times b\|$；外法向按 $A^{-T}e_{axis}$ 乘 face sign 后归一化。
- 每条边只有两个不同面且不是不确定拓扑时建立无向连接。边中点 `m_e` 取世界坐标；正权重 $w(f,g)=\|c_f-m_e\|+\|m_e-c_g\|$。若存在多条共边使用最短权重并记录。超过2面共边、仅角相接、裁剪 FOV 或任何无法确定的连通不人工补桥。对仅一个面或超过两个面的边标不确定；FOV 面标记不确定。正常完整面图不应有无解释开放边。
- 图不保证等于连续表面测地距离：中心/边中点路径限制会增加真实路径长度，非流形和分辨率也会引入误差。故下文称 **离散图绕行代理（graph-detour proxy）**，不是连续测地真值或解剖内外板标签。
- 可提前用 union-find/CSR 算确定图连通组件。不同组件的边单独标 `DIFF_COMPONENT`，不以 +∞ 当作强薄层代理。搜索经过/接近不确定边时保守归 `UNKNOWN_TOPOLOGY`（见5.3）。不在完整骨 D+G 上建图，不跨缺失区修补路径。

### 5.3 逐边路径距离与阈值判定（主诊断规格）

对主调用有效非自环边 $(i,j)$，世界欧氏距离 $d_e=\|x_i-x_j\|$。先标记 $d_e<1$ mm 或 $d_e>15$ mm 为 `OUT_OF_PROXY_RANGE`（仍保留在全部真实边分母中，不计强薄层；同时单列其比例；小距离不适合体素代理）。这两个界限是研究尺度，不是颅骨厚度标准。

对于同一面，离散路径取直接 $d_s=d_e$；否则，定义中心图距离加两端面内偏移：

$$ d_s^{graph}=\|x_i-c_{f_i}\|+d_{graph}(f_i,f_j)+\|x_j-c_{f_j}\|. $$

设绕行阈值 $T_{ij}=\max(3d_e,d_e+5\ \mathrm{mm})$。强绕行候选要求 $d_s^{graph}\ge T_{ij}$（容差1e−6 mm 内归界线 unknown）。同一连通组件，端点无不确定，若在半径 $T_{ij}$ 的图搜索内未找到小于门槛的路径，可记作该**离散图**的阈值下界；不需计算全局精确距离。实现可先按同一源面所有目标边的最大阈值作一次有界 Dijkstra，最大45 mm（当 $d_e=15$ 时）。为避免误把删掉的拓扑连接当绕行，若该源面在半径 $T_{ij}$ 范围内可达任何 FOV/非流形/开放边关联面，则对该边置 unknown；目标面本身不确定也置 unknown。搜索超时、内存不足、缺节点、不同组件均不可判为强绕行。

作为“连续局部”参考 K：具有正常同组件图路径且 $d_s^{graph}\le1.5d_e$（同面直接满足），并且后述可靠参考外法向点积≥cos30°。K 与强绕行互斥；在图阈值之间的边为 `OTHER_KNOWN`。低可信参考方向不从分母移除。报告纯图绕行 H_graph 和强对向骨内子集 H_bone，两者的区别必须保留。

### 5.4 避免把所有图绕行认作双层：H_bone 的额外条件

使用 D 图内以面中心为源、半径3 mm 的正常图邻域，按物理面积平均外法向并归一化：

$$ v_f=\frac{\sum_{g:d_{graph}(f,g)\le3}a_g n_g}{\sum_g a_g},\quad n_f^{ref}=v_f/\|v_f\|. $$

参考有效要求至少5个面、$\|v_f\|\ge0.60$、3 mm 搜索未触及不确定拓扑。该方向是离散表面平滑外法向，不是解剖学内外板语义，靠近曲率大/切壁交汇可无效。为便于审计，在原图中独立计算该方向；不用 PCA 方向定义参考标签，否则产生循环论证。

H_bone（主代理）必须同时满足：

1. 5.3 的 H_graph 绕行条件；
2. 两端均在 $E_D$，参考外法向有效；令 $\hat r=(x_j-x_i)/d_e$，有 $n_i^{ref}\cdot n_j^{ref}\le-0.5$，$n_i^{ref}\cdot\hat r\le-0.5$，$n_j^{ref}\cdot\hat r\ge0.5$；即弦从一个外法向的反向进入、向另一个外法向方向离开；
3. 直线弦的中间 80%（参数 $t\in[0.1,0.9]$）在 D 占据内的长度比例≥0.80。将端点用逆仿射转到 voxel grid，按 voxel 边界参数 t 作精确分段，物理长度与 t 成正比；在各段中点判断 D 占据。落在格边界的并列规则固定；若有无法唯一判定的边界段、超范围或空有效长度，置 unknown。不能用仅几个等距采样点伪装精确弦长。

这样可以减少把空气孔道、近邻不相连组件、普通折面当成跨骨层的错误。仍可能误标复杂骨组织；H_bone 只是保守的“骨内对向表面图绕行”代理，不验证两个表面是真实 cortical tables，也不估计厚度。

**标签完整性：** 每条边保存 `distance_range`, `graph_known`, `graph_detour`, `normal_valid`, `opposed_chord`, `inside_fraction`, `region_i/j`, `label_known`, `reason_code`。分类优先级：自环/padding（排除）→ 行身份不明（G0 HOLD）→ 物理距离范围外（已知不满足本代理；近零距离另记几何退化）→ 范围内未知拓扑/参考 → 可判的 H_bone/K/OTHER。缺必要参考方向或弦证据且可能为 H_bone 时归 unknown。报告按全部真实边的 H_bone 下界和 `(H_bone+unknown)/N` 上界（保守缺失敏感性），禁止只在已知、活跃或近切壁边上报告总体发生率。

### 5.5 计算实现与成本

不构造全脸×全脸矩阵，不运行全部节点全局 Dijkstra。用面键排序建立边表/CSR；合并同一源面查询；有界堆 Dijkstra 到最大需求阈值；以面 ID 为键缓存小范围距离、方向及不确定边标志。建议先在单例 A 前两例做资源试点；使用 scipy sparse / 编译 C++ 实现均可，权重及判定必须与小图穷举验证一致。可用 CSR 逐源的 bounded dijkstra 返回稀疏访问表，避免一次性分配大量稠密行。近 J 距离采用从全部 J_D 面的多源有界 Dijkstra（≤10 mm）计算，需同样排除不确定路径。

每病例 graph 审计 CPU wall time 上限 10 分钟、进程 RSS 上限 12 GiB（设备若不足则采用更低预先登记上限）；全 P0 真实病例阶段墙钟上限 6 小时且不晚于原硬截止。超限停止并保留实际记录，不能把超时样本判为无捷径或改用距离近似补过门。此成本为离线研究参考，不进入未来点云-only推理图。

## 6. D-only 方向与 C/L 离线权重（唯一规格）

### 6.1 双尺度 PCA 与可靠性

对主调用中心 $s_i$，从原始 8192 点（即使中心处于512/256层也使用同一原始输入）选取12和24个最近**非自身行**点。在世界坐标中按 `(squared_distance, input_row_id)` 确定排序；去除相同坐标的零距离候选及重复坐标后须有24个不同有效位置，否则回退。不能用 D-ref 面键、J_D 或 GT 选择法向。距离并列规则写入实现，GPU/CPU 对比同一输入。核验重复坐标排除对原始聚合身份无影响：只作用于法向估计候选，不改变真实邻接集合。

每尺度 k 的协方差（以邻域均值为中心，不是以目标中心作均值）：

$$ C_{ik}=\frac1k\sum_{j\in N_{ik}}(x_j-\bar x_{ik})(x_j-\bar x_{ik})^T. $$

按 $\lambda_1\ge\lambda_2\ge\lambda_3\ge0$（对称 eigensolver，极小负值仅按数值容差截零；明显负值报错），最小特征向量为无向单位法向 $n_{ik}$；平面性 $p_{ik}=(\lambda_2-\lambda_3)/(\lambda_1+10^{-12}\ \mathrm{mm}^2)$。定义跨尺度一致性 $a_i=|n_{i12}^T n_{i24}|$。取 $n_i=n_{i12}$，因使用平方投影不依赖法向符号。

固定规则：24邻居最远距离≤20 mm、两个尺度 $\lambda_2\ge10^{-6}\ \mathrm{mm}^2$、两个 $p\ge0.25$、$a_i\ge\cos20°$，且所有量有限。否则 $\rho_i=0$；满足时 $\rho_i=\min(p_{i12},p_{i24})\,a_i$（限制到[0,1]）。这是置信权重的代理，不是概率，也不能用其判断厚度。若 rho=0，C/L 同时回退到完全相同的各向同性核；不删除该中心。

不使用跨尺度选优，不调整12/24、20mm、0.25、20°或 beta。PCA 参考验证使用独立 5.4 的 $n_f^{ref}$，方向误差 $\theta_i=\arccos(\operatorname{clip}(|n_i\cdot n_{f_i}^{ref}|,0,1))$。以全部参考有效中心为分母统计 rho>0 且 theta≤30° 的联合比例；另报活跃中心的方向准确率与参考覆盖，避免只看成功回退后的子集。若 PCA 两层混合仍显得平面，独立外法向测试及 H_bone 权重选择性测试可以揭示一部分问题，不能保证识别全部错误。

### 6.2 同一真实邻域集合上的离线核

每中心使用4.2的唯一非自环真实供体集合 $\mathcal N_i$，不重新找切向 KNN，不扩展到更多点，不改变中心、不改变 native gather、排序、SSM 或 pooling。

令 $r_{ij}=x_j-s_i$，$d_e^2=\|r_{ij}\|^2$，$v_{ij}^2=(n_i^T r_{ij})^2$；固定 beta=3。方向核的平方距离：

$$ d_L^2=d_e^2+3\rho_i v_{ij}^2. $$

若 rho=0，直接取 $d_L=d_e$，不计算非法法向。$h_i$ 固定为该 native 集合内正欧氏距离的中位数（单位mm；空或≤1e−6 标 invalid）。定义归一权重：

$$ w^L_{ij}=\operatorname{softmax}_{j\in\mathcal N_i}[-d_L^2/(2h_i^2)]. $$

这里 softmax 是固定距离核的数值归一化，**不是可学习 Query-Key Attention**。L 只是测量“若另设方向感知加权分支，其几何支持会如何变化”，不是原网络已经这样加权。

同时记录三种离线参考：

| 标识 | 权重 | 用途 |
|---|---|---|
| U | $1/|N_i|$ | 实际邻接的均匀计数参考，非原网络 learned/max 权重 |
| C0 | $\operatorname{softmax}[-d_e^2/(2h_i^2)]$ | 同带宽、各向同性参考（描述性） |
| C | $\operatorname{softmax}[-d_e^2/(2\tilde h_i^2)]$ | ESS 匹配各向同性主对照 |
| L | 上述 $w^L$ | 方向感知主候选权重（无模型修改） |

### 6.3 控制有效邻域大小（重要）

$$ ESS(w)=1/\sum_j w_j^2 $$

对每个中心调整**对照 C 的标量带宽** $\tilde h_i$，使 $ESS(C)$ 接近 $ESS(L)$，排除单纯权重集中造成的伪改进。不是搜索 L 的超参，也不读取参考标签或预测误差。

实现：用 float64 稳定 logsumexp；在固定 `[h_i/64,64h_i]` 的 log 带宽上做 40 次确定性二分（ESS 随 isotropic 带宽不减）。若目标在端点 ESS 区间以外，或全部距离相同导致不可达，记录 `ESS_UNMATCHABLE`；用近端权重只供描述，不作匹配成功。若 C0 已达容差则保持原带宽。rho=0 时直接 C=L=C0。匹配容差 `abs(ESS_C-ESS_L)≤max(0.05,0.01*ESS_L)`；必须记录每中心匹配误差、带宽倍数、权重熵、ESS、有效最大权重及加权欧氏半径。

如果原生集合非空但不匹配：主效果统计中将 C/L 差视为0（保守无操纵），用 U 权重填主聚合并报告真实未匹配数；不得删除难匹配中心后宣称效果。对相同支持集合的 C/L 只能控制有效样本数，不保证空间形状、半径和高阶关联完全一致。下一节再约束半径和局部连续/切壁支持。

### 6.4 可直接移植的参考伪代码（离线，不接入模型）

```python
# 输入 x_mm, 原生中心与 donor 行映射；无面键、J、G、A1/A2
# 以下为规格伪代码，实际 KNN/eigh/稳定排序和 hash 需按源码审计实现
import numpy as np

def softmax64(logw):
    a = np.asarray(logw, dtype=np.float64)
    b = np.exp(a - a.max())
    return b / b.sum()

def ess(w):
    return 1.0 / np.dot(w, w)

def make_weights(r, n, rho):
    d2 = np.einsum('ij,ij->i', r, r)
    positive = np.sqrt(d2[d2 > 1e-12])
    if not len(positive):
        return None  # INVALID, 在主统计中保守处理
    h = np.median(positive)
    wc0 = softmax64(-d2 / (2*h*h))
    if rho == 0:
        return wc0, wc0, wc0, True, h
    dl2 = d2 + 3*rho*(r @ n)**2
    wl = softmax64(-dl2 / (2*h*h))
    target = ess(wl)
    tol = max(.05, .01*target)
    if abs(ess(wc0)-target) <= tol:
        return wc0, wc0, wl, True, h
    lo, hi = np.log(h/64), np.log(64*h)
    def cw(t):
        return softmax64(-d2/(2*np.exp(2*t)))
    if target < ess(cw(lo))-tol or target > ess(cw(hi))+tol:
        t = lo if target < ess(cw(lo)) else hi
        wc = cw(t)
        return wc0, wc, wl, False, np.exp(t)
    for _ in range(40):
        mid = (lo+hi)/2
        if ess(cw(mid)) < target:
            lo = mid
        else:
            hi = mid
    t = (lo+hi)/2
    wc = cw(t)
    return wc0, wc, wl, abs(ess(wc)-target)<=tol, np.exp(t)
```

必须额外断言权重有限、非负、和为1（float64 atol1e−12），候选索引一致、回退一致、无标签访问。实际输出为每中心的权重数组及统计，不是学习后的特征 $F$。

## 7. P0b/P0c：几何量化与任务相关性诊断

### 7.1 汇总单位与未知值处理

设一例有 M 个主调用实际中心，第 i 个中心有 k_i 条唯一有效非自环边。边级比例按所有真实边计数；候选权重主效果按中心等权再按病例等权（每例唯一来源）。不能将数万条边当独立统计样本。

每例必须报告 M、有效中心数、空/重复/无映射中心数、每中心邻居数分布、真实边数量、距离范围外比例、未知拓扑/参考方向/弦证据/匹配失败比例、H_graph/H_bone/K 的原始计数及下/上界。所有分母基于冻结的实际调用。空邻域不定义权重质量；在中心级主差值中赋零效应并报告空中心占比。若没有任何可定义中心则该病例工程 HOLD，不当作负样本或删除。

定义每例原生边发生率（主 H1）：

$$ H_{edge}=\frac{\sum_i\sum_{j\in N_i}1[j\in H_{bone}]}{\sum_i k_i}. $$

另报告 `center_H_fraction`（中心至少一条 H_bone）、K 发生率、按中心等权 H 质量 U，以及所有次要调用的相同统计（纯描述，不另选主调用）。正常情况下边计数和中心均值不同，不能混用。

### 7.2 H2：同 ESS 的选择性降权

对标签集合 $B\in\{H_{bone},K,H_{graph},UNKNOWN\}$ 及权重臂 X，定义：

$$ m_i^X(B)=\sum_{j\in N_i}w_{ij}^X\,1[j\in B],\quad m^X(B)=\frac1M\sum_i m_i^X(B). $$

主要效应（百分点）为：

$$ \Delta_H=100[m^C(H_{bone})-m^L(H_{bone})]. $$

正值表示 L 相比 ESS 匹配 C 减少了强薄层代理的归一支持。未知边暂不计入 H，不重归一化已知子集；对 H 的差值另构造保守下界：

$$ \Delta_H^{lo}=\Delta_H+\frac{100}{M}\sum_i\sum_{j\in UNKNOWN}\min(0,w^C_{ij}-w^L_{ij}). $$

对应上界将 min 改为 max。这个区间刻画未知标签对质量差的极端影响，不是统计置信区间。如果某未知边必然不属于 H（例如明确距离范围外），不加入极端 H 区间。未匹配/空中心按6.3的零差保守规则；相应无效样本率仍是独立门。方向回退是有效的零操纵，不得将其剔除。若该例 C 的 H 质量为0，相对减幅未定义，不补零或无穷。

保护量：

- 连续局部支持 $\Delta_K=100[m^L(K)-m^C(K)]$，要求不因方向性权重整体损害已知连续表面。另报未知质量及各自权重集中度；不声称 K 内全部是解剖同板。
- 加权空间半径 $R_i^X=\sum_j w^X_{ij}d_e(i,j)$，统计每例中心的 `median(R_L/R_C)` 及中心比例在[0.5,2]外的尾部。只对两半径正且匹配中心计算比值，定义数及回退数单独报告；不能以缩小所有邻域解释 H 降权。
- 报告 C0 与 L、U 与 C/L 的全部同表，但不使用其替代主 ESS 匹配比较。

### 7.3 靠近共享切壁的可用性与保护

离线参考侧，以 J_D 面为源在原 D 面图进行≤10 mm 多源有界路径查询。中心面属于 J_D 或经确定的有效路径距 J_D≤10 mm，记为 `near_J_center`。使用面中心路径，不声称真实临床距离。路径通过 FOV/不确定面不计为确定 near；如果存在一个正常路径则可标 near，否则若截断或拓扑不确定则标 unknown，不把 unknown 当确定 far。候选点云权重计算在此之前冻结，不读取这一标签。

对近 J 中心使用同样非自环实际边及 C/L 权重，报告 H_edge_near、Delta_H_near（分母为本例确定 near 中心数）；需至少5个确定 near 中心才定义病例级近 J 效果。若不足，标 `NEAR_J_SUPPORT_INSUFFICIENT`，纳入门槛计数的失败侧，不能扩大10mm距离补样。

切壁信息保护采用独立指标：在确定 near 中心中，邻居的面键直接属于 J_D 时的归一质量 $m^X(J_D)$，不要求该边属于 H/K。计算每例 `Delta_J_support=100*(m^L(J_D)-m^C(J_D))`；以确定 near 中心等权。另报原生近 J 中心有至少一个 J_D 供体的比例。若一例虽有近 J 中心但无 J_D 邻居，则切壁支持差为0且“无直接切壁邻居”标志为真，不得用0证明保护有效。全组需有足够直接切壁邻接才可验证该保护（门见第8节）。

该门意在避免“抑制对向层的同时系统性降低切壁信息”；它不是证明未来特征融合不会损害 J，也不是替代最终 J Cover@2 评价。高曲率、薄层及切壁相邻的法向失效与回退按分层报告，不把置信度低视为坏病例删除。

### 7.4 D-only 可操作性与原生误差的联系（描述性，不作晋级捷径）

只有完成该组原生 trace、权重与所有几何标签冻结以后，CPU 独立评分员才读取 G-score。使用同一冻结 OASG 母版原生 Q/P，与现有 BCSP scorer 计算世界mm E/J P95、Cover@1/2/3、CD-L1、A2 P95、far20、质心与回转半径比、严重代理（dense E P95>20mm 或 J Cover@2=0）。不另定义“LGCS严重病例”，不使用任何配准。使用同源历史原生 Q/P 必须核验完整 hash 和母版身份；不匹配则使用本轮冻结 Native 预测，不加额外 forward。

预先指定一个描述性主关联：每例 H_edge 与原生 coarse E P95 的 Spearman 相关（方向假设为正）；另报告 H_edge_near 与 dense J P95/J Cover@2、H_edge 与输入采样最近邻间距及 G 面积/缺损大小的散点及秩关联，用于观察混杂。按五类缺损分别给原始值；可以在合并30例后计算类别内中心化秩的相关与固定2000次类别内置换参考（PCG64 seed2026112904），不作多重比较后的正式显著性主张。若一组仅15例，类别内3例的统计尤其不稳定。相同来源权重下的缺损大小、采样密度、曲率、病灶位置及母版学习程度均可能混杂关联。

- **不以高相关宣称因果**：现有网络未改变邻域。即使有相关，不能证明真实特征已混叠或 L 权重可改善 Q/P。
- **不以低相关否定全部机制**：这是训练内小样本、代理可能不完备；但必须披露无支持，不将 H3 写成已证明任务损害。
- H3 晋级必要条件是7.3的近切壁几何存在、可操纵和保护，而不是在多个关联中寻找一个 p 值。相关数据若无法评分，记 `TASK_CONTEXT_HOLD`，不能跳过任务报告。若明确出现负关联，仅报告并解释可能混杂；不得基于此改变阈值或选择另一个 stage。P0仍只能给设计资格，不给性能资格。

### 7.5 不进行冻结权重“性能干预”

本版不将 L 权重直接乘入原 max pooling、不改邻域索引、不修改局部 MLP，不用更换 KNN 的冻结权重 forward 来宣称新架构有效。原因：这种修改在 max pooling 等算子中没有统一权重语义，并会产生未训练的分布外干预。若 P0 完成，后续正式训练才检验新残差分支的效应；如需独立冻结权重干预，另行预注册原生等价、等幅伪干预和失败解释，不能并入本轮的零训练裁决。

## 8. 固定准入门、统计方法和状态机

以下阈值在读取真实病例几何结果之前由研究者确认冻结。数值是保守筛查标准，目的是避免对微弱或难以可靠辨识的现象启动正式训练。若觉得阈值过严/过松，只能在看到任何真实指标前修订 v2；一旦 A 组暴露，禁止改阈值、重选阶段、病例、beta、PCA 尺度或 C 带宽匹配规则。

### 8.1 G0–G7 原子判据（A、B 两组各独立执行）

| 门 | 固定通过条件（各组15例） | 意义 |
|---|---|---|
| G0 身份与隔离 | 15/15病例及源清单合法；8192行精确面键回放；主邻域真实中心/供体行身份100%追溯；原生等价测试通过；所有参数/buffer/RNG合同满足；无数据泄漏；0 loss/backward/step | 不满足为 HOLD/INVALID，不判断几何无效 |
| G1 参考可判性 | 每例至少90%真实边可完成规定的 label 判定（明确范围外算已知，未知比例同时报告）；每例≥95%中心有非空且合法真实邻域；重复消费比例≤5%；每例至少70%主中心有有效独立参考方向 | 避免高未知使阳性/阴性无法解释 |
| G2 现象存在 | 至少10/15病例 H_edge≥5%，每一缺损类至少1/3达到；全组等权均值 H_edge≥5%，同时报告未知敏感性上界；不能以纯 H_graph 代替 H_bone | 强薄层代理的实际暴露具有跨来源支持 |
| G3 方向可靠 | 至少12/15病例中，有效参考中心里“rho>0且角误差≤30°”联合比例≥60%；同批有效参考中心中活跃方向角误差的组级中位数≤30°（先每例取中位数）；每例至少95%非空中心有合法有限权重及 ESS 匹配 | 高准确率必须和覆盖率一起验证 |
| G4 选择性操纵 | 全组等权 Delta_H≥1.0 pp，≥10/15病例 Delta_H≥0.5 pp；来源级bootstrap 95%区间下端>0，LOO最小>0；未知敏感性下界的组均值>0 | 超越一般缩小有效邻域的有利权重变化 |
| G5 普通表面与半径保护 | 全组等权 Delta_K≥−1.0 pp；至少12/15病例 Delta_K≥−2.0 pp；至少12/15病例加权半径比中位数在[0.75,1.25]且其[0.5,2]外比例≤10%；每例报告有效半径定义率且≥95%非空中心 | 防止把全部邻域变窄而取得伪选择性 |
| G6 切壁相关性/保护 | ≥8/15病例至少5个确定 near_J 中心、H_edge_near≥3% 且 Delta_H_near≥0.5 pp（同一病例同时成立）；这≥8例覆盖至少3种缺损类；全组至少8例有≥5个确定near中心且其中≥1个中心有真实 J_D 供体；在所有此类可定义切壁支持病例上等权 Delta_J_support≥−0.5 pp、无病例低于−5 pp；完成7.4任务描述 | 证明可操作现象不局限于远离缺损的部位，并约束切壁支持 |
| G7 资源与实现 | 单例参考图及总时限、内存合同通过；D-only 权重可在固定设备上复现，所有数值/信息隔离单测通过；第9节点云权重试点预算通过（B复用A已冻结的两例核准入，另审B实际逐例几何成本，不增加Native调用） | 不把离线缓存冒充部署路径 |

说明：G2/G4 使用所有真实邻接/中心，不仅用活跃方向中心；G3的参考可判门与方向可靠门分别约束，防止故意降低覆盖率；G5 的半径与 ESS 只能部分控制空间关系，仍应报告实际半径差异。G6 的切壁支持条件使用指定的近 J 子集，与全组 H1/H2 的主统计明确分开。G6中可定义切壁支持病例指“≥5个确定 near 中心且至少一个此类中心拥有 J_D 供体”的全部病例，不得仅取表现最好的8例。若缺必要输入/运行审计无效，门为 HOLD；有效完整测量后数值低于阈值，为相应假设阴性。

### 8.2 统计合同

- 一个来源一个病例，每组15个来源是统计单元；每例边/中心为嵌套测量，不作为独立样本。全部15例按固定名单等权，无性能加权。病例内比例可按边数或中心定义归约（第7节），报告两者差异；禁止把面面积权重用于边发生率从而混淆对象。
- 主统计只有两个：H_edge 的来源等权描述（G2）和 Delta_H 的配对来源效应（G4）。G4 使用固定名单次序，PCG64 seed `2026112902`，2000次长度15的有放回来源索引重采样，百分位2.5%与97.5%；B组复用同一索引规则（病例不同）。每例先计算 C−L，再 bootstrap 来源；零差保留。留一删除每一来源后计算其余14例均值；只作稳定性检查，不以删例后的结果重判。报告原始全精度值，四舍五入只用于展示。
- A、B各独立判定，不把“首组失败、两组合并后通过”当作晋级。A失败不启动B；A阳性也不允许调参；B未完成不算确认。两组均通过时可附合并30例描述统计，不能用其替代任一组门槛。两个组都曾参与母版训练，统计并非外部泛化证据；不估计训练种子方差或患者人群误差。
- 不对全部次要分层进行无校正显著性宣称；不根据热图、极端病例和次要 stage 重新定义主要问题。失败若集中于某类缺损，应记录为未来研究假设，不排除该类。

### 8.3 状态机与退出

| 状态 | 触发条件 | 唯一合法下一步 |
|---|---|---|
| `PROPOSED_SPEC_HOLD` | 本文初稿 | 确认并冻结 v1，准备只读白名单 |
| `IDENTITY_OR_RESOURCE_HOLD` | 缺原始文件、不可追溯、设备/资源/时限不足、参考不可判、运行污染 | 保存证据；不启动 B 或训练。可在原截止前按原规格修复纯工程问题一次，记录修复前失败；不得重抽或改门 |
| `P0A_READY` | G0 前置检查、合成单测及两例等价完成 | 执行 A 余下冻结病例 |
| `P0B_NO_ADVANCE` | A 组有效且任一 G2–G6 几何门失败 | 停止，保留具体失败门；不尝试 v2/beta/K 选择 |
| `P0B_PASS_CONDITIONAL_CONFIRMATION` | A 全部门通过 | 原规格执行 B，0更新 |
| `P0C_NO_ADVANCE` | B 组有效且任一几何门失败 | 不能确认；停止，不合并补救 |
| `LGCS_DESIGN_READY_ONLY` | 两组 G0–G7 全通过，无截止/权限阻断 | 只允许撰写独立正式候选规格，需另行批准；不宣称提升补全性能 |
| `P0_INCOMPLETE_AT_DEADLINE` | 到期尚未全量执行/裁决 | 归档已有结果，保持 OASG＋LQI；原计划转 OASG-PV |
| `INVALID_RUN` | 数据泄漏、状态变更、训练、改阈值/换例/未授权读取 | 隔离所有受污染输出，不能用于本轮裁决 |

G1 参考可判性或 G7 工程失败通常属于证据不足或可行性不足，不等于 H1/H2 的科学反证；应保留原子失败状态。G3 若由于参考不足则 HOLD，若参考充足但方向错误/回退过多则为当前点云方向估计假设阴性。G6 若输入和标签可用但切壁直接邻接或近 J 操纵不足，属于当前任务相关性前置假设未获支持。正式报告需同时展示原子门，而非仅一个全局字串。

## 9. 点云-only 资源准入与完整成本边界

### 9.1 区分三个不同开销

1. 原生 OASG 完整 Native forward（包括原 grouper、序列化、Q、FC），本轮仅记录已授权的34次运行耗时，不将其少量计时冒充正式延迟分布。
2. D-ref 暴露面枚举、图、Dijkstra、弦与J标签：仅 CPU 诊断开销；任何未来点云-only模块均不得依赖它。
3. D-only 候选方向核：从8192点和真实中心、真实供体索引计算12/24邻域、PCA、置信、L核的开销；C的ESS匹配是对照计算成本，需单独报告，不能归入未来候选 L 的部署开销。

### 9.2 实施与测量

对 A 组前两例，使用相同原生输入张量和实际邻域索引（不新增 Native forward），构建点云-only几何核。可先做CPU float64参考，再用批量 GPU 实现（分块 `cdist`/稳定 topk＋batched symmetric eigensolve），原坐标单位从已知D-only尺度转换。禁止全8192×8192邻接矩阵常驻显存；按最多128个查询中心为块处理，真实中心数、候选数、每块分配及峰值均记录。GPU 若无法在固定数值合同下正确处理并列/特征向量退化，可选择更慢但确定的实现，不能为了速度改变近邻规则。

数值核验：在两例全部主中心比较 CPU64/GPU实现的最近邻原行集合、rho=0掩码（要求一致），法向无向夹角≤0.5°（仅有效方向），rho 最大绝对差≤1e−4，L/C0 权重最大绝对差≤1e−5，归一和满足 dtype 容差；C 的ESS匹配使用第6节固定规则并比较误差门，不允许静默删掉 ties。若实际 GPU 浮点实现无法达标，记录数值/资源 HOLD，不降低容差或使用仅缓存的性能取代。PCA eigenvector 的正负符号不要求一致。

每例几何核10次warm-up、30次计时（60个测量，不含完整 forward，另计 C/ESS 控制计算）；每次从新调用开始，不重用法向或权重。GPU CUDA同步，包含所需设备搬运（若用 CPU 处理则包括 D→CPU→device），记录 P50/P95 wall time 与峰值额外 allocated/RSS、设备、driver、依赖及 dtype。输入已经在原生设备，允许使用真实索引作为模块输入；若未来实际还需重新求索引，其成本不能隐藏。报告冷数据首调用和稳态重复测量，另保留无 cache 断言。拟议 G7 几何核门：两例各 L核 P50≤25ms、P95≤50ms、额外 GPU allocated峰≤128MiB；C 的 ESS 代价报告但不作为 L 部署门。该预算是参考历史约50ms Native 的新增几何开销约束，不是已实测的完整端到端≤1.5倍承诺。若资源试点超限，记录 `RESOURCE_HOLD`，不允许像RBSS那样仅缓存路径当作完整部署通过。

P0 不包含实际 ψ、融合投影及训练后内核。因此，哪怕资源试点通过，未来还必须从新病例D输入完整冷路径测量 R/C/L 的 P50/P95、峰值显存、MAC/参数及所有几何预处理，不能将 P0 指标当作正式部署通过。也不能因零参数诊断宣称 Mamba 全网严格线性复杂度。

## 10. 工程执行顺序与证据冻结

### 10.1 目录（建议，可按服务器既有规范映射但不改身份）

```text
outputs/cranial_bcsp_lgcs_p0_20261129/
  00_protocol/
    protocol.md                     # 已冻结版全文
    config.yaml                      # 与正文阈值一致
    split_manifest.json               # 63来源、315训练例的合法清单
    selected_A15_B15.json             # 固定30个来源/病例
    source_hashes.json                # 源码/config/ckpt/输入/仿射/采样索引
    access_allowlist.json             # X-native/D-ref/G-score 分离
    approval.json
  01_p0a_interface/
    callsite_inventory.json           # 所有候选调用，主调用选择理由
    unit_tests.json
    original_hook_equivalence.json
    pre_post_model_rng_hashes.json
    historical_loss_audit.json
  02_A15_native/
    <case_id>/trace.npz               # 实际 idx/parent/xyz/mask/行映射
    <case_id>/prediction.npz          # S/Q/P，输入绑定
    native_freeze_receipt.json
  03_A15_weights/
    <case_id>/point_only_weights.npz   # U/C0/C/L/rho/法向/ESS/带宽
    resource_measurements.json
    weights_freeze_receipt.json
  04_A15_reference/
    <case_id>/faces_mapping_qc.json
    <case_id>/edge_labels.parquet      # 可替换为固定 schema npz
    <case_id>/graph_qc.json
    reference_freeze_receipt.json
  05_A15_score/
    per_case.csv
    per_center.parquet
    raw_edge_counts.csv
    native_bcsp_scores.csv
    bootstrap_and_loo.json
    G0_G7_decision.json
  06_B15/                            # 同结构；A未通过不得运行
  07_closure/
    LGCS_P0_final_decision.json
    complete_read_only_audit.json
    limitations_and_deviations.md
    LGCS_P0_report_zh.md
```

建议避免文件名随执行状态变化而失去身份；每个回执以已存在的真实路径与自动 SHA256 生成，不人工转录哈希。严禁把本文中拟议目录当成实际已存在产物。保留失败/中断原文件、命令日志及版本，新增修订文件而不覆盖冻结回执。

### 10.2 运行阶段清单

| 阶段 | 执行 | 前置条件 | 输出 |
|---|---|---|---|
| 0 | 批准文档与资源，绑定数据清单，生成 A/B 名单 | 无真实结果读取 | 协议、哈希、权限 |
| 1 | 源码和主调用选择、合成单测 | 仅源码和人工几何 | P0a 静态记录 |
| 2 | A前两例等价、资源试点、图回放 | 冻结病例，X-native 与 D-ref 分离 | 6次完整forward以内，图/核QC |
| 3 | A其余13例 Native trace、全部15例点云权重及参考 | P0a通过 | A三个独立冻结回执 |
| 4 | A离线合并、原生误差、统计与门槛 | 几何输出冻结后 | A裁决，禁止自动启动B |
| 5 | B15同规格，独立裁决 | A全门通过且截止前资源足够 | B证据 |
| 6 | 最终归档 | 无额外病例/训练 | 最终状态和明确后续建议 |

GPU 和 CPU 可以在权限隔离下并行处理同一已授权组，不能提前读取 B 组结果。所有时间上限包括准备及检查，实际执行者应在原探索截止前留有归档时间；没有足够时间完成完整 A/B 时不要启动半组正式训练来替代诊断。

### 10.3 机器可读配置模板（必须与正文一致）

```yaml
experiment: BCSP-LGCS-P0
version: v1.0
status: PROPOSED_SPEC_HOLD
representation: Cranial-BCSP-GeoV1
fold: D
scope: train_only
mother:
  experiment: OASG-SF
  arm: A
  model_seed: 2026112102
  coarse_head_seed: 2026112402
  checkpoint_step: 3900
  expected_params: 39907012
  checkpoint_sha256: null  # 执行前由真实索引填入
  source_tree_sha256: null
selection:
  seed_tag: 2026112901
  hash_prefix: 'LGCS-P0-v1|2026112901|'
  group_sizes: [15, 15]
  case_per_source: 1
  types: [bilateral, frontoorbital, parietotemporal, random_1, random_2]
  split_sha256: null
  selected_manifest_sha256: null
stage:
  primary_rule: first_pre_ssm_coordinate_neighbor_aggregate_with_exact_input_row_identity
  actual_module_path: null
  actual_call_ordinal: null
  actual_neighbor_K: null
native:
  batch: 1
  mode: eval_inference
  dtype: fp32
  amp: false
  tf32: false
  augment: false
  max_full_forward: 34
  loss_calls: 0
  backward_calls: 0
  optimizer_steps: 0
  coord_atol: 1.0e-6
  coord_rtol: 1.0e-5
  world_max_delta_mm: 0.001
reference:
  proxy_distance_min_mm: 1
  proxy_distance_max_mm: 15
  graph_ratio_min: 3
  graph_excess_min_mm: 5
  graph_search_cap_mm: 45
  graph_boundary_tol_mm: 1.0e-6
  ref_normal_radius_mm: 3
  ref_normal_min_faces: 5
  ref_normal_min_resultant: 0.60
  opposed_dot_max: -0.5
  inward_chord_dot_max: -0.5
  outward_chord_dot_min: 0.5
  chord_trim: [0.1, 0.9]
  chord_inside_min: 0.80
  local_graph_ratio_max: 1.5
  local_normal_angle_max_deg: 30
  near_J_mm: 10
point_only:
  pca_k: [12, 24]
  pca_radius24_max_mm: 20
  pca_min_lambda2_mm2: 1.0e-6
  pca_planarity_min: 0.25
  scale_normal_angle_max_deg: 20
  beta: 3
  bandwidth: median_positive_native_distance
  ess_bandwidth_range_multiplier: [0.015625, 64]
  ess_bisection_iters: 40
  ess_abs_tol: 0.05
  ess_rel_tol: 0.01
  fallback: isotropic_equal_C_L
statistics:
  bootstrap_seed: 2026112902
  bootstrap_draws: 2000
  descriptive_permutation_seed: 2026112904
  descriptive_permutation_draws: 2000
  unit: source
  group_equal_weight: true
  primary_comparison: C_minus_L_Hbone_mass_pp
thresholds:
  min_known_edge_fraction_each_case: 0.90
  min_nonempty_valid_center_fraction_each_case: 0.95
  max_duplicate_edge_fraction_each_case: 0.05
  min_reference_normal_center_fraction_each_case: 0.70
  H_edge_case_min: 0.05
  H_edge_cases_min: 10
  H_edge_cases_min_per_type: 1
  H_edge_group_mean_min: 0.05
  direction_joint_fraction_min: 0.60
  direction_joint_cases_min: 12
  direction_angle_max_deg: 30
  min_ess_valid_center_fraction_each_case: 0.95
  delta_H_group_min_pp: 1.0
  delta_H_case_min_pp: 0.5
  delta_H_cases_min: 10
  delta_H_CI_lower_strict_gt: 0
  delta_H_LOO_min_strict_gt: 0
  delta_H_unknown_lower_mean_strict_gt: 0
  delta_K_group_min_pp: -1.0
  delta_K_case_min_pp: -2.0
  delta_K_cases_min: 12
  radius_median_ratio_range: [0.75, 1.25]
  radius_tail_range: [0.5, 2.0]
  radius_tail_max_fraction: 0.10
  radius_cases_min: 12
  min_defined_radius_fraction_each_case: 0.95
  near_J_centers_min: 5
  near_J_H_edge_min: 0.03
  near_J_delta_H_min_pp: 0.5
  near_J_cases_min: 8
  near_J_types_min: 3
  J_support_defined_cases_min: 8
  delta_J_support_group_min_pp: -0.5
  delta_J_support_case_min_pp: -5.0
resources:
  graph_walltime_per_case_max_sec: 600
  graph_RSS_max_GiB: 12
  real_case_phase_walltime_max_sec: 21600
  geometry_gpu_query_chunk_max: 128
  geometry_warmup_per_case: 10
  geometry_timed_per_case: 30
  L_geometry_P50_max_ms: 25
  L_geometry_P95_max_ms: 50
  L_geometry_extra_alloc_max_MiB: 128
  deadline_beijing: '2026-11-30T23:59:00+08:00'
authorization:
  permit_training: false
  permit_development_scoring: false
  permit_skullfix_mug_or_sealed: false
  permit_post_exposure_tuning: false
  require_new_protocol_for_module: true
```

`null` 为必须由真实审计填入的未知值，不可直接拿模板启动。如果实际工程需要增加固定字段，只能在首次真实结果读取前形成完整冻结版本；不得假装已有源码路径、K 或哈希。统计 CI、阈值的严格不等号以第8节为准。

## 11. 正式报告内容、解释矩阵及后续决策

### 11.1 报告必须给出的数据表（空模板）

**表A：原生邻域接口（各实际调用均列出）**

| call ordinal/path | center数 | donor数 | K | XYZ/feature | 原行追溯率 | 是否主调用 | 聚合/SSM位置 |
|---|---:|---:|---:|---|---:|---|---|
| 待执行 | — | — | — | — | — | — | — |

**表B：分组及逐例几何主指标（不得只填成功病例）**

| case/source/type | native centers/edges | unknown% | H_graph% | H_edge% | ref valid% | joint normal% | ESS valid% | Delta_H pp | Delta_H lower pp | Delta_K pp | near centers | near H% / Delta_H | Delta_J_support pp | state |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| 待执行 | — | — | — | — | — | — | — | — | — | — | — | — | — | — |

**表C：全组统计与门槛**：H_edge均值/中位/上下界、达到病例数及分层；Delta_H均值/CI/LOO/改善数、未知质量下界；K、半径、切壁支持和资源所有原子门，A/B分别记录。需展示全部原子判据实际值、单位、分母、阈值、PASS/FAIL/HOLD/NOT_RUN。未执行不填0。

**表D：任务描述**：原生粗/密 E/J 指标与 H_edge、近 J 操纵量的对应；五类及完整病例列表，训练内关联及限制。没有 L/C 网络精度表。严重病例仅来自原生，不比较虚拟权重后的严重数。

**图件建议**（基于真实数据才绘制）：三组代表性边（H_bone、K、unknown）的世界坐标及面图局部可视化；所有病例的 H_edge/Delta_H 分布；同 ESS 的 C/L 权重、半径及近 J 差；按类别的散点。代表病例按固定规则选择：每组 H_edge 中位病例、最高、最低各一例（并列按名单顺序），不只展示最好图片。示意图需明确标为人工几何，禁止混称真实病例。

### 11.2 结果解释矩阵

| 可能结果 | 可支持的结论 | 不能声称的结论 | 决策 |
|---|---|---|---|
| G0/G1 不完整 | 数据/接口/离散参考不足 | 已证实没有混叠 | HOLD，修复原规格或截止归档 |
| G2 失败，参考可靠 | 当前真实邻域中的保守骨内绕行代理不足以支持该假设 | 所有跨表面连接都无害 | 不开发LGCS |
| G2 通过，G3失败 | 薄层代理存在，但8192点下当前方向估计不够可靠 | 现成法向可解决问题 | 不开发当前方向分支 |
| G2/G3通过，G4失败 | 方向可估，但相对同ESS各向同性没有足够选择性 | 改变带宽就会有效 | 不开发本版 |
| G4通过，G5/G6失败 | 存在选择性，但普通表面或切壁支持/任务位置不满足前提 | 可以只靠降权改善补全 | 停止，记录代价 |
| A通过、B失败 | 首组现象/操纵未在第二批来源确认 | A是稳定机制或B异常可删除 | 停止，不合并重判 |
| 两组几何通过、资源不足 | 几何候选有依据，点云-only当前实现成本不明/超限 | 冷路径部署已通过 | HOLD，不启动正式训练 |
| A/B全部通过 | 指定母版、两批训练来源、固定代理及权重的设计前提获得支持 | 已证实信息混叠有害、已修复厚度、LGCS优于OASG | 仅设计资格 |

SBC和EJTC仍保持正式失败裁决；NCP原生覆盖流失诊断不属于本轮，不并行增加病例/训练。即使 LGCS-P0 完全通过，也不能用它弥补 OASG 的外部基线、LQI及Mamba贡献尚未归因的问题。

## 12. 仅供未来独立协议参考的 LGCS 候选（本轮不得实现/训练）

若 `LGCS_DESIGN_READY_ONLY` 且研究者重新授权，考虑在第4节确定的唯一实际局部聚合调用处，保留原空间分支及全部原生边，增加局部轻量共享映射和几何权重残差；不添加完整 Local Mamba 网络、不改全局序列、不改变 FPS、OASG 及 LQI/FC 接口：

$$ F_i^{new}=F_i^{native}+\rho_i W_o\left(\sum_{j\in N_i}w_{ij}\psi(f_j,r_{ij})\right). $$

其中 ψ/W_o 的真实张量尺寸、是否接入原始特征以及参数量由实际消费者确定；W_o 可考虑零初始化，起点等价并审计梯度（零初始化会使 ψ 的首步梯度可能为0，不能误作失效）。低可信 rho=0 时新增项严格为0。保留原分支意味着不会硬删除跨层/切壁关联，**但端到端学习仍可能损害粗结构**。固定点云权重属于几何门控，不应宣传为新的 SSM 方程。

未来三臂的拟议最小设计：

| 臂 | 路径 |
|---|---|
| R | 原 OASG＋LQI 从头重训，真实有效loss经审计 |
| C | 增加相同轻量残差模块，使用同一 rho、邻域、特征维度、初始化及 ESS 匹配各向同性权重 |
| L | 增加完全同容量残差模块，使用方向权重 |

L−R回答实际性能；L−C回答超越普通局部增强的价值；C−R仅控制新增局部路径。严格等 ESS 不等于等空间范围或等梯度，须报告剩余差异。冻结主端点密 E P95，至少改善 R 0.50 mm/C 0.25 mm、各≥14/21来源改善、区间上端<0、LOO最大<0；粗 E P95 保护、粗/密J P95/覆盖、反向A2/far20、严重病例及真实冷路径同时作为正式门候选。实际门及loss、seed、训练预算需在未来独立文件中正式冻结，不因本附录自动注册。首轮可考虑 D 三臂3900步，但本轮预算始终为0步，不能先启动再补文档。D/C开发资料已反复用于选择，未来必须规划独立确认并披露选择偏差。

若 P0 无资格，直接回到 OASG-PV（有效loss与源码审计、同协议 AdaPoinTr 强基线、OASG 绝对坐标/残差与 token 条件构件、LQI独立贡献、Mamba 对 Transformer 的匹配贡献、效率与独立验证）。不要用“还可以试一个新模块”覆盖预先约定的停止规则。

## 13. 源与参考文献索引

以下内部报告为项目证据来源（实际报告文字/表格与其引用的底层原始文件不同；未独立核验原 JSON、原始数据、checkpoint）。可按报告名称及日期在原项目定位，不编造底层路径：

- [P1] `Cranial_BCSP_FullMamba_BCSP_OASG_总实验报告_zh_v1.md`，2026-11-25，§2–5。任务、模型、四组冻结结果、037病例及迁移边界。
- [P2] `Cranial_BCSP_FullMamba_SCQ_FV_完整实验总报告_zh_2026-11-24_v1.md`，冻结错配、跨折结果、反向风险。
- [P3] `Cranial_BCSP_FullMamba_BCSP_PCAT_完整实验报告_zh_v1`、`Cranial_BCSP_FullMamba_BCSP_FCSP_完整实验报告_zh_v1`，2026-11-19~21，父组机制证据及固定粗结构负结果。
- [P4] 《BCSP-CISC 共享切壁条件化粗查询生成实验报告》v1，2026-11-25（11-26归档），条件可辨识与失败裁决。
- [P5] `BCSP-RBSS_完整实验报告_zh_2026-11-27_v1.md`，§2–6，两级FPS、实际第六层序列修改、几何与冷路径负结果。
- [P6] `Cranial_BCSP_FullMamba_BCSP_EJTC_完整实验报告_zh_2026-11-28_v1.md`，§3、8–10，实际有效loss及区域权衡。
- [P7] `Cranial_BCSP_FullMamba_BCSP_SBC_完整实验报告_zh_2026-11-29_v1.md`，§3–5、10–12，FC接口、有效桥接loss、跨条件停止及局限。
- [P8] `Cranial_BCSP_FullMamba_本轮完整实验报告_zh_2026-11-12_v1`，原保留 grouper、两级512/256流程、局部graph及LQI实际合同。

公开来源（2026-11-29检索；为重点近邻核查，不能代表穷尽最新研究）：

- [L1] Wodzinski et al. High-Resolution Cranial Defect Reconstruction by Iterative, Low-Resolution, Point Cloud Completion Transformers. MICCAI 2023. <https://arxiv.org/abs/2308.03813>；出版链接 <https://doi.org/10.1007/978-3-031-43996-4_32>。
- [L2] Thickness and design features of clinical cranial implants—what should automated methods strive to replicate? 2024. <https://pubmed.ncbi.nlm.nih.gov/38430381/>。
- [L3] SkullBreak/SkullFix dataset and benchmark. 项目冻结 OASG 报告所列发布论文 <https://pmc.ncbi.nlm.nih.gov/articles/PMC8100897/>；SkullFix发布 <https://figshare.com/articles/dataset/SkullFix_-_MICCAI_AutoImplant_2020_Challenge_Dataset/14161307/1>。
- [L4] Towards clinical applicability and computational efficiency in automatic cranial implant design: An overview of the AutoImplant 2021 cranial implant design challenge. 2023. <https://pubmed.ncbi.nlm.nih.gov/37331241/>。
- [L5] Wodzinski et al. Plausible but Unimplantable: A Trustworthiness Audit of Shape Completion Foundation Models for Cranial Defect Reconstruction. 2026预印本。<https://arxiv.org/abs/2610.30035>。
- [L6] Fu et al. CompletionMamba: Taming State Space Model for Point Cloud Completion. IEEE TIP 34, 5473–5485, 2025. 用户提供PDF第4–5页；<https://pubmed.ncbi.nlm.nih.gov/40853794/>；<https://doi.org/10.1109/TIP.2025.3597041>。
- [L7] Mamba3D: Enhancing Local Features for 3D Point Cloud Analysis via State Space Model. ACM MM 2024. <https://doi.org/10.1145/3664647.3681173>；<https://arxiv.org/abs/2404.14966>。
- [L8] Hierarchical Feature Learning for Medical Point Clouds via State Space Model. MICCAI 2025. <https://papers.miccai.org/miccai-2025/0407-Paper1230.html>。
- [L9] FusionMamba: Efficient 3D Point Cloud Completion via Spatially-Aware State Space Models and Multi-Scale Information Fusion. Information Fusion 134, 104378 (2026). <https://www.sciencedirect.com/science/article/pii/S1566253526002575>。
- [L10] BuildingComSSSM: Building point cloud completion with Geometry-Aware Mambas. 2026. <https://www.sciencedirect.com/science/article/pii/S1569843226001858>。
- [L11] A multi-space consistency learning framework for self-supervised point cloud completion. 2026在线。<https://www.sciencedirect.com/science/article/pii/S0020025526013101>。
- [L12] Manifold-Aware Point Cloud Completion via Geodesic-Attentive Hierarchical Feature Learning. IJCAI 2026. <https://ijcai.org/proceedings/2026/184>；<https://doi.org/10.24963/ijcai.2026/184>；<https://arxiv.org/abs/2512.05710>。
- [L13] Geometry-Consistent Robust Learning for sparse point cloud reconstruction. Computers & Graphics 2026. <https://www.sciencedirect.com/science/article/pii/S0097849326002049>。
- [L14] Density-Aware Multi-Level Geometry Enhancement for Mamba-Based Point Cloud Classification. Electronics 15(18), 4191, 2026. <https://www.mdpi.com/2079-9292/15/18/4191>。
- [L15] ORE-Mamba: Objective-Driven Representation Evolution with Mamba for Point Cloud Analysis. 2026-11-09. <https://pubmed.ncbi.nlm.nih.gov/43029869/>；<https://pmc.ncbi.nlm.nih.gov/articles/PMC13766490/>。
- [L16] OmniMamba: a novel Mamba-driven framework for point cloud analysis. 2026. <https://doi.org/10.1007/s10044-026-01688-x>。
- [L17] DyReMamba for efficient point cloud analysis with dynamic reordering and bidirectional state space modeling. 2026. <https://www.nature.com/articles/s41598-026-48606-z>。

## 14. 启动前检查清单（研究者逐项签署）

- [ ] 确认本文仅授权 P0 零训练，原11月30日硬截止不变；批准样本、图代理阈值、方向规格、资源和停止规则。
- [ ] 找到真实 OASG D2-A 最终 checkpoint、源树、配置、冻结索引并自动核对 hash；完成或明确记录有效loss审计缺口。
- [ ] 核验 D训练 manifest、来源隔离、15+15病例确定性名单；冻结全部参数与主调用选择规则。
- [ ] 原 V1 D采样面身份可精确重放；D/G网格和坐标合同一致；GPU运输包只含点云与必要输入侧元数据。
- [ ] 完成所有合成单测；A前两例无hook/hook等价性、模型与RNG冻结；主邻域索引实际消费者已确认。
- [ ] 点云-only权重实现不读取 D-ref/G-score；同ESS对照、回退、unknown、空邻域与多重性处理一致；资源试点通过。
- [ ] A组15例完整冻结，离线参考与几何输出独立；先读几何、后读原生误差，按G0–G7裁决。
- [ ] 仅 A全部通过且剩余预算足够，执行 B15；无改参数、换例或读开发集。
- [ ] 归档所有成功/失败/未执行门、资源、原始身份及协议偏离；按状态机终止；0 optimizer step。
- [ ] 若两组通过，只输出 LGCS_DESIGN_READY_ONLY 并另行批准正式候选；否则按退出策略保留 OASG＋LQI。

**最终原则：先证明真实邻域中有需要研究的现象，再证明点云-only方向机制能选择性改变其几何支持，再决定是否开发网络。P0 是必要性与可操作性筛查，不是补全收益验证、临床验证或创新性证明。**
