"""Cloud Alice conversation agent."""

import logging

from aiohttp import ClientError
from homeassistant.components.conversation import (
    AssistantContent,
    ChatLog,
    ConversationEntity,
    ConversationEntityFeature,
    ConversationInput,
    ConversationResult,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.intent import IntentResponse, IntentResponseErrorCode

from .api.quasar import YandexQuasar
from .api.quasar.alice import QuasarAlice
from .api.session import InvalidAuth
from .hass.account import AccountData, get_account_device_info

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry[AccountData],
    async_add_entities: AddEntitiesCallback,
) -> None:
    account = entry.runtime_data
    if account.session.x_token and isinstance(account.cloud, YandexQuasar):
        async_add_entities([YandexConversation(entry, account.cloud.alice)])


class YandexConversation(ConversationEntity):
    _attr_name = "Алиса"
    _attr_supported_features = ConversationEntityFeature.CONTROL

    def __init__(self, entry: ConfigEntry[AccountData], alice: QuasarAlice) -> None:
        self.alice = alice
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = get_account_device_info(entry.entry_id)

    @property
    def supported_languages(self) -> list[str]:
        return ["ru"]

    async def _async_handle_message(
        self, user_input: ConversationInput, chat_log: ChatLog
    ) -> ConversationResult:
        response = IntentResponse(language=user_input.language)

        # Keep Alice's dialog ID in the corresponding HA chat, not globally.
        dialog_id = next(
            (
                item.native["dialog_id"]
                for item in reversed(chat_log.content)
                if isinstance(item, AssistantContent)
                and item.agent_id == self.entity_id
                and isinstance(item.native, dict)
                and "dialog_id" in item.native
            ),
            "",
        )

        try:
            text, dialog_id = await self.alice.ask(user_input.text, dialog_id)
        except (
            ClientError, TimeoutError, ConnectionError, InvalidAuth,
            RuntimeError, ValueError, KeyError,
        ) as err:
            _LOGGER.debug("Alice conversation failed: %s", type(err).__name__)
            response.async_set_error(
                IntentResponseErrorCode.FAILED_TO_HANDLE, "Алиса недоступна"
            )
        else:
            chat_log.async_add_assistant_content_without_tools(
                AssistantContent(
                    agent_id=self.entity_id,
                    content=text,
                    native={"dialog_id": dialog_id},
                )
            )
            response.async_set_speech(text)

        return ConversationResult(
            response=response, conversation_id=chat_log.conversation_id
        )
