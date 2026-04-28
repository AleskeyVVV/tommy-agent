import re
from typing import Optional, Tuple, List
from logger import logger


def validate_input(input_str: str, max_length: int = 1000, allow_empty: bool = False) -> bool:
    """
    Validate user input for security constraints.

    Args:
        input_str: Input string to validate
        max_length: Maximum allowed length
        allow_empty: Whether empty strings are allowed

    Returns:
        True if input is valid, False otherwise
    """
    if not input_str:
        return allow_empty

    # Check length
    if len(input_str) > max_length:
        logger.warning(f"Input too long: {len(input_str)} > {max_length}")
        return False

    # Check for null bytes (potential injection)
    if '\x00' in input_str:
        logger.warning("Input contains null byte")
        return False

    # Check for path traversal attempts
    if '../' in input_str or '..\\' in input_str:
        logger.warning("Input contains path traversal pattern")
        return False

    # Check for shell command injection patterns
    dangerous_chars = ['|', '&', ';', '$', '`', '(', ')', '<', '>', '\n', '\r']
    if any(char in input_str for char in dangerous_chars):
        logger.warning("Input contains potential shell injection characters")
        return False

    return True


def sanitize_payment(payment: str) -> str:
    """
    Sanitize payment system name.

    Args:
        payment: Raw payment input

    Returns:
        Sanitized payment string
    """
    if not payment:
        return ""

    # Remove special characters, keep alphanumeric and basic punctuation
    sanitized = re.sub(r'[^\w\s\-\+\.]', '', payment, flags=re.UNICODE)

    # Limit length
    return sanitized[:100].strip()


