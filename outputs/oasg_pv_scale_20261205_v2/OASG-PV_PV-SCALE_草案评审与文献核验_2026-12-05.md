# PV-SCALE 草案评审与文献核验

2026-12-05（北京时间）

## 1. 总体裁决

**建议立项，优先授权 J0。** 草案的两个主问题均有明确研究价值，可以并行获得证据。SCALE-GEO 能在训练新模型前检验给定实体化器是否真的利用并从更多边界点获益。SCALE-MODEL 解决已有论文证据中最缺的同骨架 Mamba–Attention 比较。D 折 8K×16K 四臂应保留为正式核心。首轮先做五例 GT 试点的前置条件和实际 token 的 8K/16K 资源合同，32K 训练、64K 资源、C 复现、迁移以及全量医学计算都应有各自晋级条件。

草案 SHA256 为 `36d90617d94c20cc81484ad5b8599dba2f02c4a33f1b14cee67e3f31a6785fcf`。本次对照了主方法报告、PV-0 的贡献定位、PV-METRIC 总报告、两条桥接正式冻结、S2/S3 及 Native 主表。另只读核查了主方法源码的入口、训练合同、最近邻实现以及公开 SAP 配置。实际硬件与完整执行依赖留给 J0。 [拟正式执行的 v2](OASG-PV_PV-SCALE_高分辨率点云与状态空间扩展性验证_正式实验计划书_2026-12-05_v2.md) · [PV-METRIC 总报告](../oasg_pv_metric_20261205_v2/OASG-PV_PV-METRIC_评价体系标准化与医学几何桥接验证_总实验报告_2026-12-05_v1.md)

## 2. 两个问题的关键证据缺口

### 2.1 点云分辨率和实体化

旧 R1/R2 的真实 CA5 在同一个首来源各 0/5。B-DIAG 确认失败来自边界边关联面数异常。U2/U4 用直接占据绕开这项检查后，仍出现三种不同失效。U2 的薄壳未保留四面体，U2 的分离双块保留了 1,049 个四面体但未占据任何原格架中心，U4 双块生成 93 个占据体素但两个实体核心各为零。开放曲板有一个漏检的 U4 也不能凭缩小门槛弥补主体核心缺失。结合 PV-METRIC 的 G8 低容差对照，可以预期更密边界改善某些参考面覆盖，不能仅由近邻覆盖推得合法闭合实体会形成。 [B-DIAG](../oasg_pv_metric_20261205_v2/sens_bridge_j0_v1/preparation_v1/remaining8_v1/B_DIAG_all10_formal_readonly_freeze_v1.json) · [B-TECH](../oasg_pv_metric_20261205_v2/sens_bridge_j0_v1/b_tech_preparation_v1/B_TECH_formal_readonly_freeze_v1.json)

