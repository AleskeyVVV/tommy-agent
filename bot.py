"""
Telegram Jira Bot - версия с безопасным режимом и подтверждением.
"""
# Импортируем certifi до aiogram
import certifi
import os
os.environ['SSL_CERT_FILE'] = certifi.where()
os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()
os.environ['CURL_CA_BUNDLE'] = certifi.where()

import asyncio
import ssl
import sys
import aiohttp
from typing import Optional, Dict
from datetime import datetime, timedelta

# Create proper SSL context with certificate verification
# Using certifi for up-to-date CA certificates
ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
ssl_context.load_verify_locations(certifi.where())
ssl_context.check_hostname = True
ssl_context.verify_mode = ssl.CERT_REQUIRED

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.client.session.aiohttp import AiohttpSession
from dotenv import load_dotenv


class RateLimiter:
    """Simple rate limiter to prevent DoS attacks."""

    def __init__(self, max_requests: int = 10, time_window: int = 60):
        """
        Initialize rate limiter.

        Args:
            max_requests: Maximum number of requests allowed in time window
            time_window: Time window in seconds
        """
        self.max_requests = max_requests
        self.time_window = time_window
        self.user_requests: Dict[int, list] = {}

    async def is_allowed(self, user_id: int) -> bool:
        """
        Check if user is allowed to make a request.

        Args:
            user_id: Telegram user ID

        Returns:
            True if request is allowed, False otherwise
        """
        current_time = datetime.now()

        # Clean old requests for this user
        if user_id in self.user_requests:
            self.user_requests[user_id] = [
                req_time for req_time in self.user_requests[user_id]
                if (current_time - req_time).total_seconds() < self.time_window
            ]
        else:
            self.user_requests[user_id] = []

        # Check if user exceeded rate limit
        if len(self.user_requests[user_id]) >= self.max_requests:
            return False

        # Record this request
        self.user_requests[user_id].append(current_time)
        return True

    async def get_retry_after(self, user_id: int) -> int:
        """
        Get seconds until user can make next request.

        Args:
            user_id: Telegram user ID

        Returns:
            Seconds until next allowed request
        """
        if user_id not in self.user_requests or not self.user_requests[user_id]:
            return 0

        oldest_request = min(self.user_requests[user_id])
        time_elapsed = (datetime.now() - oldest_request).total_seconds()
        retry_after = self.time_window - time_elapsed

        return max(0, int(retry_after))


# Поддержка прокси
try:
    from aiohttp_socks import ProxyConnector, ProxyType
    PROXY_SUPPORT = True
except ImportError:
    PROXY_SUPPORT = False

from parser import parse_message
from jira_client import JiraClient
from logger import logger

# Load environment variables
load_dotenv()


def create_proxy_connector(proxy_url: Optional[str] = None):
    """Создает connector для прокси."""
    if not proxy_url or not PROXY_SUPPORT:
        return aiohttp.TCPConnector(ssl=ssl_context)

    try:
        if proxy_url.startswith('socks5://'):
            # SOCKS5 прокси
            url = proxy_url.replace('socks5://', '')
            if '@' in url:
                auth, addr = url.split('@')
                username, password = auth.split(':')
                host, port = addr.split(':')
                return ProxyConnector(
                    proxy_type=ProxyType.SOCKS5,
                    host=host,
                    port=int(port),
                    username=username,
                    password=password,
                    ssl=ssl_context
                )
            else:
                host, port = url.split(':')
                return ProxyConnector(
                    proxy_type=ProxyType.SOCKS5,
                    host=host,
                    port=int(port),
                    ssl=ssl_context
                )
        elif proxy_url.startswith('http://'):
            # HTTP прокси
            url = proxy_url.replace('http://', '')
            if '@' in url:
                auth, addr = url.split('@')
                username, password = auth.split(':')
                host, port = addr.split(':')
                return ProxyConnector(
                    proxy_type=ProxyType.HTTP,
                    host=host,
                    port=int(port),
                    username=username,
                    password=password,
                    ssl=ssl_context
                )
            else:
                host, port = url.split(':')
                return ProxyConnector(
                    proxy_type=ProxyType.HTTP,
                    host=host,
                    port=int(port),
                    ssl=ssl_context
                )
    except Exception as e:
        logger.warning(f"Failed to create proxy connector: {e}. Using direct connection.")
        return aiohttp.TCPConnector(ssl=ssl_context)

    return aiohttp.TCPConnector(ssl=ssl_context)