# Маппинг русских названий Geo на английские (полные названия для Jira)
GEO_MAPPING = {
    # Страны (русский → английский)
    'сша': 'United States',
    'юса': 'United States',
    'usa': 'United States',
    'us': 'United States',
    'великобритания': 'United Kingdom',
    'англия': 'United Kingdom',
    'британия': 'United Kingdom',
    'uk': 'United Kingdom',
    'германия': 'Germany',
    'de': 'Germany',
    'франция': 'France',
    'fr': 'France',
    'италия': 'Italy',
    'it': 'Italy',
    'испания': 'Spain',
    'es': 'Spain',
    'нидерланды': 'Netherlands',
    'голландия': 'Netherlands',
    'nl': 'Netherlands',
    'бельгия': 'Belgium',
    'be': 'Belgium',
    'австрия': 'Austria',
    'at': 'Austria',
    'швейцария': 'Switzerland',
    'ch': 'Switzerland',
    'швеция': 'Sweden',
    'se': 'Sweden',
    'норвегия': 'Norway',
    'no': 'Norway',
    'дания': 'Denmark',
    'dk': 'Denmark',
    'финляндия': 'Finland',
    'fi': 'Finland',
    'польша': 'Poland',
    'pl': 'Poland',
    'чехия': 'Czech Republic',
    'cz': 'Czech Republic',
    'венгрия': 'Hungary',
    'hu': 'Hungary',
    'румыния': 'Romania',
    'ro': 'Romania',
    'болгария': 'Bulgaria',
    'bg': 'Bulgaria',
    'греция': 'Greece',
    'gr': 'Greece',
    'португалия': 'Portugal',
    'pt': 'Portugal',
    'ирландия': 'Ireland',
    'ie': 'Ireland',
    'люксембург': 'Luxembourg',
    'lu': 'Luxembourg',
    'канада': 'Canada',
    'ca': 'Canada',
    'австралия': 'Australia',
    'au': 'Australia',
    'новая зеландия': 'New Zealand',
    'nz': 'New Zealand',
    'япония': 'Japan',
    'jp': 'Japan',
    'южная корея': 'South Korea',
    'корея': 'South Korea',
    'kr': 'South Korea',
    'китай': 'China',
    'cn': 'China',
    'индия': 'India',
    'in': 'India',
    'бразилия': 'Brazil',
    'br': 'Brazil',
    'мексика': 'Mexico',
    'mx': 'Mexico',
    'аргентина': 'Argentina',
    'ar': 'Argentina',
    'чили': 'Chile',
    'cl': 'Chile',
    'колумбия': 'Colombia',
    'co': 'Colombia',
    'перу': 'Peru',
    'пер': 'Peru',
    'юар': 'Saudi Arabia',
    'южная африка': 'South Africa',
    'зафрика': 'South Africa',
    'са': 'South Africa',
    'нигерия': 'Nigeria',
    'ng': 'Nigeria',
    'кения': 'Kenya',
    'ke': 'Kenya',
    'пакистан': 'Pakistan',
    'pk': 'Pakistan',
    'бангладеш': 'Bangladesh',
    'bd': 'Bangladesh',
    'гана': 'Ghana',
    'gh': 'Ghana',
    'сенегал': 'Senegal',
    'sn': 'Senegal',
    'буркина фасо': 'Burkina Faso',
    'bf': 'Burkina Faso',
    'кот дивуар': "Côte d'Ivoire",
    'кот-д\'ивуар': "Côte d'Ivoire",
    'ивуар': "Côte d'Ivoire",
    'ci': "Côte d'Ivoire",
    'сингапур': 'Singapore',
    'sg': 'Singapore',
    'эквадор': 'Ecuador',
    'ec': 'Ecuador',
    'финляндия': 'Finland',
    'fi': 'Finland',
    'эстония': 'Estonia',
    'ee': 'Estonia',
    'литва': 'Lithuania',
    'lt': 'Lithuania',
    'латвия': 'Latvia',
    'lv': 'Latvia',
    'словения': 'Slovenia',
    'si': 'Slovenia',
    'словакия': 'Slovakia',
    'sk': 'Slovakia',
    'сербия': 'Serbia',
    'rs': 'Serbia',
    'хорватия': 'Croatia',
    'hr': 'Croatia',
    'босния': 'Bosnia',
    'ba': 'Bosnia',
    'черногория': 'Montenegro',
    'ме': 'Montenegro',
    'македония': 'Macedonia',
    'mk': 'Macedonia',
    'египет': 'Egypt',
    'eg': 'Egypt',
    'марокко': 'Morocco',
    'ma': 'Morocco',
    'турция': 'Turkey',
    'tr': 'Turkey',
    'саудовская аравия': 'Saudi Arabia',
    'саудовская': 'Saudi Arabia',
    'сауд': 'Saudi Arabia',
    'оаэ': 'United Arab Emirates',
    'эмираты': 'United Arab Emirates',
    'аэ': 'United Arab Emirates',
    'каатар': 'Qatar',
    'кувейт': 'Kuwait',
    'израиль': 'Israel',
    'ил': 'Israel',
    'россия': 'Russia',
    'ру': 'Russia',
    'украина': 'Ukraine',
    'уа': 'Ukraine',
    'беларусь': 'Belarus',
    'бе': 'Belarus',
    'казахстан': 'Kazakhstan',
    'каз': 'Kazakhstan',
    'узбекистан': 'Uzbekistan',
    'уз': 'Uzbekistan',
    'азербайджан': 'Azerbaijan',
    'аз': 'Azerbaijan',
    'грузия': 'Georgia',
    'ге': 'Georgia',
    'армения': 'Armenia',
    'ам': 'Armenia',
    'тайвань': 'Taiwan',
    'тв': 'Taiwan',
    'гонконг': 'Hong Kong',
    'гк': 'Hong Kong',
    'сингапур': 'Singapore',
    'сг': 'Singapore',
    'малайзия': 'Malaysia',
    'ми': 'Malaysia',
    'индонезия': 'Indonesia',
    'ид': 'Indonesia',
    'филиппины': 'Philippines',
    'филиппин': 'Philippines',
    'фи': 'Philippines',
    'тайланд': 'Thailand',
    'таиланд': 'Thailand',
    'та': 'Thailand',
    'вьетнам': 'Vietnam',
    'вьет': 'Vietnam',
    'вн': 'Vietnam',
    # Регионы
    'европа': 'Europe',
    'евро': 'Europe',
    'евросоюз': 'Europe',
    'европейский союз': 'Europe',
    'азиа': 'Asia',
    'азия': 'Asia',
    'африка': 'Africa',
    'южная африка': 'South Africa',
    'южная африка': 'South Africa',
    'зафрика': 'South Africa',
    'северная америка': 'North America',
    'южная америка': 'South America',
    'латинская америка': 'Latin America',
    # Аббревиатуры на английском
    'US': 'United States',
    'UK': 'United Kingdom',
    'EU': 'Europe',
    'CA': 'Canada',
    'AU': 'Australia',
    'DE': 'Germany',
    'FR': 'France',
    'IT': 'Italy',
    'ES': 'Spain',
    'NL': 'Netherlands',
    'BE': 'Belgium',
    'AT': 'Austria',
    'CH': 'Switzerland',
    'SE': 'Sweden',
    'NO': 'Norway',
    'DK': 'Denmark',
    'FI': 'Finland',
    'PL': 'Poland',
    'CZ': 'Czech Republic',
    'HU': 'Hungary',
    'RO': 'Romania',
    'BG': 'Bulgaria',
    'GR': 'Greece',
    'PT': 'Portugal',
    'IE': 'Ireland',
    'LU': 'Luxembourg',
    'JP': 'Japan',
    'KR': 'South Korea',
    'CN': 'China',
    'IN': 'India',
    'BR': 'Brazil',
    'MX': 'Mexico',
    'AR': 'Argentina',
    'CL': 'Chile',
    'CO': 'Colombia',
    'PE': 'Peru',
    'ZA': 'South Africa',
    'NG': 'Nigeria',
    'KE': 'Kenya',
    'PK': 'Pakistan',
    'BD': 'Bangladesh',
    'GH': 'Ghana',
    'SN': 'Senegal',
    'BF': 'Burkina Faso',
    'SG': 'Singapore',
    'EC': 'Ecuador',
    'FI': 'Finland',
    'EE': 'Estonia',
    'LT': 'Lithuania',
    'LV': 'Latvia',
    'SI': 'Slovenia',
    'SK': 'Slovakia',
    'EG': 'Egypt',
    'MA': 'Morocco',
    'TR': 'Turkey',
    'SA': 'Saudi Arabia',
    'AE': 'United Arab Emirates',
    'QA': 'Qatar',
    'KW': 'Kuwait',
    'IL': 'Israel',
    'RU': 'Russia',
    'UA': 'Ukraine',
    'BY': 'Belarus',
    'KZ': 'Kazakhstan',
    'UZ': 'Uzbekistan',
    'AZ': 'Azerbaijan',
    'GE': 'Georgia',
    'AM': 'Armenia',
    'TH': 'Thailand',
    'VN': 'Vietnam',
    'MY': 'Malaysia',
    'SG': 'Singapore',
    'ID': 'Indonesia',
    'PH': 'Philippines',
    'HK': 'Hong Kong',
    'TW': 'Taiwan',
    'NZ': 'New Zealand',
}


