"""
Тест YouTube парсера на конкретном канале
"""
import asyncio
from src.parsers.youtube_parser import YouTubeParser

async def test_youtube_parser():
    print("🧪 ТЕСТ YOUTUBE ПАРСЕРА\n")
    print("="*60)

    # Тестовые каналы (заведомо рабочие)
    test_channels = [
        ("https://www.youtube.com/@mkbhd", "tech, phone"),
        ("https://www.youtube.com/@LinusTechTips", "tech, pc"),
        ("https://www.youtube.com/@Wylsacom", "обзор, tech"),
    ]

    for url, keywords in test_channels:
        print(f"\n📺 Тестирую канал: {url}")
        print(f"🔑 Ключевые слова: {keywords}")
        print("-" * 60)

        try:
            # Создаём парсер (keywords передаём при создании, если нужно)
            parser = YouTubeParser(source_url=url)

            # Парсим БЕЗ аргументов
            results = await parser.parse()

            print(f"✅ Найдено видео: {len(results)}")

            if results:
                print(f"\nПримеры видео:")
                for i, video in enumerate(results[:3], 1):  # Первые 3 видео
                    print(f"\n  {i}. {video['title'][:60]}...")
                    print(f"     URL: {video['url']}")
                    if video.get('published_date'):
                        print(f"     Дата: {video['published_date']}")
            else:
                print("⚠️ Видео не найдены")

        except Exception as e:
            print(f"❌ Ошибка: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "="*60)

if __name__ == "__main__":
    asyncio.run(test_youtube_parser())