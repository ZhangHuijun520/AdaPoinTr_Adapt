# BCSP-SBC P0a 本机只读差量核对

日期：2026-11-28。范围：本机历史文件、冻结源码AST、checkpoint字节与安全元数据读取；没有构造模型、forward、loss、backward、optimizer step、CUDA初始化或服务器操作。新写文件仅为核对记录，没有SBC实现、批序、运输包或执行请求。

## 1. 结论

**本机资产差量核对通过，附一项必须带入后续实现的历史loss报告更正。** 可以据此提出最小隔离实现范围；不等于带域支持、数值合同、CUDA或训练准入通过。

## 2. 母版身份

选定OASG A／Fold D／模型seed2026112102，epoch99、step3900。本机文件：

`E:/ResearchBackups/AdaPoinTr/BCSP_OASG/2026-11-25_archive_v1/checkpoints/OASG_A_D_seed2026112102_epoch99_step3900.pth`

- 大小478,859,115字节。
- 实测SHA256：`90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048`。
- 与OASG第二种子正式训练回执及主结果索引一致，内部run identity为A/D/2026112102。
- 采用`torch.load(weights_only=True, map_location='meta')`只读安全元数据；没有不安全pickle回退、模型构造或tensor forward，也不加载optimizer用于续训。
- 原模型总参数39,907,012为正式构造回执记录；FC参数形状另由本次实际checkpoint元数据核对，不混作本次重新构造模型实测。

## 3. FC真实接入边界

唯一可训练注册模块为`decode_head`，4个张量：

| checkpoint键 | 形状 | 元素数 |
|---|---|---:|
| decode_head.layer.fc1.weight | 512×768 | 393216 |
| decode_head.layer.fc1.bias | 512 | 512 |
| decode_head.layer.fc2.weight | 96×512 | 49152 |
| decode_head.layer.fc2.bias | 96 | 96 |

合计442,976个参数，约占整网1.11%。FC无持久buffer；其激活是GELU，dropout默认0。所有其他参数、包括`increase_dim`和`reduce_map`均不在可训练集合，全部持久buffer冻结。

真实路径由冻结AdaPoinTr源码与Mlp源码确认：

```mermaid
flowchart LR
  accTitle: SBC原生FC静态消费者路径
  accDescr: reduce_map冻结，输入384维，FC内部池化拼接至768维
  A[全局1024 + query384 + Q3] --> B[冻结 reduce_map 1411到384]
  B --> C[H: B乘256乘384]
  C --> D[FC内部max池化并拼接到768]
  D --> E[Linear 768到512 / GELU / Linear到96]
  E --> F[偏移 B乘256乘32乘3]
  Q[冻结 Q] --> G[原生父点相加并展平8192点]
  F --> G
```

`input_dims=768`是头内拼接后的MLP宽度，不意味着外部缓存H应为768维。缓存应捕获真实`reduce_map`输出和消费者所用Q，保持父组顺序。历史FCSP采集代码可作为观察接口参考，不能复用其G2缓存、残差头或训练逻辑当作本次OASG母版缓存。真实hook、数值回放及B1/B8差异尚需后续最小实现验证。

## 4. 原有效L0与历史报告口径更正

绑定原AdaPoinTr源码SHA256：`1f3eb07ad0c3e2f78756682dcb273d745939dc7efda5563c6528915d6d89a1d4`；Chamfer包装SHA256：`6456934164750c2d326236effe4827dc37c77a7d6d915d3c28fa65a90a9b1c50`；原训练runtime SHA256：`09973e15bfebe820f39bed550b809e814a4b14c022b22863946ad25f3c5dd292`。

配置为fine_coverage_weight=1、fine_local_weight=0、denoise_weight=0。**这些值并不关闭coarse损失。** 原`get_loss`实际执行：

1. `loss_coarse = self.loss_func(pred_coarse, gt)`。
2. `loss_fine`为原密双向L1 Chamfer，方向权重均为1，局部patch项权重0。
3. `loss_recon = loss_coarse + loss_fine`；本次启用基座无新增几何guard项。
4. 返回`(loss_denoised, loss_recon)`，训练runtime把它们命名为`sparse, dense`并相加。

