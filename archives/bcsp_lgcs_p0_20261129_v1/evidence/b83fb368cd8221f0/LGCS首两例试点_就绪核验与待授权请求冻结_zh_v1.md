# LGCS-P0首两例试点：就绪核验与待授权请求冻结

日期：2026-11-29（Asia/Shanghai）

## 结论与授权边界

本轮已完成已确认容器的只读就绪核验、本机专用短入口及人工CPU合同验证、P3核对和最终待授权请求冻结。**未上传、未安装、未创建服务器目录或控制文件、未启动真实病例诊断。**

最终请求：`final_freeze_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json`。

完整SHA256：

`63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0`

该哈希标识本轮冻结请求，不表示已获得安装或执行授权。实际执行仍须单独明确授权；失败即停，不自动重试或resume。

## 当前设备与资源

用户已明确确认容器 `shu-common-25721452-notebook-iu955s-0`。

|项目|只读核验结果|
|---|---|
|GPU|NVIDIA GeForce RTX 4090 D|
|GPU UUID|`GPU-8d14c403-a24c-d914-a68d-9eb0f8544fff`|
|Driver|550.107.02|
|总显存|24,564 MiB|
|首次查询占用／空闲|2／24,210 MiB；无计算进程|
|磁盘|约21.13 GiB可用，以JSON中的实测字节为准|
|Python|3.10.20；`/opt/conda/envs/adapointr-mamba/bin/python3.10`|
|软件元数据|Torch2.4.1+cu118、NumPy2.2.6、timm1.0.27；CUDA构建11.8|

服务器查询仅使用标准库、文件哈希和nvidia-smi，没有导入Torch或执行CUDA。首版元数据解析未覆盖带类型注解赋值，CUDA字段返回null；随后只读解析AnnAssign，明确确认11.8，旧查询记录保留。

这些是瞬时读数，不保证执行时仍然空闲。启动前必须重新核验GPU身份、占用、输入和目标状态。

母版训练使用的GPU／driver与当前设备不同。首两例只在当前同一设备内比较无观察与有观察输出；不能据此宣称历史设备原生预测逐字节复现，也不将CPU人工测试等同真实CUDA通过。

## 冻结资产与目标路径

57份拟复用资产已逐文件核验：56份已知依赖、provider、冻结项目源码／配置／清单、两份输入和母版权重，以及1份追加核验的OASG资源监督工具。大小和SHA256均一致，无缺失或不匹配。

母版为OASG A_D、seed2026112102、epoch99／step3900；权重SHA256保持：

`90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048`。

已只读核验以下三个新目标不存在，父目录规范、可写且无祖先符号链接：

1. 安装根：`/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1`
2. 输出根：`/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_v1`
3. 启动证据根：`/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_launch_v1`

两例D／G原始体数据未在本轮限定已知服务器位置确认。没有扩大为全盘搜索；已重算本机四份冻结原件哈希，全部与原manifest一致，列入新运输资产。G仅供CPU参考分区，不进入原生模型或点云候选方向。

## 短入口与CPU验证

`lgcs_pilot2_entry_v1.py`完成以下接入：原注册seed-builder的实际守卫核对、原始OASG＋LQI构造、完整权重严格加载、实际观察器接入、精确D行回放、逐字节Native等价、全参数／buffer／随机状态证据、点云参考权重冻结，以及全主中心参考图试点。

没有修改冻结母版、seed-builder守卫、训练目标、原采样器或观察器冻结快照。参考图按中心复用同源有界搜索；人工对照验证其分类与未复用版本一致，不改变距离阈值。没有按结果抽取少数中心替代8192个主中心。

`lgcs_pilot2_launcher_v1.py`只允许新证据根和一次子进程调用，设置墙钟超时，无重试循环。短入口要求单独的请求／授权／runtime哈希绑定，成功输出前记录真实调用与资源；异常保存失败记录，不伪造completion。

人工CPU最终10项合同检查通过，涉及：

- 精确哈希授权、固定两病例和6次上限、调用顺序。
- Native、D回放、点云权重、G参考四阶段的文件边界。
- 同源图搜索复用与原分类等价；空支持和PCA回退的零差记账。
- 原注册seed构造路径静态核对、完整权重strict加载、无loss／backward／step调用。
- 真实`main()`的授权—启动—资源采样—完成／失败收尾流程，但数值执行体为人工夹具。
- 单次launcher的超时与新路径合同。

首批短入口CPU测试曾因人工`sys.flags`夹具缺少`ignore_environment`导致标准库locale导入失败。已保存失败回执；只修正夹具保留原flags字段。随后验证通过，再增加权重接入检查及最终证据字段后完成最终批次。上述检查没有运行完整Mamba、原生CUDA KNN/FPS或真实患者数组。

## 最终试点合同

|项目|冻结范围|
|---|---|
|病例|`train__031__bilateral`、`train__025__frontoorbital`，A组预先固定前两例|
|模型|固定同一OASG A_D权重；batch1，8192输入／8192输出，256 query|
|调用|每例1次baseline＋2次observed；最多6次完整forward|
|更新|0 loss、0 backward、0 optimizer step；不训练、不BNCal|
|等价|有序Q/P逐字节一致；实际KNN／FPS重复一致；参数／buffer／RNG保持|
|参考|全部主中心；精确D行回放；CPU独立D／G共享网格；不读B组|
|墙钟|本试点3600秒；包含构图的每例参考600秒，监控间隔2秒|
|资源|RSS12GiB；Torch峰值20GiB；设备占用≤22528MiB；启动空闲≥20480MiB；磁盘保留≥4GiB|
|输出|本请求总输出≤1GiB；观察器单份张量trace≤256MiB；原计划总4GiB上限保持|
|截止|2026-11-30 23:59（上海），不延长；6次计入原34次上限|

逐例点云权重为CPU C/L/C0/U参考；本请求不宣称完成16方向null的科学统计、候选GPU几何核与CPU数值对照或部署计时。这些未完成事项保留，不能因首两例输出成功就自动登记完整`P0A_READY`或运行其余A病例。

参考图全体积成本尚未实测，当前Python边表可能触发RSS或600秒资源HOLD。这正是本试点要核验的限制，不以人工小图速度承诺真实病例可完成。单例参考包括构图的连续时限由监控监督，不能只计算查询核时间。

## 下一步与材料

本机待运输索引包含11个文件，共1,435,665字节：4个冻结隔离模块、入口与launcher、4份D/G体数据和最终请求。**本轮尚未创建运输包或安装映射。**

下一步仅冻结最小运输包及不覆盖安装映射；上传核验、安装和单次执行仍按各自边界授权。执行成功后先做独立正式冻结审计，不能直接把试点完成解释为薄层混叠成立。

- `asset_readiness_inventory_v1.json`：56份精确资产核验。
- `support_binding_v1.json`：第57份资源工具核验。
- `final_targets_resources_v1.json`：最终路径与资源快照。
- `cpu_entry_validation_v4/CPU_short_entry_receipt_v1.json`：最终10项合同。
- `final_freeze_v1/P3_and_request_freeze_receipt_v1.json`：P3与请求冻结回执。
- `final_freeze_v1/pending_payload_sources_v1.json`：本机11文件待运输索引。
- `final_freeze_v1/freeze_hash_index_v1.json`：最终产物哈希索引，不自包含。
