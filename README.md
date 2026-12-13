> [!WARNING]
> 本项目是非官方 Home Assistant 自定义集成，未获得华为或 OneConnect 项目方的官方授权、认可或支持。
> 项目用于技术研究和 Home Assistant 实验环境，请遵守相关平台服务条款及适用法律。

---

<p align="center">
  <img src="custom_components/oneconnect_bridge_hw/brand/icon.png" alt="OneConnect Bridge HW" width="160" />
</p>

<h1 align="center">OneConnect Bridge HW</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Home%20Assistant-Custom%20Integration-41BDF5" alt="Home Assistant Custom Integration" />
</p>

## 项目说明

OneConnect Bridge HW 是一个运行在 Home Assistant 中、基于 OneConnect 技术栈并对接华为私有业务链路的 Python 网关实现。

它以标准华为父网关身份接入华为智慧生活，再将 HA 实体映射为子设备注册到华为云端；集成负责父网关配对、云端会话、子设备注册、状态同步和上下行控制，HA 侧通过每个网关独立的 YAML 配置选择华为产品模型和服务映射。

本项目的协议实现和业务边界借鉴了 [OneConnect](https://gitcode.com/ohos-oneconnect/communication_iot_connect)、OneConnect 上游文档（[docs](https://gitcode.com/ohos-oneconnect/docs)）、[ha_hwhomebridge](https://github.com/Wangxiaokang666-666/ha_hwhomebridge) C SDK 的真实运行行为，以及 [huawei-smarthome](https://github.com/xiasi0/ha-huawei-smarthome) 的账号侧云端研究结果。

## 前置条件与限制

- Home Assistant：当前按 2026.10.x 版本验证。
- Python：3.14.2+，跟随当前 Home Assistant Core 运行；不支持脱离 Home Assistant 独立运行。
- 局域网：Home Assistant 主机与华为智慧生活 App 应位于可互通的 IPv4 局域网；配置流中必须手动选择可用网卡。
- 配对网络：选定网卡必须允许 IPv4 多播和 UDP 5683 入站/出站，且 UDP 5683 不能被其他进程占用；容器、虚拟机或 VLAN 环境需要额外放行多播。
- 配对并发：同一 Home Assistant 进程同时只允许一个父网关进行局域网配对；已完成绑定的其他网关仍可保持云端在线。
- 实例数量：最多 3 个父网关实例，每个父网关最多 64 个子设备。

## 快速入门

### 1. 安装

通过 HACS 安装：

1. 打开 `HACS → 集成`，点击右上角菜单并选择“自定义存储库”。
2. 添加仓库地址 `https://github.com/wangdingfeng/ha-oneconnect-bridge-huawei`，类型选择 `Integration`。
3. 搜索并下载 `OneConnect Bridge HW`。
4. 重启 Home Assistant。

手动安装：

```text
config/custom_components/oneconnect_bridge_hw/
```

重启 Home Assistant。

### 2. 添加父网关

在 Home Assistant 中选择：

```text
设置 → 设备与服务 → 添加集成 → OneConnect Bridge HW
```

配置流中手动选择用于局域网配对的 IPv4 网卡。集成会为该实例生成独立的网关序列号，并启动配对监听。

### 3. 完成配对并上线

1. 从 Home Assistant 持久通知中取得 PIN。
2. 在华为智慧生活中添加网关。
3. 手动输入 PIN 完成局域网配对。
4. 等待父网关完成云端注册并显示在线。

父网关上线后，HA 才创建网关实体；此时可以看到在线状态、网关序列号和子设备数量。

### 与旧版 OneConnect Bridge 并行安装

本版本使用独立的 HA 域名 `oneconnect_bridge_hw`，旧版仍使用 `oneconnect_bridge`。两者可以同时安装；配置条目、实体设备标识和 `.storage` 数据目录互相独立。请将本仓库作为 HACS 自定义集成源添加后，单独安装 **OneConnect Bridge HW** 并按新集成流程添加网关。旧版集成和设备条目无需删除；映射配置不会自动从旧版复制到新版。

### 4. 配置并注册子设备

每个父网关都有独立的运行时配置：

```text
.storage/oneconnect_bridge_hw/gateways/<gateway_serial>/mapping.yaml
```

首次添加网关时，集成会从 [default_mapping.yaml](custom_components/oneconnect_bridge_hw/default_mapping.yaml) 复制样例。集成默认仅支持华为为 Home Assistant 构建的专属物模型，按示例填写 `device_type`、启用的服务和对应 HA 实体即可。

如需使用自定义物模型，请自行查阅相关资料，并在配置文件中显式配置对应子设备的注册信息。由此产生的不可控因素及法律责任由您自行承担。

仓库提供的预置子设备模型及其 H5 页面、Profile 见[预置子设备模型](docs/preconfigured-child-products.md)。

每个服务由对应的服务适配器负责特征值、范围、HA 状态读取及 HA 命令调用。适配器开放的 `contract` 字段用于填写单品的 Profile 差异。

完成配置后点击网关设备上的“重载子设备配置”。

### Narwal 扫地机器人扩展

当前源码为 `narwal_r` 的云鲸 J5（产品 ID `2O9P`）提供以下 Bridge 适配能力，示例映射位于 `custom_components/oneconnect_bridge_hw/default_mapping.yaml` 的 `vacuum_002`：

- `action`：将云端动作值映射到 vacuum 的开始、暂停、停止和回充操作；`contract.custom` 可按绑定实体序号调用按钮。
- `battery`：读取绑定的电量 sensor 并上报。
- `gear`：将吸力档位映射到 select 选项；`option_values` 配置云端整数与选项名之间的关系。
- `mode`：支持 climate 和 select 实体，因此可映射 Narwal 的清扫模式。
- `narwalCmd`：使用 `contract.topics` 白名单，将 Narwal 命令 topic 转成 HA 服务调用。可配置按钮、select，以及 `narwal_r.clean_preset` 和 `narwal_r.run_imported_preset` 服务路由；动态服务参数可从请求 payload 读取。

`action.custom` 和 `narwalCmd.topics` 中的序号都按绑定列表从 0 开始。例如 Narwal 示例依次绑定 vacuum、清洗拖布按钮、烘干拖布按钮、定位按钮、集尘按钮，再绑定湿度、清扫模式和吸力 select。使用时应将示例中的 `*.example_*` 实体 ID 替换成 HA 实际实体 ID；不要直接把示例 ID 当作设备实体使用。

`narwalCmd` 只执行配置中明确列出的 topic。它接受请求中的 `topic`、`cmd` 或 `command` 字段（也支持部分嵌套形式）；华为端实际 payload 结构若不同，需要按抓到的报文调整映射。目前地图摄像头图像和华为 `getMap` 协议尚未接入；耗材、故障等也需要对应实体和服务适配器后才能映射。

### 5. 贡献服务适配器

服务适配器的贡献规则、真实投影验收，以及华为全量 IoT 目录和 Profile 的查询方法见 [服务适配器贡献说明](docs/service-adapter-contributing.md)。

### 6. 网关故障处理

如果某个网关发生意外故障而无法使用，请先备份该网关对应序列号目录下已经配置的 `mapping.yaml` 文件，再在 HA 中删除对应序列号的 OneConnect Bridge HW 网关，最后重新添加网关。删除前请务必完成备份，否则已配置的子设备映射可能丢失。

## 相关项目

- [OneConnect](https://gitcode.com/ohos-oneconnect/communication_iot_connect) 上游
- OneConnect 上游文档（[docs](https://gitcode.com/ohos-oneconnect/docs)）
- [ha_hwhomebridge](https://github.com/Wangxiaokang666-666/ha_hwhomebridge)
- [huawei-smarthome](https://github.com/xiasi0/ha-huawei-smarthome)

## 许可

Apache License 2.0，详见仓库根目录的 [LICENSE](LICENSE)。
