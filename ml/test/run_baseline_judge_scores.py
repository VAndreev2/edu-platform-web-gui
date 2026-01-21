import json
import os
import re
import requests
from urllib.parse import urlparse
from dotenv import load_dotenv
from ml.models.baseline import baseline_edu_model
from langfuse.openai import OpenAI

load_dotenv()
openai_api_key = os.environ.get("OPENAI_API_KEY")
judge_llm = OpenAI(api_key=openai_api_key)

# Новый промпт для числовой оценки
NUMERICAL_JUDGE_PROMPT = """
Ты — эксперт по оценке образовательных траекторий школьников.

Тебе дан JSON с учебным планом ученика:
{plan_json}

Оцени этот план по следующим критериям по шкале от 0 до 10, где:
0 - полностью отсутствует/не соответствует
5 - удовлетворительно/частично соответствует  
10 - отлично/полностью соответствует

Критерии оценки:
1. goal_alignment (0-10) - степень соответствия поставленной цели обучения
2. diversity_of_subjects (0-10) - разнообразие и сбалансированность предметов/тем
3. progressive_complexity (0-10) - постепенное повышение сложности материала
4. resource_relevance (0-10) - актуальность и релевантность рекомендуемых ресурсов
5. practical_orientation (0-10) - наличие практических заданий и применимость знаний
6. level_and_diversity (0-10) - разнообразие уровней сложности и типов материалов (теория, практика, проекты)
7. risk_mitigation_present (0-10) - наличие стратегий преодоления трудностей

Дополнительные аспекты для оценки:
- Уровень сложности: соответствие текущему уровню ученика
- Разнообразие форматов: видео, тексты, интерактивные задания
- Адаптивность: возможность корректировки плана
- Мотивационная составляющая: интересность и вовлекаемость

Верни ТОЛЬКО JSON без каких-либо дополнительных текстов.

Пример правильного ответа:
{{
  "goal_alignment": 9,
  "diversity_of_subjects": 7,
  "progressive_complexity": 6,
  "resource_relevance": 8,
  "practical_orientation": 7,
  "level_and_diversity": 8,
  "risk_mitigation_present": 5,
}}
"""


def check_url_availability(url: str) -> dict:
    """Проверяет доступность и валидность URL"""
    if not url or not isinstance(url, str):
        return {"available": False, "status_code": None, "error": "Invalid URL"}

    try:
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            return {"available": False, "status_code": None, "error": "Malformed URL"}

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        response = requests.get(url, headers=headers, timeout=10, allow_redirects=True)

        return {
            "available": response.status_code == 200,
            "status_code": response.status_code,
            "final_url": response.url,
            "error": None
        }

    except requests.exceptions.RequestException as e:
        return {
            "available": False,
            "status_code": None,
            "error": str(e)
        }


def extract_urls_from_plan(plan: dict) -> list:
    """Извлекает все URL из образовательного плана"""
    urls = []

    def extract_from_dict(d):
        for key, value in d.items():
            if isinstance(value, str) and value.startswith(('http://', 'https://')):
                urls.append({
                    "url": value,
                    "context": key
                })
            elif isinstance(value, dict):
                extract_from_dict(value)
            elif isinstance(value, list):
                extract_from_list(value)

    def extract_from_list(lst):
        for item in lst:
            if isinstance(item, str) and item.startswith(('http://', 'https://')):
                urls.append({
                    "url": item,
                    "context": "list_item"
                })
            elif isinstance(item, dict):
                extract_from_dict(item)

    if isinstance(plan, dict):
        extract_from_dict(plan)

    return urls


def analyze_urls_quality(urls: list) -> dict:
    """Анализирует качество и доступность URL в плане"""
    if not urls:
        return {
            "total_urls": 0,
            "available_urls": 0,
            "availability_score": 0,
            "url_details": []
        }

    url_details = []
    available_count = 0

    for url_info in urls:
        check_result = check_url_availability(url_info["url"])
        url_details.append({
            **url_info,
            **check_result
        })

        if check_result["available"]:
            available_count += 1

    availability_score = round((available_count / len(urls)) * 10, 1) if urls else 0

    return {
        "total_urls": len(urls),
        "available_urls": available_count,
        "availability_score": availability_score,
        "url_details": url_details
    }


def judge_plan_numerical(plan: dict) -> dict:
    """Оценивает план по числовой шкале от 0 до 10"""
    if not isinstance(plan, dict):
        plan = {}

    # Анализируем URL перед отправкой к модели
    urls_analysis = analyze_urls_quality(extract_urls_from_plan(plan))

    prompt = NUMERICAL_JUDGE_PROMPT.format(
        plan_json=json.dumps(plan, ensure_ascii=False, indent=2)
    )

    try:
        response = judge_llm.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system",
                 "content": "Ты эксперт по образовательным планам. Отвечай ТОЛЬКО в формате JSON без каких-либо дополнительных текстов, комментариев или объяснений."},
                {"role": "user", "content": prompt}
            ],
            temperature=0
        )

        # Извлекаем и парсим ответ
        if response.choices and len(response.choices) > 0:
            content = response.choices[0].message.content

            if content:
                content_clean = clean_json_response(content)

                try:
                    metrics = json.loads(content_clean)

                    # Добавляем анализ URL к метрикам
                    metrics["url_availability_score"] = urls_analysis["availability_score"]
                    metrics["total_urls_checked"] = urls_analysis["total_urls"]
                    metrics["available_urls_count"] = urls_analysis["available_urls"]

                    return {
                        "metrics": metrics,
                        "url_analysis": urls_analysis
                    }

                except json.JSONDecodeError as e:
                    print(f"Ошибка парсинга JSON: {e}")

        return create_default_numerical_metrics(urls_analysis)

    except Exception as e:
        print(f"Ошибка при оценке плана: {e}")
        return create_default_numerical_metrics(urls_analysis)