def normalize_geo(geo_input: str) -> Optional[str]:
    """
    Нормализовать Geo: преобразовать русский/английский вариант в английское полное название.

    Args:
        geo_input: Geo в любом формате (русский, английский код, английское название)

    Returns:
        Полное английское название Geo или None если не найдено
    """
    geo_normalized = geo_input.lower().strip()

    # Прямой поиск в маппинге
    if geo_normalized in GEO_MAPPING:
        return GEO_MAPPING[geo_normalized]

    # Поиск по первым буквам (например, "герм" → "германия")
    for key, value in GEO_MAPPING.items():
        if key.startswith(geo_normalized) or geo_normalized.startswith(key):
            logger.info(f"Geo match: '{geo_input}' -> key='{key}' -> '{value}'")
            return value

    # Если уже на английском - проверяем по значениям маппинга
    for key, value in GEO_MAPPING.items():
        if geo_normalized == value.lower():
            logger.info(f"Geo match by value: '{geo_input}' -> '{value}'")
            return value

    logger.warning(f"Geo not found in mapping: {geo_input}")
    return None


def parse_geo_list(text: str) -> Optional[Tuple[str, List[str], str]]:
    """
    Извлечь список Geo из текста через запятые.

    Args:
        text: Текст с Geo (например, "Германия, Франция" или "DE, FR")

    Returns:
        Tuple of (list_geo, geo_normalized, remaining_text) или None если не найден Geo
    """
    geo_list_raw = text.strip()

    if ',' in geo_list_raw:
        # Есть запятые - делим по запятым
        geos = [g.strip() for g in geo_list_raw.split(',')]
    else:
        # Одна Geo или без запятых - считаем как одно значение
        geos = [geo_list_raw]

    geo_list_normalized = []
    geo_not_found = []

    for geo in geos:
        geo_normalized = normalize_geo(geo)
        if geo_normalized:
            geo_list_normalized.append(geo_normalized)
        else:
            geo_not_found.append(geo)

    if geo_not_found:
        logger.warning(f"Geos not found: {geo_not_found} - will continue with found geos only")

    geo_normalized_text = ', '.join(geo_list_normalized) if geo_list_normalized else None
    return geos, geo_normalized_text, text


def parse_message(text: str, bot_username: str) -> Optional[Tuple[str, List[str], str]]:
    """
    Parse message to extract payment method and geo list.

    Args:
        text: Message text (строки: первая - платежка, вторая - Geo через запятую, остальное - описание)

    Returns:
        Tuple of (payment, geo_list_normalized, description) или None если parsing failed

    Supported formats:
        - Stripe
        - Германия
        - Stripe, Франция
    """
    # Check if bot is mentioned
    mention_pattern = rf'@{re.escape(bot_username)}\b'
    if not re.search(mention_pattern, text, re.IGNORECASE):
        return None

    # Remove the bot mention from text for parsing
    clean_text = re.sub(mention_pattern, '', text, flags=re.IGNORECASE).strip()

    # Разбиваем на строки по переносу
    lines = [line.strip() for line in clean_text.split('\n') if line.strip()]

    if len(lines) < 2:
        logger.info(f"Not enough lines in message: {clean_text}")
        return None

    # Первая строка - платежка (берём как есть)
    found_payment = lines[0].strip()

    # Вторая строка и далее - Geo (может быть несколько через запятую) и описание
    geo_and_desc_text = '\n'.join(lines[1:])

    # Извлекаем Geo (первая строка после платежки)
    if len(lines) >= 2:
        geo_line = lines[1].strip()
        description = '\n'.join(lines[2:]) if len(lines) > 2 else ""
    else:
        geo_line = ""
        description = '\n'.join(lines[1:]) if len(lines) > 1 else ""

    # Парсим Geo (если есть запятые)
    geo_result = parse_geo_list(geo_line)

    if not geo_result:
        return None

    geos_raw, geo_normalized, remaining_text = geo_result
    description = remaining_text.strip() if remaining_text else ""

    logger.info(f"Parsed - Payment: {found_payment}, Geos: {geo_normalized}, Desc: {description[:100]}...")

    return found_payment, geo_normalized, description
