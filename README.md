# Provider Router

按消息内容自动路由到合适的 LLM 提供商——纯文字用一个模型，含图片/语音/视频时自动切换到另一个。

## 安装

在 AstrBot 插件市场搜索 **provider_router**，点击安装即可。

或手动填入仓库地址：

```
https://github.com/SaltyF111sh/astrbot_plugin_provider_router
```

## 配置

安装后在 AstrBot WebUI 管理面板的插件配置页设置：

| 配置项 | 说明 |
|--------|------|
| `default_text_provider` | 纯文本消息默认使用的提供商，留空则由会话当前提供商处理 |
| `default_multimodal_provider` | 多模态消息默认使用的提供商 |
| `rules` | 平台/群组路由规则（JSON），空则仅使用兜底配置，见下方详细说明 |
| `debug` | 开启后输出路由决策日志（在 AstrBot 控制台查看） |

### rules 格式

`rules` 是一个 JSON 字符串，在 WebUI 的文本框中直接填入。完整结构：

```json
{
  "platforms": {
    "aiocqhttp": {
      "text_provider": "deepseek/deepseek-v4-flash",
      "multimodal_provider": "openai/gpt-4o",
      "groups": {
        "123456789": {
          "text_provider": "openai/gpt-4o-mini"
        },
        "987654321": {
          "text_provider": "deepseek/deepseek-v4-flash",
          "multimodal_provider": "openai/gpt-4o"
        }
      }
    },
    "weixin_oc": {
      "text_provider": "deepseek/deepseek-v4-flash",
      "multimodal_provider": "openai/gpt-4o"
    }
  }
}
```

### 平台名说明

| 平台名 | 对应平台 |
|--------|---------|
| `aiocqhttp` | QQ（OneBot v11 协议） |
| `weixin_oc` | 微信个人号 |

### 配置示例

**场景一：QQ 纯文字用 DeepSeek，含图用 GPT-4o；微信群全部用 GPT-4o-mini**

```json
{
  "platforms": {
    "aiocqhttp": {
      "text_provider": "deepseek/deepseek-v4-flash",
      "multimodal_provider": "openai/gpt-4o"
    },
    "weixin_oc": {
      "text_provider": "openai/gpt-4o-mini",
      "multimodal_provider": "openai/gpt-4o-mini"
    }
  }
}
```

**场景二：QQ 群里大部分用默认，但指定某个群单独用某个模型**

```json
{
  "platforms": {
    "aiocqhttp": {
      "text_provider": "deepseek/deepseek-v4-flash",
      "multimodal_provider": "openai/gpt-4o",
      "groups": {
        "123456789": {
          "text_provider": "openai/gpt-4o-mini",
          "multimodal_provider": "openai/gpt-4o-mini"
        }
      }
    }
  }
}
```

**场景三：只想配兜底，不用 rules**

留空 `rules`，只设置 `default_text_provider` 和 `default_multimodal_provider` 即可。此时所有平台的所有消息都走兜底配置。

### 路由优先级

```
群组规则（groups 内） > 平台规则 > 兜底配置（default_*）
```

群组规则可以只覆盖 `text_provider` 或 `multimodal_provider` 中的一项，另一项继承平台规则。

## 工作原理

每条消息进入时，插件拦截并检查：

1. 消息中是否有 `Image` / `Record` / `Video` 组件？
2. 根据来源平台和群组查找对应的提供商配置
3. 通过 `event.set_extra("selected_provider", ...)` 通知 AstrBot

优先级：群组规则 > 平台规则 > 兜底配置

## 开源协议

AGPL-3.0
