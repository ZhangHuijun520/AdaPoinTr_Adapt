# PV1-CB P5 结题报告

**结题状态：核心比较完成，结果按分折裁决报告。** 四组主要比较中，只有 D 折 M8−PCN8 达到 QWIN。M8 对 PCN8 的主终点改善方向跨折一致。M8 与 Ada8-DN 在两折均未建立任一方向的 QNI 或 QWIN。

[论文主表与附表](PV1_CB_P5_论文主表与附表_v1.md)

## 目标与实验设计

评估 OASG＋LQI 的 M8 主方法在颅骨缺损 Native 8K、固定训练预算下，相对经典 PCN8 和直接技术母版 Ada8-DN 的补全质量和计算成本。T8 保留为次要参照。PCN8 保留 512 粗点与 16 子点设计，Ada8-DN 保留 Native 去噪辅助训练，M8、T8、Ada8-DN 各输出 256 粗点与 8,192 密点。每个核心训练臂按每折 3,900 步固定预算比较，开发评分按病例配对并在来源级汇总。

## 执行与证据

- 技术准入定位了 Ada8-DN 的两个未参与前向的 LayerNorm 参数，精确修订梯度守卫后完成正式准入。PCN8_D 首次训练预检出现曝光账本字段读取问题，修订后完成正式训练。四次新训练的审计覆盖初态、起始 RNG、批序、曝光和末步权重。
- 本轮生成 420 份基线预测，并纳入 420 份历史 M8／T8 冻结预测。统一评分共 840 条模型记录，粗点与密点合计 1,680 条阶段记录。P5 从逐例账本复算了四臂在两折、两级输出上的 176 项绝对指标均值与区间，并与冻结汇总一致。严重例数独立从账本计数。
- P4 v1 缺少构造核验所需的 preload_sha256，首个单元在加载末步权重和上卡前停止。随后完成失败冻结审计、修订请求绑定和启动检查。v2 使用新路径完成 144 个单元，记录 1,520 次预热、6,592 次正式测量和 208 次独立副本更新，正式权重更新为 0。正式后审计逐件核验测量及日志哈希并重算结果。

## 质量裁决

| 折 | 主比较 | E P95 差［95% 区间］（mm） | 改善来源 | 严重例数，候选／参照 | 正向判断 |
|---|---|---|---|---|---|
| D | M8 − PCN8 | -4.62 [-5.84, -3.48] | 21/21 | 2／14 | QWIN |
| D | M8 − Ada8-DN | -0.46 [-1.04, 0.15] | 14/21 | 2／4 | P-SAFE 未过 |
| C | M8 − PCN8 | -9.81 [-13.14, -7.41] | 21/21 | 2／23 | P-SAFE 未过 |
| C | M8 − Ada8-DN | -0.44 [-1.61, 0.56] | 11/21 | 2／3 | P-SAFE 未过 |

- D 折 M8 对 PCN8 的质量胜出伴随更高成本。热推理中位约为 PCN8 的 32.27 倍，完整训练步约为 2.46 倍。
- C 折 M8 对 PCN8 的 E P95 在 21 个来源全部改善，严重总数由 23 降至 2。两例仅 M8 严重，超过预注册允许的一例，因此未达到 QWIN。病例级转移应与严重总数一起呈现。
- D 折 M8 对 Ada8-DN 有八项保护超限，反向 A2 P95 增加 8.141 mm，J@2 下降 8.959 个百分点。C 折 J@2 下降 3.623 个百分点，有两例仅 M8 严重，E P95 区间上端为 +0.559 mm，超过 QNI 上限。
- T8 对 PCN8 两折均达到次要 QWIN。T8 对 Ada8-DN 仅 D 折达到次要 QWIN，C 折 J@2 保护门未过。

## 资源判读与论文证据边界

PCN8 两折均有最低热推理、端到端热时延及完整训练步耗时。T8 相对 M8 的热推理中位时延两折均下降约 39%，完整训练步下降约 15% 至 17%。各臂热路径的会话漂移均低于 10% 标记线。P4 资源作为独立比较轴，质量门槛和比较优先级沿用预注册方案。

结论适用于本轮 8K、固定训练预算、冻结开发来源与所测 GPU。每折每臂保留单个末步模型，来源 bootstrap 区间不含训练种子变异。绝对值的多个关联指标用于描述误差表现，不能视为相互独立的确认。架构容量匹配、充分训练、Mamba 单模块因果贡献和临床适用性超出本轮证据。可选 GDN 和 PV1-GEN 不属于本次结题的实测结果。

## 证据索引

- [OASG-PV_PV1-CB_经典基线与直接技术母版同协议验证_正式实验计划书_2026-12-09_v2.md](<OASG-PV_PV1-CB_经典基线与直接技术母版同协议验证_正式实验计划书_2026-12-09_v2.md>) · SHA256 `b5cf20037096f53b3dbce0471b916c9d1b154b20febf88c847a303ef5afca674`
- [PV1_CB_CD_native420_CPU_scoring_readonly_audit_v1.json](<native_cd420_preparation_v1/cpu_scoring_preparation_v1/PV1_CB_CD_native420_CPU_scoring_readonly_audit_v1.json>) · SHA256 `61d4b17635119c470befca5e28598f100f9e9410a8404de3b6e8d1e770e26355`
- [PV1_CB_CD_native420_quality_adjudication_v1.json](<native_cd420_preparation_v1/cpu_scoring_preparation_v1/PV1_CB_CD_native420_quality_adjudication_v1.json>) · SHA256 `ddd34cfb33e87101b7d264a52476e2b0fdfcb4d7c1ca8f3907e540ab65506303`
- [PV1_CB_P4_same_gpu_measurement_mrb8dn_formal_measurement_readonly_audit_v2.json](<p4_measurement_preparation_v2/transport_mrb8dn_v2/PV1_CB_P4_same_gpu_measurement_mrb8dn_formal_measurement_readonly_audit_v2.json>) · SHA256 `cbf11d608c520cc1731647861ed8548f2d05a037cdf95d323a7909f44b40b21e`
- [PV1_CB_P4_质量与成本联合裁决_v1.md](<PV1_CB_P4_质量与成本联合裁决_v1.md>) · SHA256 `002feb80a109eb1905dd323827f68fe1c4dc80e085569c695cc4d7c439ef2ef1`
- [PV1_CB_P5_论文主表与附表_v1.md](<PV1_CB_P5_论文主表与附表_v1.md>) · SHA256 `d239d10cd5c948a35fa381a3852febfca7c6767fba9622ee668a5c67d8be02d7`
