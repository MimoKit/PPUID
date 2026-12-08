# PPUID

<p align="center">
  <a href="https://github.com/MimoKit/PPUID"><img src="./ICON.png" width="160" alt="PPUID ICON"></a>
</p>

<h1 align="center">PPUID</h1>
<h4 align="center">✨ 基于 GsCore 框架的《星布谷地》查询插件 ✨</h4>

<div align="center">
  <a href="https://github.com/Genshin-bots/gsuid_core">早柚核心</a> &nbsp;·&nbsp;
  <a href="https://github.com/MimoKit/PPUID/issues">问题反馈</a>
</div>

<br/>

## 丨安装

本插件是 [早柚核心](https://github.com/Genshin-bots/gsuid_core) 的扩展插件，须先完成 GsCore 部署。

```bash
cd gsuid_core/gsuid_core/plugins
git clone https://github.com/MimoKit/PPUID
```

重启 GsCore 后在聊天窗口发送：

```text
pp扫码登录
```

扫码完成后会自动推送星球名片。

<br/>

## 丨指令

前缀 `pp` 不可省略。

| 指令 | 说明 |
| --- | --- |
| `pp扫码登录` | 扫码绑定米游社账号，别名 `pp登录`、`pp登陆`、`pp扫码登陆` |
| `pp退出登录` | 删除本地保存的账号信息，别名 `pp退出登陆`、`pp登出` |
| `pp卡片` | 查询星球名片，别名 `pp名片` |
| `pp刷新卡片` | 重新拉取并渲染名片，别名 `pp刷新名片` |
| `pp签到` | 星布谷地每日签到 |
| `pp开启自动签到` | 按配置时间自动签到 |
| `pp关闭自动签到` | 关闭自动签到 |

登录、退出登录仅支持私聊。

<br/>

## 丨配置

在网页控制台的插件配置页调整。

| 配置项 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- |
| 缓存头像 | 开关 | 关 | 头像与友邻图标下载一次后本地复用 |
| 登录后自动发送名片 | 开关 | 开 | 扫码完成即推送名片 |
| 自动签到总开关 | 开关 | 关 | 关闭时用户的 `pp开启自动签到` 不生效 |
| 每日自动签到时间 | 时间 | 08:00 | 北京时间，仅在总开关开启时生效 |

<br/>

## 丨说明

- 账号数据保存在插件自己的 `PPUIDAccount` 表，不写入核心的 `GsUser` / `GsBind`。
- 名片由 HTML 渲染，需要 Playwright 的 chromium，GsCore 启动时会自动对齐版本。
- 签到接口依赖登录时获取的 Cookie，Cookie 失效需要重新扫码。