class ProxyAiohttpSession(AiohttpSession):
    """Сессия aiogram с поддержкой прокси."""

    def __init__(self, proxy_url: Optional[str] = None, **kwargs):
        self.proxy_url = proxy_url
        super().__init__(**kwargs)

    async def create_session(self):
        """Создаем aiohttp сессию с прокси."""
        session = await super().create_session()

        # Если указан прокси, создаем connector с поддержкой SOCKS5
        if self.proxy_url and PROXY_SUPPORT:
            connector = create_proxy_connector(self.proxy_url)
            # Закрываем старый connector
            if session.connector:
                await session.connector.close()
            # Заменяем на наш connector
            session._connector = connector

        return session


class TelegramJiraBot:
    """Telegram bot that creates Jira tickets with approval system."""

    def __init__(self, proxy_url: Optional[str] = None):
        # Логируем использование прокси
        if proxy_url:
            logger.info(f"Using proxy: {proxy_url}")
        else:
            logger.info("Using direct connection (no proxy)")

        # Создаем сессию с поддержкой прокси
        self.session = ProxyAiohttpSession(proxy_url=proxy_url)

        # Создаем Bot с кастомной сессией
        self.bot = Bot(token=os.getenv('TELEGRAM_BOT_TOKEN'), session=self.session)
        self.dp = Dispatcher()

        # Используем известный username бота
        self.bot_username = "Tommy_jira_Bot"
        logger.info(f"Bot username: @{self.bot_username}")

        # ID администратора для подтверждений (из .env или None)
        self.admin_chat_id = os.getenv('ADMIN_CHAT_ID')
        # Validate and convert admin_chat_id to int
        if self.admin_chat_id and self.admin_chat_id.isdigit():
            self.admin_chat_id = int(self.admin_chat_id)
        else:
            logger.warning("ADMIN_CHAT_ID not configured or invalid. Admin features disabled.")
            self.admin_chat_id = None

        # Initialize Jira client
        self.jira_client = JiraClient(
            base_url=os.getenv('JIRA_BASE_URL'),
            email=os.getenv('JIRA_EMAIL'),
            api_token=os.getenv('JIRA_API_TOKEN'),
            project_key=os.getenv('JIRA_PROJECT_KEY'),
            issue_type_id=os.getenv('JIRA_ISSUE_TYPE_ID'),
            status_transition_id=os.getenv('JIRA_STATUS_TRANSITION_ID')
        )

        self.demo_mode = False
        self.approval_mode = True  # Режим подтверждения включён по умолчанию

        # Хранилище ожидающих подтверждений
        self.pending_tickets: Dict[int, dict] = {}

        # Rate limiter - 10 requests per minute per user
        self.rate_limiter = RateLimiter(max_requests=10, time_window=60)

        self._setup_handlers()

    def _setup_handlers(self):
        """Setup message handlers."""
        self.dp.message(Command('start'))(self.cmd_start)
        self.dp.message(Command('test'))(self.cmd_test)
        self.dp.message(Command('mode'))(self.cmd_mode)
        self.dp.callback_query()(self.handle_callback)
        self.dp.message()(self.handle_message)

    async def cmd_start(self, message: Message):
        """Handle /start command."""
        demo_note = "\n⚠️ ДЕМО РЕЖИМ: Jira не настроен." if self.demo_mode else ""
        approval_note = "\n✅ Режим подтверждения: ВКЛ" if self.approval_mode else "\n⚠️ Режим подтверждения: ВЫКЛ"

        welcome_text = f"""👋 Привет! Я бот для создания тикетов в Jira.

Чтобы создать тикет, упомяни меня в сообщении.

Форматы:
• @{self.bot_username}
  Stripe
  Германия
  Описание проблемы...

• @{self.bot_username}
  Stripe
  Германия, Франция
  Мульти-Geo тикет

{demo_note}{approval_note}

📋 Команды:
/start - Это сообщение
/test - Тест подключения к Jira
/mode - Переключить режим подтверждения
"""
        await message.answer(welcome_text)

    async def cmd_test(self, message: Message):
        """Test Jira connection."""
        if self.demo_mode:
            await message.answer("⚠️ ДЕМО РЕЖИМ: Jira не настроен.")
            return

        await message.answer("🔍 Проверяю подключение к Jira...")
        if self.jira_client.test_connection():
            await message.answer("✅ Подключение к Jira успешно!")
        else:
            await message.answer("❌ Не удалось подключиться к Jira.")

    async def cmd_mode(self, message: Message):
        """Toggle approval mode."""
        if not self.admin_chat_id:
            await message.answer("⛔ Admin not configured.")
            return

        if message.from_user.id != self.admin_chat_id:
            await message.answer("⛔ Только администратор может менять режим.")
            return

        self.approval_mode = not self.approval_mode
        status = "ВКЛ" if self.approval_mode else "ВЫКЛ"
        await message.answer(f"✅ Режим подтверждения: {status}")
        logger.info(f"Approval mode changed to: {status}")

    async def handle_callback(self, callback: CallbackQuery):
        """Handle approval/rejection callbacks."""
        user_id = callback.from_user.id

        # Проверяем, есть ли это ожидаемое подтверждение
        if callback.data.startswith('approve_'):
            ticket_id = int(callback.data.split('_')[1])
            ticket_data = self.pending_tickets.get(ticket_id)

            if not ticket_data:
                await callback.answer("❌ Тикет не найден или устарел.")
                return

            # Проверяем, что это администратор
            if not self.admin_chat_id or user_id != self.admin_chat_id:
                await callback.answer("⛔ Только администратор может подтверждать.")
                return

            # Подтверждаем создание
            # Сразу убираем кнопки, чтобы предотвратить повторное нажатие
            try:
                await callback.message.edit_text("⏳ Создаю тикеты...")
            except:
                pass

            try:
                # Разбиваем гео на отдельные страны
                geos = [g.strip() for g in ticket_data['geo'].split(',')]

                created_issues = []
                failed_geos = []

                # Создаем отдельный тикет для каждой гео
                for geo in geos:
                    issue_key = self.jira_client.create_issue(
                        payment=ticket_data['payment'],
                        geo=geo,
                        description=ticket_data['description']
                    )
                    if issue_key:
                        created_issues.append((geo, issue_key))
                    else:
                        failed_geos.append(geo)

                if created_issues:
                    # Ставим реакцию на исходное сообщение в группе
                    try:
                        await self.bot.set_message_reaction(
                            chat_id=ticket_data['chat_id'],
                            message_id=ticket_data['message_id'],
                            reaction=[{"type": "emoji", "emoji": "✅"}]
                        )
                    except Exception as reaction_error:
                        logger.warning(f"Failed to set reaction: {reaction_error}")

                    # Формируем сообщение для администратора
                    if len(created_issues) == 1:
                        admin_msg = f"✅ Тикет {created_issues[0][1]} создан!\n\n💳 {ticket_data['payment']}\n🌍 {created_issues[0][0]}"
                    else:
                        admin_msg = f"✅ Создано {len(created_issues)} тикетов:\n\n"
                        for geo, key in created_issues:
                            admin_msg += f"• {key} - {geo}\n"
                        admin_msg += f"\n💳 {ticket_data['payment']}"

                    if failed_geos:
                        admin_msg += f"\n\n⚠️ Не удалось создать для: {', '.join(failed_geos)}"

                    try:
                        await callback.message.edit_text(admin_msg)
                    except Exception as edit_error:
                        logger.warning(f"Failed to edit message: {edit_error}")

                    logger.info(f"Approved and created {len(created_issues)} tickets: {[k for _, k in created_issues]}")
                else:
                    try:
                        await callback.message.edit_text("❌ Не удалось создать тикеты в Jira.")
                    except:
                        pass
                    try:
                        await self.bot.send_message(
                            ticket_data['chat_id'],
                            "❌ Не удалось создать тикеты в Jira. Попробуйте позже."
                        )
                    except:
                        pass

            except Exception as e:
                try:
                    await callback.message.edit_text(f"❌ Ошибка: {str(e)[:100]}")
                except:
                    pass
                logger.error(f"Error creating ticket: {e}", exc_info=True)

        elif callback.data.startswith('reject_'):
            ticket_id = int(callback.data.split('_')[1])
            ticket_data = self.pending_tickets.get(ticket_id)

            if not ticket_data:
                await callback.answer("❌ Тикет не найден или устарел.")
                return

            if not self.admin_chat_id or user_id != self.admin_chat_id:
                await callback.answer("⛔ Только администратор может отклонять.")
                return

            # Отклоняем создание
            await callback.message.edit_text(
                f"❌ Тикет отклонён администратором.\n\n💳 {ticket_data['payment']}\n🌍 {ticket_data['geo']}"
            )

            # Ставим реакцию ❌ на исходное сообщение
            try:
                await self.bot.set_message_reaction(
                    chat_id=ticket_data['chat_id'],
                    message_id=ticket_data['message_id'],
                    reaction=[{"type": "emoji", "emoji": "❌"}]
                )
            except Exception as reaction_error:
                logger.warning(f"Failed to set reaction: {reaction_error}")

            logger.info(f"Rejected ticket: {ticket_data}")

        # Удаляем из ожидающих
        if callback.data in self.pending_tickets:
            del self.pending_tickets[ticket_id]

        await callback.answer()

    async def handle_message(self, message: Message):
        """Handle text messages and create Jira tickets."""
        text = message.text
        if not text:
            return

        # Rate limiting check
        user_id = message.from_user.id
        if not await self.rate_limiter.is_allowed(user_id):
            retry_after = await self.rate_limiter.get_retry_after(user_id)
            await message.answer(
                f"⚠️ Too many requests. Please wait {retry_after} seconds."
            )
            logger.warning(f"Rate limit exceeded for user {user_id}")
            return

        # Parse message
        result = parse_message(text, self.bot_username)

        if result is None:
            return

        payment, geo_normalized, original_text = result

        try:
            if self.demo_mode:
                response_text = f"""🧪 ДЕМО РЕЖИМ - Тикет НЕ создан

💳 Payment: {payment}
🌍 Geo: {geo_normalized}
📝 Описание: {original_text}

Настройте Jira в .env для создания тикетов.
"""
                await message.answer(response_text)
                logger.info(f"Demo: Payment={payment}, Geo={geo_normalized}")

            elif self.approval_mode and self.admin_chat_id:
                # Режим подтверждения - отправляем администратору
                await self._send_for_approval(message, payment, geo_normalized, original_text)

            else:
                # Обычный режим - создаём сразу
                await self._create_ticket_directly(message, payment, geo_normalized, original_text)

        except Exception as e:
            await message.answer("❌ Ошибка при обработке сообщения.")
            logger.error(f"Error: {e}", exc_info=True)

    async def _send_for_approval(self, message: Message, payment: str, geo: str, description: str):
        """Send ticket to admin for approval."""
        ticket_id = int(datetime.now().timestamp())

        # Сохраняем данные тикета
        self.pending_tickets[ticket_id] = {
            'payment': payment,
            'geo': geo,
            'description': description,
            'chat_id': message.chat.id,
            'message_id': message.message_id
        }

        # Создаём кнопки подтверждения
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [
                types.InlineKeyboardButton(text="✅ Создать", callback_data=f"approve_{ticket_id}"),
                types.InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{ticket_id}")
            ]
        ])

        # Отправляем администратору
        approval_text = f"""🔔 ЗАПРОС НА СОЗДАНИЕ ТИКЕТА

💳 Payment: {payment}
🌍 Geo: {geo}
📝 Описание: {description}

👤 От: {message.from_user.full_name} (@{message.from_user.username})
📍 Чат: {message.chat.title if message.chat.title else 'Личные сообщения'}

Создать тикет в Jira?
"""

        try:
            await self.bot.send_message(
                self.admin_chat_id,
                approval_text,
                reply_markup=keyboard
            )

            # Не отправляем сообщение в группу, только реакция
            # await message.answer("⏳ Запрос отправлен администратору на подтверждение.")
            logger.info(f"Sent for approval: Payment={payment}, Geo={geo}")

        except Exception as e:
            await message.answer("❌ Не удалось отправить запрос администратору.")
            logger.error(f"Error sending approval: {e}", exc_info=True)

    async def _create_ticket_directly(self, message: Message, payment: str, geo: str, description: str):
        """Create ticket directly without approval."""
        await message.answer("⏳ Создаю тикет в Jira...")

        issue_key = self.jira_client.create_issue(
            payment=payment,
            geo=geo,
            description=description
        )

        if issue_key:
            response_text = f"""✅ Тикет создан!

📋 Тикет: {issue_key}
💳 Payment: {payment}
🌍 Geo: {geo}
📝 Описание: {description}

Статус: передан на онбординг
"""
            await message.answer(response_text)
            logger.info(f"Created: {issue_key}, Payment={payment}, Geo={geo}")
        else:
            await message.answer("❌ Не удалось создать тикет.")

    async def start(self):
        """Start bot."""
        logger.info("Starting bot...")

        # Проверка администратора
        if not self.admin_chat_id:
            logger.warning("⚠️ ADMIN_CHAT_ID не настроен! Режим подтверждения не работает.")
            self.approval_mode = False
        else:
            logger.info(f"Admin chat ID: {self.admin_chat_id}")

        # Test Jira connection
        try:
            if not self.jira_client.test_connection():
                logger.warning("Jira connection failed. Demo mode enabled.")
                self.demo_mode = True
        except Exception as e:
            logger.warning(f"Jira test failed: {e}. Demo mode enabled.")
            self.demo_mode = True

        logger.info(f"Bot started successfully. Approval mode: {self.approval_mode}")
        logger.info("Listening for messages...")

        # Start polling
        try:
            await self.dp.start_polling(self.bot)
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")

    async def stop(self):
        """Stop bot."""
        logger.info("Stopping bot...")
        if self.connector and hasattr(self.connector, 'close'):
            await self.connector.close()
        await self.bot.session.close()


async def main():
    """Main entry point."""
    # Получаем прокси из переменных окружения
    proxy_url = os.getenv('PROXY_URL')
    if proxy_url:
        logger.info(f"Proxy configured: {proxy_url}")

    bot = TelegramJiraBot(proxy_url=proxy_url)
    try:
        await bot.start()
    finally:
        await bot.stop()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
        sys.exit(0)
