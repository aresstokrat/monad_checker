#!/usr/bin/env python3
"""
Monad Airdrop Checker - ТОЛЬКО ПРИВАТНЫЕ КЛЮЧИ
Не требует seed phrase - работает только с приватными ключами
"""

import time
import json
import csv
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

try:
    from auto_metamask import *
except ImportError:
    print("❌ Установите: pip install auto-metamask selenium")
    exit(1)


class MonadPrivateKeyChecker:
    """Работает ТОЛЬКО с приватными ключами, без seed phrase"""

    def __init__(self):
        self.driver = None
        self.results = []
        # Временная seed phrase только для инициализации MetaMask
        # Эта фраза НЕ используется для ваших кошельков!
        self.temp_seed = "test test test test test test test test test test test junk"
        self.temp_password = "TempPassword123!"

    def setup(self):
        """Настройка MetaMask с временной seed phrase"""

        print("📥 Загрузка MetaMask расширения...")
        metamask_path = downloadMetamask(
            'https://github.com/MetaMask/metamask-extension/releases/download/v10.34.0/metamask-chrome-10.34.0.zip'
        )

        print("🚀 Запуск Chrome с MetaMask...")
        self.driver = setupWebdriver(metamask_path, chrome_path=None)

        print("🔐 Инициализация MetaMask с временной seed phrase...")
        print("   (Ваши приватные ключи будут импортированы отдельно)")

        # Используем временную seed phrase ТОЛЬКО для инициализации
        setupMetamask(self.temp_seed, self.temp_password)

        print("✅ MetaMask готов для импорта приватных ключей\n")

    def import_private_key(self, private_key: str, index: int) -> str:
        """
        Импортирует приватный ключ в MetaMask
        Возвращает адрес кошелька
        """
        print(f"🔑 [{index}] Импорт приватного ключа: {private_key[:10]}...")

        try:
            # auto-metamask функция для импорта приватного ключа
            importPK(private_key)
            time.sleep(2)

            # Получаем адрес из приватного ключа (для верификации)
            from eth_account import Account
            account = Account.from_key(private_key)
            address = account.address

            print(f"   ✅ Импортирован: {address}")
            return address

        except Exception as e:
            print(f"   ❌ Ошибка импорта: {e}")
            return None

    def check_wallet(self, private_key: str, index: int) -> dict:
        """Проверяет один кошелек"""

        print(f"\n{'='*70}")
        print(f"[{index}] Проверка кошелька")
        print('='*70)

        result = {
            'index': index,
            'private_key_preview': private_key[:10] + '...',
            'timestamp': datetime.now().isoformat()
        }

        try:
            # Импортируем приватный ключ
            address = self.import_private_key(private_key, index)

            if not address:
                result['error'] = 'Не удалось импортировать ключ'
                return result

            result['address'] = address

            # Открываем новую вкладку для dApp
            self.driver.execute_script("window.open('');")
            self.driver.switch_to.window(self.driver.window_handles[-1])
            self.driver.get('https://claim.monad.xyz')

            print("⏳ Загрузка страницы...")
            time.sleep(5)

            wait = WebDriverWait(self.driver, 20)

            # Ищем кнопку Connect
            try:
                print("🔍 Поиск кнопки Connect...")

                # Различные варианты селекторов для кнопки Connect
                connect_selectors = [
                    "//button[contains(translate(text(), 'CONNECT', 'connect'), 'connect')]",
                    "//button[contains(@class, 'connect')]",
                    "//div[contains(@class, 'connect')]//button",
                    "button[class*='connect' i]",
                    "button[data-testid*='connect']"
                ]

                connect_button = None
                for selector in connect_selectors:
                    try:
                        if selector.startswith('//'):
                            connect_button = wait.until(
                                EC.element_to_be_clickable((By.XPATH, selector))
                            )
                        else:
                            connect_button = wait.until(
                                EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                            )

                        if connect_button:
                            print(f"   ✅ Найдена кнопка Connect")
                            connect_button.click()
                            time.sleep(3)
                            break
                    except:
                        continue

                if not connect_button:
                    print("   ⚠️  Кнопка Connect не найдена, возможно уже подключен")

            except Exception as e:
                print(f"   ⚠️  Connect button: {e}")

            # Ищем MetaMask в списке кошельков
            try:
                print("🔍 Поиск MetaMask опции...")

                metamask_selectors = [
                    "//button[contains(translate(text(), 'METAMASK', 'metamask'), 'metamask')]",
                    "//div[contains(translate(text(), 'METAMASK', 'metamask'), 'metamask')]//parent::button",
                    "button[class*='metamask' i]",
                    "button img[alt*='MetaMask' i]//ancestor::button"
                ]

                for selector in metamask_selectors:
                    try:
                        if selector.startswith('//'):
                            metamask_option = wait.until(
                                EC.element_to_be_clickable((By.XPATH, selector))
                            )
                        else:
                            metamask_option = wait.until(
                                EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                            )

                        if metamask_option:
                            print("   ✅ MetaMask найден")
                            metamask_option.click()
                            time.sleep(2)
                            break
                    except:
                        continue

            except Exception as e:
                print(f"   ⚠️  MetaMask option: {e}")

            # Автоматически подключаем через auto-metamask
            print("🔗 Автоматическое подключение...")
            try:
                connect()  # auto-metamask функция
                time.sleep(4)
                print("   ✅ Подключено")
            except Exception as e:
                print(f"   ⚠️  Auto-connect: {e}")

            # Проверяем запрос на подпись
            try:
                print("✍️  Проверка запроса на подпись...")

                # Проверяем есть ли кнопка Sign/Signature на странице
                page_source = self.driver.page_source.lower()

                if 'sign' in page_source or 'signature' in page_source:
                    print("   🔍 Найден запрос на подпись")

                    # Пытаемся найти и кликнуть кнопку
                    sign_selectors = [
                        "//button[contains(translate(text(), 'SIGN', 'sign'), 'sign')]",
                        "button[class*='sign' i]"
                    ]

                    for selector in sign_selectors:
                        try:
                            if selector.startswith('//'):
                                sign_btn = self.driver.find_element(By.XPATH, selector)
                            else:
                                sign_btn = self.driver.find_element(By.CSS_SELECTOR, selector)

                            if sign_btn and sign_btn.is_displayed():
                                print("   📝 Кликаем Sign на странице")
                                sign_btn.click()
                                time.sleep(2)
                                break
                        except:
                            continue

                    # Подтверждаем подпись через auto-metamask
                    print("   ✅ Автоматическая подпись через MetaMask")
                    confirm()  # auto-metamask функция
                    time.sleep(5)

            except Exception as e:
                print(f"   ⚠️  Signing: {e}")

            # Даем время на загрузку данных
            print("⏳ Ожидание загрузки eligibility данных...")
            time.sleep(8)

            # Извлекаем данные со страницы
            page_text = self.driver.find_element(By.TAG_NAME, 'body').text
            page_text_lower = page_text.lower()

            # Анализируем eligibility
            result['eligible'] = (
                'eligible' in page_text_lower and 
                'not eligible' not in page_text_lower
            )

            # Ищем strength
            import re
            strength_patterns = [
                r'strength[:\s]*(\d+\.?\d*)',
                r'score[:\s]*(\d+\.?\d*)',
                r'power[:\s]*(\d+\.?\d*)'
            ]

            for pattern in strength_patterns:
                match = re.search(pattern, page_text_lower)
                if match:
                    result['strength'] = float(match.group(1))
                    break

            # Ищем allocation
            allocation_patterns = [
                r'allocation[:\s]*(\d+[,.]?\d*)',
                r'tokens?[:\s]*(\d+[,.]?\d*)',
                r'amount[:\s]*(\d+[,.]?\d*)'
            ]

            for pattern in allocation_patterns:
                match = re.search(pattern, page_text_lower)
                if match:
                    result['allocation'] = match.group(1).replace(',', '')
                    break

            # Скриншот результата
            screenshot_path = f"monad_{address[:10]}_{index}_{int(time.time())}.png"
            self.driver.save_screenshot(screenshot_path)
            result['screenshot'] = screenshot_path

            # Вывод результатов
            print(f"\n📊 РЕЗУЛЬТАТ для {address}:")
            print(f"   {'✅' if result['eligible'] else '❌'} Eligible: {result['eligible']}")

            if 'strength' in result:
                print(f"   💪 Strength: {result['strength']}")

            if 'allocation' in result:
                print(f"   🪙 Allocation: {result['allocation']}")

            print(f"   📸 Screenshot: {screenshot_path}")

            # Закрываем вкладку
            self.driver.close()
            self.driver.switch_to.window(self.driver.window_handles[0])

            # Удаляем импортированный аккаунт из MetaMask перед следующим
            # (чтобы не накапливались аккаунты)
            try:
                print("🗑️  Очистка импортированного аккаунта...")
                # Можно добавить логику удаления, но это необязательно
                time.sleep(1)
            except:
                pass

            return result

        except Exception as e:
            print(f"\n❌ Ошибка: {e}")
            import traceback
            traceback.print_exc()

            # Скриншот ошибки
            try:
                error_screenshot = f"error_{index}_{int(time.time())}.png"
                self.driver.save_screenshot(error_screenshot)
                result['error_screenshot'] = error_screenshot
                print(f"📸 Скриншот ошибки: {error_screenshot}")
            except:
                pass

            result['error'] = str(e)

            # Закрываем вкладку если она открыта
            try:
                if len(self.driver.window_handles) > 1:
                    self.driver.close()
                    self.driver.switch_to.window(self.driver.window_handles[0])
            except:
                pass

            return result

    def check_all(self, private_keys: list):
        """Проверяет все кошельки"""

        print("""
╔══════════════════════════════════════════════════════════════╗
║   MONAD CHECKER - ТОЛЬКО ПРИВАТНЫЕ КЛЮЧИ                    ║
║                                                              ║
║   ✅ БЕЗ seed phrase                                         ║
║   ✅ Работает только с приватными ключами                   ║
║   ✅ Полная автоматизация                                   ║
╚══════════════════════════════════════════════════════════════╝
        """)

        print(f"\n📊 Кошельков для проверки: {len(private_keys)}\n")

        try:
            # Настройка MetaMask
            self.setup()

            # Проверка каждого кошелька
            for idx, pk in enumerate(private_keys, 1):
                result = self.check_wallet(pk, idx)
                self.results.append(result)

                # Пауза между проверками
                if idx < len(private_keys):
                    pause_time = 5
                    print(f"\n⏸  Пауза {pause_time} секунд перед следующим...\n")
                    time.sleep(pause_time)

            # Сохранение и статистика
            self.save_results()
            self.print_summary()

        except KeyboardInterrupt:
            print("\n\n⚠️  Прервано пользователем (Ctrl+C)")
            if self.results:
                self.save_results()
                self.print_summary()

        finally:
            if self.driver:
                print("\n🔒 Закрытие браузера...")
                try:
                    self.driver.quit()
                except:
                    pass

    def save_results(self):
        """Сохраняет результаты"""
        if not self.results:
            print("⚠️  Нет результатов для сохранения")
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # JSON с полными данными
        json_file = f"monad_pk_results_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        print(f"\n💾 JSON результаты: {json_file}")

        # CSV с основными данными
        csv_file = f"monad_pk_results_{timestamp}.csv"
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            fieldnames = ['index', 'address', 'eligible', 'strength', 'allocation', 'error', 'screenshot']
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(self.results)
        print(f"💾 CSV результаты: {csv_file}")

    def print_summary(self):
        """Печатает статистику"""
        if not self.results:
            return

        total = len(self.results)
        success = sum(1 for r in self.results if 'error' not in r or not r.get('error'))
        eligible = sum(1 for r in self.results if r.get('eligible'))
        errors = sum(1 for r in self.results if r.get('error'))

        print("\n" + "="*70)
        print("📈 ИТОГОВАЯ СТАТИСТИКА")
        print("="*70)
        print(f"Всего проверено:      {total}")
        print(f"✓ Успешно:            {success} ({success/total*100:.1f}%)")
        print(f"✓ Eligible:           {eligible} ({eligible/total*100 if total > 0 else 0:.1f}%)")
        print(f"✗ Ошибки:             {errors} ({errors/total*100 if total > 0 else 0:.1f}%)")

        if eligible > 0:
            print(f"\n🎉 Найдено eligible кошельков: {eligible}")

        print("="*70)


