import json
import os
import re
from dotenv import load_dotenv
from ml.models.baseline import baseline_edu_model
from langfuse.openai import OpenAI
from prompt_validate import JUDGE_PROMPT

load_dotenv()
openai_api_key = os.environ.get("OPENAI_API_KEY")
judge_llm = OpenAI(api_key=openai_api_key)


def judge_plan(plan: dict) -> dict:
    if not isinstance(plan, dict):
        plan = {}

    prompt = JUDGE_PROMPT.format(plan_json=json.dumps(plan, ensure_ascii=False, indent=2))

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

        # Извлекаем контент из ответа
        if response.choices and len(response.choices) > 0:
            content = response.choices[0].message.content
            print(f"Сырой ответ от модели: {repr(content)}")  # Для отладки

            if content:
                # Очищаем ответ от возможных оберток
                content_clean = clean_json_response(content)
                print(f"Очищенный ответ: {repr(content_clean)}")  # Для отладки

                try:
                    result = json.loads(content_clean)
                    print(f"Успешно распарсенный JSON: {result}")  # Для отладки
                    return result
                except json.JSONDecodeError as e:
                    print(f"Ошибка парсинга JSON: {e}")
                    # Пробуем исправить JSON
                    fixed_json = fix_json_string(content_clean)
                    if fixed_json:
                        return fixed_json

        # Если не удалось извлечь JSON
        return create_default_metrics()

    except Exception as e:
        print(f"Ошибка при оценке плана: {e}")
        return create_default_metrics()


def clean_json_response(text: str) -> str:
    """Очищает ответ от markdown оберток и лишних символов"""
    if not text:
        return ""

    # Удаляем обертки ```json и ```
    text = re.sub(r'^```json\s*', '', text)
    text = re.sub(r'\s*```$', '', text)

    # Удаляем лишние пробелы в начале и конце
    text = text.strip()

    return text


def fix_json_string(json_str: str) -> dict:
    """Пытается исправить распространенные ошибки в JSON строке"""
    try:
        # Пробуем найти JSON объект с помощью regex
        json_match = re.search(r'\{.*\}', json_str, re.DOTALL)
        if json_match:
            json_str = json_match.group(0)

        # Заменяем кавычки если нужно
        json_str = json_str.replace("'", '"')

        # Исправляем булевы значения (true/false)
        json_str = re.sub(r':\s*true\b', ': true', json_str)
        json_str = re.sub(r':\s*false\b', ': false', json_str)

        # Убеждаемся, что ключи в двойных кавычках
        json_str = re.sub(r'(\w+)\s*:', r'"\1":', json_str)

        return json.loads(json_str)
    except:
        return create_default_metrics()


def create_default_metrics():
    """Создает метрики по умолчанию со значениями False"""
    return {
        "logical_consistency": False,
        "goal_alignment": False,
        "diversity_of_subjects": False,
        "progressive_complexity": False,
        "resource_relevance": False,
        "practical_orientation": False,
        "real_course_links": False,
        "no_contradictions": False,
        "risk_mitigation_present": False,
        "expected_outcome_clear": False
    }


def main():
    try:
        with open("input_large_data.json", "r", encoding="utf-8") as f:
            profiles = json.load(f)
        print(f"Загружено профилей: {len(profiles)}")
    except Exception as e:
        print(f"Ошибка загрузки input_1.json: {e}")
        return

    results = []
    for idx, profile in enumerate(profiles, 1):
        print(f"\n=== Обработка профиля {idx}/{len(profiles)} ===")
        print(f"Профиль: {profile}")

        try:
            # Генерируем план
            plan = baseline_edu_model.generate(profile)
            print(f"Сгенерированный план: {json.dumps(plan, ensure_ascii=False, indent=2)}")

            # Оцениваем план
            metrics = judge_plan(plan)
            results.append(metrics)
            print(f"Финальные метрики: {metrics}")

        except Exception as e:
            print(f"Ошибка при обработке профиля {idx}: {repr(e)}")
            import traceback
            traceback.print_exc()
            results.append(create_default_metrics())

    # Сохраняем результаты
    try:
        with open("output_with_RAG.json", "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=4)
        print(f"\n✅ Обработка завершена. Сохранено результатов: {len(results)}")
    except Exception as e:
        print(f"Ошибка сохранения результатов: {e}")


if __name__ == "__main__":
    main()