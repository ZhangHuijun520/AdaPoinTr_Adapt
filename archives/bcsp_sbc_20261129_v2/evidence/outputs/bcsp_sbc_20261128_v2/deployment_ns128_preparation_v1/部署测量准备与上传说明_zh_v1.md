# SBC N／S 部署测量待授权包

请求完整SHA256：`418eeb006b144d9fa25b1fd6d860f056982428c49c0304be3fe4d118491b7de7`。

本轮仅完成本机实施、9项人工CPU合同验证、限定P3与服务器只读就绪核验；没有安装或调用GPU模型。

固定10个训练病例来自此前15例清单，每种缺损按ID取前两例；两种完整Native路径、每臂每例3次测量。8次预热＋120次测量＝128次forward；loss/backward/optimizer step均为0。模型装载及切换在计时外，GPU仅驻留一个模型；冷路径包括输入CPU→GPU传输，热路径在计时前传输输入。结果校验、SMI查询和状态指纹在计时外。

原门槛：各路径S/N P50≤1.10、P95≤1.15，peak allocated增量≤16 MiB。全部30个样本参与分位数计算，不筛最快子集。SMI记录为采样最大占用，不宣称捕获瞬时峰值。原跨设备限制保留，CPU通过不代表CUDA测量或时延门通过。

```mermaid
flowchart LR
    A[CPU与只读就绪核验通过] --> B[上传包核验]
    B --> C[单独授权四文件不覆盖安装]
    C --> D[正式安装后冻结审计]
    D --> E[按完整哈希单独授权128次执行]
    E --> F[正式测量后冻结审计]
```

上传本目录transport_vtsubp_v1中的压缩包及同名.sha256、.size文件到服务器/home/jovyan/。随后只读核验，四文件不覆盖安装与128次单次执行各自授权。失败即停，不自动重试。

包：`SBC_NS_deployment128_vtsubp_transport_v1.tar.gz`；19948字节；SHA256 `9b1997018d969a5564614ffd65f39115f20bd148617b0999d1aa509b9cfdf8c7`。

四个载荷：`sbc_deployment_core_v1.py`, `sbc_deployment_worker_v2.py`, `SBC_NS_deployment128_scope_v2.json`, `SBC_NS_deployment128_execution_request_vtsubp_v1.json`。

输入路径修订仅将10个训练输入绑定到已独立核验的历史FoldD目录；病例、逐行字节、归一化、权重、公式及128次预算均不变，首次缺路径记录保留。