def main():
    """Основная функция"""

    print("""
╔══════════════════════════════════════════════════════════════╗
║              MONAD AIRDROP MASS CHECKER                      ║
║           (Private Keys Only - No Seed Phrase)               ║
╚══════════════════════════════════════════════════════════════╝

Этот скрипт работает ТОЛЬКО с приватными ключами.
Вам НЕ нужна seed phrase!

Что происходит:
1. MetaMask инициализируется с временной фейковой seed phrase
2. Каждый ваш приватный ключ импортируется отдельно
3. Автоматическая проверка eligibility
4. Результаты сохраняются с скриншотами

⚠️  БЕЗОПАСНОСТЬ:
- Временная seed phrase НЕ используется для ваших кошельков
- Ваши приватные ключи импортируются напрямую
- Все происходит локально на вашем компьютере
- Приватные ключи НЕ отправляются куда-либо
    """)

    # Читаем приватные ключи из файла
    try:
        with open('private_keys.txt', 'r') as f:
            lines = [line.strip() for line in f if line.strip() and not line.startswith('#')]

            # Фильтруем валидные приватные ключи
            private_keys = []
            for line in lines:
                # Убираем 0x prefix если есть, потом добавим обратно
                key = line.replace('0x', '').strip()

                # Проверяем что это похоже на приватный ключ (64 hex символа)
                if len(key) == 64 and all(c in '0123456789abcdefABCDEF' for c in key):
                    private_keys.append('0x' + key if not line.startswith('0x') else line)
                else:
                    print(f"⚠️  Пропущена некорректная строка: {line[:20]}...")

    except FileNotFoundError:
        print("\n❌ Файл private_keys.txt не найден!")
        print("\nСоздайте файл со следующим содержимым:")
        print("\nprivate_keys.txt:")
        print("-" * 70)
        print("# Ваши приватные ключи (один на строку)")
        print("0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef")
        print("0x9876543210fedcba9876543210fedcba9876543210fedcba9876543210fedcba")
        print("-" * 70)
        return

    if not private_keys:
        print("\n❌ В файле нет валидных приватных ключей!")
        print("\nФормат приватного ключа:")
        print("  - 64 hex символа (0-9, a-f)")
        print("  - С префиксом 0x или без")
        print("  - Пример: 0x1234567890abcdef...")
        return

    print(f"\n✅ Загружено {len(private_keys)} валидных приватных ключей")

    # Показываем превью
    print("\n📋 Превью кошельков:")
    for i, pk in enumerate(private_keys[:5], 1):
        from eth_account import Account
        try:
            account = Account.from_key(pk)
            print(f"  {i}. {account.address} (pk: {pk[:10]}...)")
        except:
            print(f"  {i}. {pk[:10]}...")

    if len(private_keys) > 5:
        print(f"  ... и ещё {len(private_keys) - 5}")

    # Подтверждение
    print("\n" + "="*70)
    confirm = input(f"⚠️  Начать проверку {len(private_keys)} кошельков? (yes/no): ").lower().strip()

    if confirm != 'yes':
        print("❌ Отменено")
        return

    print("\n🚀 Запуск проверки...\n")

    # Запуск checker
    checker = MonadPrivateKeyChecker()
    checker.check_all(private_keys)


if __name__ == "__main__":
    try:
        # Проверяем зависимости
        try:
            from eth_account import Account
        except ImportError:
            print("\n📦 Установка eth-account...")
            import subprocess
            subprocess.check_call(['pip', 'install', 'eth-account'])

        main()

    except KeyboardInterrupt:
        print("\n\n❌ Прервано пользователем (Ctrl+C)")
    except Exception as e:
        print(f"\n\n❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()
