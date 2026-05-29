"""Provider Router - 按消息内容自动路由到合适的 LLM 提供商

支持按平台 + 按群组差异化配置：
- 纯文本 → text_provider
- 含图片/语音/视频 → multimodal_provider

路由规则在插件配置中设置，无需外部文件。
"""

import json
import logging

from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register
from astrbot.api import AstrBotConfig, logger
import astrbot.api.message_components as Comp


@register("astrbot_plugin_provider_router", "syr",
          "按消息内容自动路由到合适的 LLM 提供商（图文分离）",
          "1.3.0")
class ProviderRouterPlugin(Star):

    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config
        self.defaults = {
            "text_provider": config.get("default_text_provider", ""),
            "multimodal_provider": config.get(
                "default_multimodal_provider", ""
            ),
        }
        self._debug = config.get("debug", False)
        self._logger = logging.getLogger("provider_router")

    def _parse_rules(self) -> dict:
        """从插件配置解析路由规则"""
        raw = self.config.get("rules", "")
        if not raw or not raw.strip():
            return {}
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            self._logger.error("Provider router: 规则 JSON 解析失败: %s", e)
            return {}

    def _resolve_rule(self, event: AstrMessageEvent) -> dict:
        """根据平台和群组 ID 解析路由规则"""
        rules = self._parse_rules()
        platform_rules = rules.get("platforms", {})
        if not platform_rules:
            return self.defaults

        platform_name = event.get_platform_name()
        group_id = event.get_group_id()

        rule = platform_rules.get(platform_name)
        if not rule:
            return self.defaults

        text_fallback = self.defaults.get("text_provider", "")
        multimodal_fallback = self.defaults.get("multimodal_provider", "")

        # 群聊 → 检查是否有群组覆盖
        if group_id:
            groups = rule.get("groups", {})
            group_rule = groups.get(group_id)
            if group_rule:
                merged = {}
                merged["text_provider"] = group_rule.get(
                    "text_provider", rule.get("text_provider", text_fallback)
                )
                merged["multimodal_provider"] = group_rule.get(
                    "multimodal_provider", rule.get("multimodal_provider", multimodal_fallback)
                )
                return merged

        # 平台级规则
        return {
            "text_provider": rule.get("text_provider", text_fallback),
            "multimodal_provider": rule.get("multimodal_provider", multimodal_fallback),
        }

    @filter.event_message_type(filter.EventMessageType.ALL, priority=1)
    async def route_by_content(self, event: AstrMessageEvent):
        """根据消息内容和来源平台自动路由"""
        platform_name = event.get_platform_name()
        group_id = event.get_group_id()
        sender = event.get_sender_id()

        messages = event.get_messages()
        has_multimodal = any(
            isinstance(m, (Comp.Image, Comp.Record, Comp.Video))
            for m in messages
        )

        rule = self._resolve_rule(event)
        provider = rule["multimodal_provider"] if has_multimodal else rule["text_provider"]

        if self._debug:
            comp_types = [type(m).__name__ for m in messages]
            self._logger.info(
                "platform=%s group=%s sender=%s components=%s multimodal=%s selected=%s",
                platform_name, group_id or "(none)", sender,
                comp_types, has_multimodal, provider or "(none)",
            )

        if provider:
            try:
                event.set_extra("selected_provider", provider)
            except Exception as e:
                self._logger.error("设置 provider 失败: %s", e)