因此原生有效重建目标是：

\[
L_0=CD_{L1}(Q,G)+CD_{L1}(P,G),
\qquad CD_{L1}(X,Y)=\tfrac12[\operatorname{mean}_{x\in X}\min_y\|x-y\|_2+\operatorname{mean}_{y\in Y}\min_x\|y-x\|_2].
\]

原日志`loss_sparse`实际是denoise项，`loss_dense`／`loss_reconstruction`是coarse+fine的合计。此前EJTC总报告由`loss_sparse=0`推断“没有非零coarse Chamfer”不准确；不能继续把这一解释带入SBC。这里保存更正，不覆盖历史报告、请求、评分或FAIL_STOP。

SBC冻结Q后，coarse项对FC梯度为零，但数值必须保留，尤其λ校准的辅助loss/L0分母仍使用完整L0。不能把constant coarse项从数值中删掉而不承认校准合同变化。

原Native eval返回`(Q,P)`，而原`get_loss`要求4/5项training tuple。因此后续需最小隔离loss bridge从原Q/P忠实计算同一有效L0，不要为调用原损失把全模型转为train或启用随机分支。不得引入stable/clamped Chamfer以“修复”零距离梯度；实际cdist-squared/min/sqrt路径的ties与零点行为仍须数值验证。这里没有实际算loss或梯度，不宣称数值等价已经通过。

## 5. 数据、标签、坐标及旧批序

- Fold D训练315例／63来源，开发105例／21来源，训练／开发病例不重叠，绑定原fold和manifest哈希。
- 实际重读全部315份本机point NPZ、标签NPZ及标签回放JSON，校验文件hash、目标8192行FP32数组hash、partial形状／有限性、D-only中心尺度一致。
- 标签`labels_G`为8192行uint8二元值；核对nE/nJ、face_index、face_key哈希及EJTC标签manifest。共2,580,480目标行通过。没有重开原始NRRD或重新生成标签；继承既有面键回放证明，不称重新认证离散解剖几何。
- 原D训练100轮批序文件SHA256：`4f68edd55912be0dccfb3d2a1cc72e499d3d499a36aa5f3788550145b3095720`。它用于确认历史母版与数据身份。
- SBC需要按已确认seed2026112807冻结新的20轮批序；本轮未生成，也不能把旧100轮前20轮直接冒充新协议批序。

## 6. 最小恢复资产与后续实施范围

EJTC服务器标签路径已按精确清单清理。315份标签本机仍可用，合计23,728,409字节，已生成仅含原始路径与文件hash的候选恢复表`label_recovery_candidates_v1.json`。新SBC服务器目标保留null，没有冻结安装映射，也未上传或恢复。

后续必要资产限于：已指定母版或服务器保留的同hash权重、对应冻结模型／factory／Chamfer来源、原D训练输入与目标／fold/manifest、315标签及其行绑定、新SBC隔离入口和配置。旧EJTC最终权重、诊断输出、全部旧上传包、FCSP缓存与历史人工fixture不需要恢复。

建议下一次单独授权的实现边界为：带域／尾部loss及原L0桥接、真实FC消费者采集／缓存回放、仅FC训练适配、针对性人工CPU合同检查。先固定具体文件和调用账本，再实施；本次P0a没有授权这些更改。带域支持、TV、λ、缓存资源和CUDA可行性仍均为未测。

## 7. 状态与下一步

状态：`P0A_LOCAL_ASSET_DELTA_PASS_WITH_LOSS_REPORT_CORRECTION`。

此次结果只支持进入“明确最小实现与人工CPU验证范围”的下一授权节点。尚不能创建可执行训练请求，更不能直接采集315例或启动四臂训练。先把本报告确认的L0公式与FC边界纳入唯一实现合同，再执行人工CPU；GPU试点须随后另行授权。

证据文件：`donor_weight_metadata_v1.json`、`FC_and_actual_L0_static_contract_v1.json`、`D315_label_point_identity_readonly_v1.json`、`label_recovery_candidates_v1.json`及`P0a_local_readonly_delta_receipt_v1.json`，均位于本报告同目录。
