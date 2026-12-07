# PV-SCALE G1 独立 SAP 环境安装方案 v1

日期为 2026-12-06。状态为方案冻结，待单独授权安装。

## 设备与写入边界

- 容器 `shu-common-25721452-notebook-nv0dr7-0`，命名空间 `shu-ai`，UID 1000。GPU UUID `GPU-8871928d-7504-c5fe-1c06-8c436f9e56d5`。上次只读回执 SHA256 为 `4db5bc1c8a1bddd40eab3b942ad6f8dd78115ffd9b6a84165f614a01deca3928`。
- 持久根目录 `/home/jovyan/pv_scale_sap`，环境 `/home/jovyan/pv_scale_sap/env`，SAP 源码 `/home/jovyan/pv_scale_sap/shape_as_points`，安装证据 `/home/jovyan/pv_scale_sap/evidence`。
- 临时根目录 `/tmp/pv_scale_sap_nv0dr7_v1`。Conda 包缓存、候选包、编译目录、临时 HOME、pip 缓存及 CUDA 缓存全部指向该目录。现有 Conda 只作为环境创建工具。创建前检查两个根均不存在且不是符号链接，确认父目录和挂载，独占创建；冲突即停。
- 持久盘启动余量至少 16 GiB。单独挂载的临时盘余量至少 8 GiB，如两根共享挂载则启动余量至少 20 GiB。持久树新增上限 6 GiB，临时树峰值上限 6 GiB，两树合计上限 12 GiB。执行时定期记录实际占用与两处剩余量，持久盘剩余低于 8 GiB、临时挂载剩余低于 4 GiB 或任一上限触发即停。若共享挂载则至少保留 8 GiB。停止后留存已产生的证据和产物，清理另行决定。
- 安装上限 120 分钟，PyTorch3D 编译并行度上限 `MAX_JOBS=2`，固定 `CUDA_HOME=/usr/local/cuda`、`TORCH_CUDA_ARCH_LIST=8.9`，编译前重验 nvcc 11.8 和 GCC/G++。在编译段前复核容器内存限额和当前占用。

## 固定直接依赖

| 层 | 固定版本和来源 |
|---|---|
| 环境与构建 | Python 3.10.20（conda-forge，linux-64）、pip 24.3.1、setuptools 75.6.0、wheel 0.45.1、ninja 1.11.1.3 |
| PyTorch | torch 2.4.1+cu118、torchvision 0.19.1+cu118，PyTorch 官方 CUDA 11.8 wheel |
| SAP | autonomousvision/shape_as_points commit `a094733f127b9be888aa8728d41cca3dd9b36394`，MIT |
| PyTorch3D | 0.7.8，facebookresearch/pytorch3d commit `75ebeeaea0908c5527e7b1e305fbc7681382db47`，在已锁定 CUDA/PyTorch 环境编译，强制 CUDA 扩展，禁止 CPU 自动降级 |
| Torch Scatter | 2.1.2+pt24cu118，PyG 的 cp310 linux_x86_64 wheel |
| 数值和几何 | numpy 1.26.4、scipy 1.11.4、scikit-image 0.22.0、trimesh 3.23.5、libigl 2.5.1、open3d 0.19.0、plyfile 1.0.3、pykdtree 1.3.12 |
| 入口与辅助 | iopath 0.1.10、PyYAML 6.0.2、matplotlib 3.8.4、imageio 2.34.2、tensorboard 2.17.1、tqdm 4.67.1、av 12.3.0 |

PyTorch3D 0.7.8 上游安装说明列出 PyTorch 2.4.1。此版本组合为 G1 的兼容性候选，安装及运行实证待取得。官方 SAP 历史环境用作依赖接口参考。尤其核对 libigl 的旧几何 API、Open3D 的动态库依赖、CUDA 扩展装载及坐标输入路径。

- [SAP 环境文件](https://raw.githubusercontent.com/autonomousvision/shape_as_points/a094733f127b9be888aa8728d41cca3dd9b36394/environment.yaml)
- [PyTorch3D 固定提交安装说明](https://raw.githubusercontent.com/facebookresearch/pytorch3d/75ebeeaea0908c5527e7b1e305fbc7681382db47/INSTALL.md)
- [PyG CUDA wheel 索引](https://data.pyg.org/whl/torch-2.4.0%2Bcu118.html)

## 获批后的安装与验收顺序

1. 重验设备、目录、存储、Linux ABI 及上游可达性。安装操作只准进入上述两个新根。先固定 Conda 显式包清单及 pip 传递依赖解析结果，核验来源、平台、版本、下载体积和实际文件 SHA256。PyTorch/PyG 工件分别从指定官方来源取，普通依赖从 PyPI 获取。传递依赖清单和逐包工件哈希当前待解析，解析后保存清单，在装包前复核。直接依赖有冲突、指定工件不可获取或下载及编译预算越界即停。
2. 从已验工件安装，不让 pip 重解或替换已锁定的 Torch/CUDA 组合。依据固定提交构建 PyTorch3D，保存源码身份、构建日志、wheel SHA256、最终显式环境清单及 `pip check`。
3. 安装后核对模块版本和实际来源路径，检验 `pytorch3d._C`、`torch_scatter`、`igl.adjacency_matrix`、`igl.connected_components` 和 SAP 的优化入口可导入。记录 Torch 编译 CUDA 版本、动态库与模块文件身份。导入核验只作为安装证据，GPU 算子和完整官方 demo 进入后续准入授权。
4. 官方 demo、8K/16K/32K 三档消费验证、合成几何保真和真实病例均另有执行边界。此次方案仅覆盖环境安装与静态验收。安装失败保存回执，不自动重试或换包。
