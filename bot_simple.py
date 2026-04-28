"""
Telegram Jira Bot - Простая версия
"""
import os
import certifi
os.environ['SSL_CERT_FILE'] = certifi.where()
os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()

from telebot import TeleBot
from telebot.types import ReactionTypeEmoji
from dotenv import load_dotenv
from parser import parse_message
from jira_client import JiraClient
from logger import logger

load_dotenv()


class SimpleTelegramBot:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.bot = TeleBot(self.token, parse_mode='HTML')
        self.bot_username = "Tommy_jira_Bot"
        logger.info(f"Bot username: @{self.bot_username}")

        # Initialize Jira client
        self.jira_client = JiraClient(
            base_url=os.getenv('JIRA_BASE_URL'),
            email=os.getenv('JIRA_EMAIL'),
            api_token=os.getenv('JIRA_API_TOKEN'),
            project_key=os.getenv('JIRA_PROJECT_KEY'),
            issue_type_id=os.getenv('JIRA_ISSUE_TYPE_ID'),
            geo_field_id=os.getenv('JIRA_GEO_FIELD_ID'),
            payment_field_id=os.getenv('JIRA_PAYMENT_FIELD_ID'),
            status_transition_id=os.getenv('JIRA_STATUS_TRANSITION_ID')
        )
        self.demo_mode = False
        self._setup_handlers()

    def _setup_handlers(self):
        self.bot.message_handler(commands=['start'])(self.cmd_start)
        self.bot.message_handler(content_types=['text'])(self.handle_message)

    def cmd_start(self, message):
        """Handle /start command."""
        demo_note = "\n⚠️ ДЕМО РЕЖИМ: Jira не настроен." if self.demo_mode else ""
        welcome_text = f"""👋 Привет! Я бот для создания тикетов в Jira.

Чтобы создать тикет, упомяни меня в сообщении.

Форматы:
• @{self.bot_username} Stripe
• @{self.bot_username} Германия
• @{self.bot_username} Stripe, Франция

Описание добавляется ко всем Geo.
"""
        self.bot.send_message(message.chat.id, welcome_text)

    def handle_message(self, message):
        """Handle text messages and create Jira tickets."""
        text = message.text
        if not text:
            return

        logger.info(f"Received message from {message.chat.id}: {text}")

        # Parse message
        result = parse_message(text, self.bot_username)

        if result is None:
            logger.info(f"Message ignored (no match): {text}")
            return

        payment, geo_list_normalized, description = result
        logger.info(f"Parsed - Payment: {payment}, Geos: {geo_list_normalized}")

        # Реакция: увидел и пропарсил сообщение
        try:
            self.bot.set_message_reaction(
                message.chat.id,
                message.message_id,
                reaction=[ReactionTypeEmoji(emoji='👀')]
            )
        except Exception as e:
            logger.warning(f"Failed to set reaction: {e}")

        try:
            # Реакция: начинаем создание тикета
            self.bot.set_message_reaction(
                message.chat.id,
                message.message_id,
                reaction=[ReactionTypeEmoji(emoji='👍')]
            )

            if self.demo_mode:
                response_text = f"""🧪 ДЕМО РЕЖИМ - Тикет НЕ создан

💳 Payment: {payment}
🌍 Geo: {geo_list_normalized}
📝 Описание: {description}

Настройте Jira в .env для создания тикетов.
"""
                self.bot.send_message(message.chat.id, response_text)
                logger.info(f"Demo response sent to {message.chat.id}")

                # Реакция: демо-режим (тикет не создан)
                self.bot.set_message_reaction(
                    message.chat.id,
                    message.message_id,
                    reaction=[ReactionTypeEmoji(emoji='🤔')]
                )
            else:
                self.bot.send_message(message.chat.id, "⏳ Создаю тикет в Jira...")

                issue_key = self.jira_client.create_issue(
                    payment=payment,
                    geo_list=geo_list_normalized,
                    description=description
                )

                if issue_key:
                    # Реакция: тикет создан успешно
                    self.bot.set_message_reaction(
                        message.chat.id,
                        message.message_id,
                        reaction=[ReactionTypeEmoji(emoji='🎉')]
                    )
                    response_text = f"""✅ Тикет создан!

📋 Тикет: {issue_key}
💳 Payment: {payment}
🌍 Geo: {geo_list_normalized}
📝 Описание: {description}

Статус: передан на онбординг
"""
                    self.bot.send_message(message.chat.id, response_text)
                    logger.info(f"Created: {issue_key}, Payment={payment}, Geo={geo_list_normalized}")
                else:
                    # Реакция: ошибка создания
                    self.bot.set_message_reaction(
                        message.chat.id,
                        message.message_id,
                        reaction=[ReactionTypeEmoji(emoji='👎')]
                    )
                    self.bot.send_message(message.chat.id, "❌ Не удалось создать тикет.")

        except Exception as e:
            logger.error(f"Error handling message: {e}", exc_info=True)
            try:
                self.bot.set_message_reaction(
                    message.chat.id,
                    message.message_id,
                    reaction=[{'type': 'emoji', 'emoji': '❌'}]
                )
                self.bot.send_message(message.chat.id, f"❌ Ошибка: {str(e)}")
            except:
                pass

    def start(self):
        """Start the bot."""
        logger.info("Starting bot...")

        # Test Jira connection
        try:
            if not self.jira_client.test_connection():
                logger.warning("Jira connection failed. Demo mode enabled.")
                self.demo_mode = True
        except Exception as e:
            logger.warning(f"Jira test failed: {e}. Demo mode enabled.")
            self.demo_mode = True

        logger.info("Bot started successfully. Listening for messages...")
        self.bot.polling(non_stop=True, interval=1)

    def stop(self):
        """Stop the bot."""
        logger.info("Stopping bot...")
        self.bot.stop_polling()


def main():
    bot = SimpleTelegramBot()
    try:
        bot.start()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
        bot.stop()


if __name__ == '__main__':
    main()