草案将 SAP 作为独立的新候选是合理的。最可能让试验失去解释力的地方是 **提交点数与损失实际消费点数可能不同**。固定官方 teaser 中 `num_points` 和 `n_sup_point` 均设 20,000，层级脚本另外控制格架、迭代和重采样。源代码的这些字段证明有必要逐阶段核对，尚不能仅凭字段名断言真实会截断。v2 把三档原始行的实际消费、内部优化点数、重复索引及无标签输入绑定放在真实 CA5 前。若输入只是在外层写成 32K、内层没有实际增加支持，正式三档试验不成立。 [SAP 固定 teaser](https://raw.githubusercontent.com/autonomousvision/shape_as_points/a094733f127b9be888aa8728d41cca3dd9b36394/configs/optim_based/teaser.yaml) · [SAP 固定层级优化入口](https://raw.githubusercontent.com/autonomousvision/shape_as_points/a094733f127b9be888aa8728d41cca3dd9b36394/optim_hierarchy.py)

低密度采用 R8，高密度使用同一 R 流的嵌套 R16/R32，单独保留历史 G8 作为同点数点位敏感性参考。只有同一算法、同一格架与优化配置、低档科学不达标、高档在 CA/HO 均合格时，才能形成密度相关的 GT 桥接证据。低档崩溃、缺测、内核无法启动或只验证高档属于更弱的证据。CA5 的 20 次是最早真实信号，仍受单一来源约束。若高密度真实 GT 合格，带局部漏覆盖、尾部或异侧点的模型预测仍需 G4 重新准入。 [MedPCFM 评价链](https://arxiv.org/html/2606.24433v1#S4.SS3)

### 2.2 Mamba 的相对价值

物理 8K 输出实际经过 512→256 的前端降采样，主序列自混合长度 256，交织条件长度 512，密点由每父 32 个 FC 子点产生。简单加密最终点数不能验证状态空间的序列扩展。同步增大 N、T 和密输出适合测试系统级扩展；其精度变化仍混有输入密度、前端锚点数量、图邻域物理跨度、查询数量、输出点分布和目标采样预算。四臂以同尺度 M−T 控制替换条件，跨尺度比较以 EQUAL-8K 为主，辅以 COMMON-G8 和 NATIVE-N，任何一口径都无法独自识别“更多 token”的纯效应。

T 保留相同 OASG、图、局部分组、位置、FFN、解码预算，并保留因果条件可见域。其替换的是一个包含运算、门控、局部卷积和参数化方式的模块组合。作为量级提醒，在公开 Mamba-1 默认无投影 bias 且宽 384、expand=2、d_state=16、d_conv=4、dt_rank=24 的典型实现中，一个块约 **964k** 参数，六头、同宽含 bias 的标准 QKVO 约 **591k**。乘以 22 个位置的差约 8.2M，若其他活跃部分相同，相对项目约 39.91M 的登记总量可达约五分之一。实际源码/版本和活跃口径必须以实例量测，估算说明草案的 10% 标线很可能有实际影响。v2 保留该标线作主张约束，并优先如实登记模块族和容量混杂，避免在看到分数后扩大对照网络。 [原主方法报告](../OASG-PV_主方法架构_实验证据与评价体系报告_2026-12-04_v1.md) · [Mamba 官方模块](https://github.com/state-spaces/mamba/blob/main/mamba_ssm/modules/mamba_simple.py)

FlashAttention 减少注意力中间矩阵与内存访问，PTv3 展示了用局部序列化注意力扩大感受野的不同方案。T 应实测实际 SDPA 后端、dtype、因果分支、mask 及回退；仅比较 Mamba 与某个全局注意力实现时，不能把结果扩展到所有注意力。反过来，Mamba 的扫描在固定宽度与状态维度近似线性，现有网络仍有 FPS、KNN、排序、OASG 投影和 Chamfer，如 32K/批8 的一张未分块 FP32 方阵距离就需 32 GiB。要回答“为什么选择 Mamba”，优先报告真实网络和完整训练步的成本，再用局部组件解释。 [Mamba](https://arxiv.org/abs/2312.00752) · [FlashAttention-2](https://arxiv.org/abs/2307.08691) · [PyTorch SDPA](https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.scaled_dot_product_attention.html) · [PTv3](https://arxiv.org/abs/2312.10035)

## 3. 从草案到执行 v2 的关键修改

| 草案要点 | 评审与修订 |
|---|---|
| 一次部署较大的完整路线 | 先 J0，且首轮只做首源密度物化/诊断、SAP 的技术合同及 8K/16K 零更新准入。完整 SENS30/12 与 32K/64R 不挡住最早可回答的问题 |
| 原 U4 的密度机制扩展 | 旧 U2/U4 继续保留失败，U4 双半径诊断移出默认关键路径。若需要额外机制描述，再按固定至多 15 次合成转换单列 |
| 直接运行 SAP 官方配置 | 锁定一次上游与环境，核实任意无向点输入、真实监督消费及三档格架/优化相同。保留独立新合成与旧暴露回归的区分 |
| CA30 可能多档追加选择 | CA5 后按最低合格高密度冻结一个高档及 R8 对照，CA30 数学失败后停止，HO 独立配对、不得替补。完整低档/高档证据与单档可行性单独裁决 |
| 原 v1 文档对 T 主要以“匹配 Attention”表示 | 保留因果掩码与共享子图，增加参数、边界访问和混合器内容查验。必要时限定“架构家族比较”的结论 |
| 一开始测全部尺度、多组重复、可行再解决算子 | 先严测 8K/16K，整网正式热测采用三会话，每会话 20 热身/30 实测，完整 F+B 单列。增加固定 T 的分段资源定位，不把零训练资源当精度。32K/64R 递进 |
| 新内存安全 Chamfer 与 KNN | 增加索引、并列、零距、小差值、前后向图及真实批回归。KNN 须核对 topk 的自身及未排序返回，单有距离相同无法保证梯度等价 |
| 四臂共用历史性能警戒与默认训练资源 | 重训新 M8，原历史仅作漂移背景。工程警戒提出 8.10 mm／严重＞6，注明本轮新决定。同一批大小与 dtype 配对，整组预算先通过 |
| 医学比较的有效率拟定 101/105 | v2 明确沿用既有≥95%即 100/105，同时保留逐来源≥4/5 与独立 GT B/Q 防护。失败原因和复合得分分母公开 |
| 可能把交互或多个指标用作随意晋级 | 预定主要评价口径与终点，满足 G-SAFE 后才评价 G-WIN/R-GAIN。交互的四臂配对用同样本；仅 1 个 seed 的样本区间与种子稳定性分列 |

## 4. 文献核验与对设计的约束

本次在本机 PDF 检阅了直接相关的方法和结果段，并用作者原文、会议或出版商核对关键论断。检索以本次两个决策问题为中心，未做书目穷尽。IEEE 直开部分条目未返回全文，CompletionMamba 用用户 PDF 和机构仓储交叉确认，Correspondence-Aware Chamfer 用用户 PDF 和 DOI 元数据确认。

| 技术依据 | 已核查的事实 | 对本项目的含义 |
|---|---|---|
| Wodzinski、Daniol、Hemmerling、Socha，MICCAI 2023 | 把正值体素转换成体积点，分组输入 32,768，预测 16,384，合并，可选迭代，并进行网格化/体素化。草案原 L1 作者归属应更正 | 高点数颅骨重建有先例，体积点、分组预算、后处理和评分共同决定其结果。[作者原文](https://arxiv.org/abs/2308.03813) |
| MedPCFM，2026 原文 | 确定性 PTv3 配置章节列 2K/16K/32K，主要确定性表 1 对比 2K/16K，生成规模有另一套输入输出点数。体积实验使用 SAP 再体素化 | 支持把一次 SAP 准入作为现实先例。论文使用 Poisson/FPS、联合训练与 GH200 96 GB，不能直接移植其分数、运行资格或成功率。[原文](https://arxiv.org/html/2606.24433v1#S4) |
| MedPCFM-TED，MICCAI SASHIMI 2026 | 神经网络端点蒸馏支持一步生成；体积后处理有多样本聚合、Gaussian splatting、阈值和形态处理 | 网络前向时延、完整实体耗时和聚合点数是不同测量对象。[会议原文](https://papers.miccai.org/miccai-2026-sat/SASHIMI_017.html) · [后处理章节](https://arxiv.org/html/2609.16934v1#S4.SS1) |
| CompletionMamba，IEEE TIP 2025 | 论文含 512 个残骨/部分云采样中心、1024 个初始完整点、多输出密度与结构化 LSM | 已有状态空间补全和多尺度先例。最终点数和实际全局序列长度应分别核算。[机构仓储](https://research-repository.uwa.edu.au/en/publications/completionmamba-taming-state-space-model-for-point-cloud-completi/) · [DOI](https://doi.org/10.1109/TIP.2025.3597041) |
| FusionMamba，2026 与 3DMambaComplete | FusionMamba 结合空间感知混合、局部算子及几何校正，3DMambaComplete 已提出结构化 SSM 补全 | 说明轴定位、局部构造与实际资源路径可能共同决定方法表现。两者是外部技术先例。[FusionMamba](https://www.sciencedirect.com/science/article/pii/S1566253526002575) · [3DMambaComplete](https://arxiv.org/abs/2404.07106) |
| CADD-PCN、Correspondence-Aware Chamfer | 前者改变生成预算在局部的分配，后者指出标准 CD 的多对一匹配与分布偏差 | 点数和点分布需要分开量化，固定每父 32 点应作为受控合同。两篇文献不要求更换本轮损失。CADD-PCN 按在线可核验文章引用，期刊页面列 2027-01-14 刊期。[CADD-PCN](https://www.sciencedirect.com/science/article/pii/S0925231226026895) · [对应感知 CD](https://doi.org/10.1109/ACCESS.2026.3711059) |
| SADG，CVPR 2026；AdaPoinTr | 前者为 prompt/query 交织相关先例，后者为自适应查询和去噪架构 | 保留 LQI 的实际输入生成与可见域，明确 T 的机制身份；完整 AdaPoinTr 同协议属外部基线。[Mamba Learns in Context](https://arxiv.org/abs/2603.20739) · [AdaPoinTr](https://arxiv.org/abs/2301.04545) |
| 《Plausible but Unimplantable》与医学评价方法 | 颅骨任务的合理外观与植入相关几何受不同限制，原数学指标仍需与具体对象匹配 | 以真实实体/分区与失败分母报告，临床适配证据另计。[2026 预印本](https://arxiv.org/abs/2610.30035) · [AutoImplant 2021 评价](https://autoimplant2021.grand-challenge.org/evaluation_ranking/) · [Metrics Reloaded](https://www.nature.com/articles/s41592-023-02151-z) |

## 5. 当前能做的首步

确认 v2 后仅开启 **J0 本机只读差量核对**，优先锁定原 D2 A 权重、现用活跃图、训练批序、F/R 原始采样与角色、CA5/新 SENS 固定名单。同步输出两份各自可阻断的准备凭据，一份针对 SAP 的实际输入与运行环境，一份针对同设备 8K/16K 的原入口回归与资源曲线。本次评审未安装依赖、未生成真实高密度点集、未开启 HO、未进行训练或新模型前向。
