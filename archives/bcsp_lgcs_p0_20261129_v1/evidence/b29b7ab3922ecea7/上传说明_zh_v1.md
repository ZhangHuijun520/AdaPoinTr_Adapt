# LGCS-P0首两例运输包与安装映射

本机冻结及独立回读完成。尚未上传、安装或执行；安装与诊断执行分别授权。

## 上传文件

将本目录以下三个文件原名上传至已确认容器 `iu955s-0` 的 `/home/jovyan/`：

1. `LGCS_P0_first2_native6_iu955s_transport_v1.tar.gz`
2. `LGCS_P0_first2_native6_iu955s_transport_v1.tar.gz.sha256`
3. `LGCS_P0_first2_native6_iu955s_transport_v1.tar.gz.size`

运输包大小：764,019字节。

运输包SHA256：`755b7a684b0be7747e3e95fcd787b8cb94983a5ecedf5d287003f948802c159f`。

包内严格11个普通文件：6份Python源码、4份D/G体数据、1份冻结请求；没有目录条目、软链接、硬链接或额外成员。所有成员已重新解压读取并逐项核验大小和SHA256，没有解压至服务器。

## 安装范围

精确映射：`LGCS_P0_first2_native6_iu955s_install_mapping_v1.json`。

映射SHA256：`48a24ffb077cec0001ad13d6f931db0eab4ea800bf43faa2be98bb7f9bae84ed`。

待另行授权不覆盖安装11个文件、创建2个目录：

- `/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1`
- 上述安装根内的 `raw` 目录。

安装前应重新核验身份、GPU、资源、上传包、57份复用资产、父目录及全部新目标不存在。任何异常即停，不覆盖、不自动重试，不启动测试或模型。部分状态应保留供只读核查，不自动删除或回滚。

## 执行边界

请求SHA256保持不变：`63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0`。

仅两例、最多6次完整Native forward、0 loss／backward／optimizer step。安装不代表执行授权。安装后须独立正式只读冻结审计，再按完整请求哈希单独授权执行。

原截止2026-11-30 23:59（上海）及资源合同不变。若设备、资源或时间窗口不满足，应HOLD，不能因为运输包已生成而自动延长或启动。

下一步仅做上传后的只读核验。