def clean_json_response(text: str) -> str:
    """Очищает ответ от markdown оберток и лишних символов"""
    if not text:
        return ""

    text = re.sub(r'^```json\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    text = text.strip()

    return text


def create_default_numerical_metrics(urls_analysis: dict = None) -> dict:
    """Создает метрики по умолчанию со значениями 0"""
    default_metrics = {
        "goal_alignment": 0,
        "diversity_of_subjects": 0,
        "progressive_complexity": 0,
        "resource_relevance": 0,
        "practical_orientation": 0,
        "level_and_diversity": 0,
        "risk_mitigation_present": 0,
    }

    if urls_analysis:
        default_metrics["url_availability_score"] = urls_analysis.get("availability_score", 0)
        default_metrics["total_urls_checked"] = urls_analysis.get("total_urls", 0)
        default_metrics["available_urls_count"] = urls_analysis.get("available_urls", 0)

    return {
        "metrics": default_metrics,
        "url_analysis": urls_analysis or {
            "total_urls": 0,
            "available_urls": 0,
            "availability_score": 0,
            "url_details": []
        }
    }


def print_evaluation_summary(profile_idx: int, metrics: dict, url_analysis: dict):
    """Выводит красивую сводку оценки"""
    print(f"\n📊 ОЦЕНКА ПРОФИЛЯ {profile_idx}")
    print("=" * 50)

    m = metrics
    print("🎯 МЕТРИКИ КАЧЕСТВА (0-10):")
    for key, value in m.items():
        if key not in ["url_availability_score", "total_urls_checked", "available_urls_count"]:
            emoji = "✅" if value >= 7 else "⚠️" if value >= 4 else "❌"
            print(f"  {emoji} {key.replace('_', ' ').title():25} {value}/10")

    print(f"\n🔗 АНАЛИЗ ССЫЛОК:")
    print(f"  Проверено ссылок: {url_analysis['total_urls']}")
    print(f"  Доступных ссылок: {url_analysis['available_urls']}")
    print(f"  Оценка доступности: {m.get('url_availability_score', 0)}/10")

    # Показываем проблемные ссылки
    problematic_urls = [u for u in url_analysis['url_details'] if not u['available']]
    if problematic_urls:
        print(f"\n⚠️  ПРОБЛЕМНЫЕ ССЫЛКИ:")
        for url_info in problematic_urls[:3]:  # Показываем первые 3
            print(f"  - {url_info['url'][:50]}... (ошибка: {url_info['error']})")


def main():
    try:
        with open("input_large_data.json", "r", encoding="utf-8") as f:
            profiles = json.load(f)
        print(f"Загружено профилей: {len(profiles)}")
    except Exception as e:
        print(f"Ошибка загрузки input_small_data.json: {e}")
        return

    results = []
    for idx, profile in enumerate(profiles, 1):
        print(f"\n{'=' * 60}")
        print(f"🎓 ОБРАБОТКА ПРОФИЛЯ {idx}/{len(profiles)}")
        print(f"{'=' * 60}")
        print(f"Цель: {profile.get('goal', 'Не указана')}")

        try:
            # Генерируем план
            plan = baseline_edu_model.generate(profile)
            print(f"✅ План сгенерирован")

            # Оцениваем план
            evaluation_result = judge_plan_numerical(plan)
            metrics = evaluation_result["metrics"]
            url_analysis = evaluation_result["url_analysis"]

            # Выводим сводку
            print_evaluation_summary(idx, metrics, url_analysis)

            # Сохраняем полные результаты
            results.append({
                "profile": profile,
                "evaluation": evaluation_result
            })

        except Exception as e:
            print(f"❌ Ошибка при обработке профиля {idx}: {repr(e)}")
            import traceback
            traceback.print_exc()
            results.append({
                "profile": profile,
                "evaluation": create_default_numerical_metrics()
            })

    # Сохраняем результаты
    try:
        with open("output_detailed.json", "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=4)
        print(f"\n✅ Обработка завершена. Детальные результаты сохранены в output_detailed.json")

        # Сохраняем также упрощенную версию
        simplified_results = []
        for result in results:
            simplified_results.append({
                "goal": result["profile"].get("goal"),
                "key_metrics": {
                    k: v for k, v in result["evaluation"]["metrics"].items()
                    if
                    k not in ["url_availability_score", "total_urls_checked", "available_urls_count"]
                },
                "url_availability": result["evaluation"]["metrics"].get("url_availability_score", 0)
            })

        with open("output_simplified.json", "w", encoding="utf-8") as f:
            json.dump(simplified_results, f, ensure_ascii=False, indent=4)
        print("✅ Упрощенные результаты сохранены в output_simplified.json")

    except Exception as e:
        print(f"❌ Ошибка сохранения результатов: {e}")


if __name__ == "__main__":
    main()