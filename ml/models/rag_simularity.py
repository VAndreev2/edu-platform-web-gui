import os
import json
from dotenv import load_dotenv

try:
    from langfuse.openai import OpenAI
except Exception:
    import langfuse.openai as _openai_old


    class OpenAI:
        def __init__(self, api_key=None):
            if api_key:
                _openai_old.api_key = api_key

        def __getattr__(self, name):
            return getattr(_openai_old, name)

from ml.models.schemas import CourseList

load_dotenv()
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY не найден в переменных окружения.")

client = OpenAI(api_key=OPENAI_API_KEY)

# --- ОБНОВЛЕННЫЙ ПРОМПТ ДЛЯ ГЕНЕРАЦИИ КУРСОВ БЕЗ RAG ---
COURSE_GENERATION_PROMPT = """
Ты — эксперт по российским онлайн-курсам для школьников 10-11 классов.
Сгенерируй {k} наиболее подходящих образовательных курсов на основе полного профиля ученика.

ПРОФИЛЬ УЧЕНИКА:
{user_profile}

ТРЕБОВАНИЯ К КУРСАМ:
1. Соответствие цели обучения и интересам ученика
2. Учет текущего уровня навыков
3. Учет бюджета: {budget}
4. Учет занятости: {employment} 
5. Учет предпочтений в обучении: {learning_preference}
6. Учет класса обучения: {grade}

ФОРМАТ КУРСА (для каждого):
- title: Название курса (реальное или типичное для российских платформ)
- summary: Краткое описание (2-3 предложения)
- link: Реалистичная ссылка на курс (или пример формата ссылки)
- level: Уровень сложности (basic / intermediate / advanced)

ПЛАТФОРМЫ ДЛЯ ОРИЕНТИРА:
- Stepik, Яндекс.Практикум, GeekBrains, Skillbox, Нетология
- Учи.ру, Фоксфорд, InternetUrok, Лекториум
- Coursera (российские курсы), Открытое образование

Верни строго JSON в формате, соответствующем схеме CourseList.
"""


def retrieve_courses(user_profile: str, k: int = 3):
    """
    Генерация курсов без RAG на основе полного профиля пользователя.
    """
    try:
        # Парсим профиль для извлечения отдельных полей
        profile_lines = user_profile.strip().split('\n')
        profile_data = {}
        for line in profile_lines:
            if ':' in line:
                key, value = line.split(':', 1)
                profile_data[key.strip()] = value.strip()

        # Извлекаем данные с fallback значениями
        budget = profile_data.get('Бюджет', 'не указан')
        employment = profile_data.get('Занятость', 'не указана')
        learning_preference = profile_data.get('Предпочтения в обучении', 'не указаны')
        grade = profile_data.get('Класс', 'не указан')

        prompt_text = COURSE_GENERATION_PROMPT.format(
            user_profile=user_profile,
            k=k,
            budget=budget,
            employment=employment,
            learning_preference=learning_preference,
            grade=grade
        )

        print("Промпт для генерации курсов:\n", prompt_text)

        # Вызов OpenAI API для генерации курсов
        response = client.chat.completions.create(
            model="gpt-4.1",
            messages=[
                {"role": "system",
                 "content": "Ты — эксперт по онлайн-образованию в России. Генерируй реалистичные образовательные курсы."},
                {"role": "user", "content": prompt_text}
            ],
            temperature=0.3,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "CourseList",
                    "schema": CourseList.model_json_schema()
                }
            }
        )

        # Парсим ответ
        content = response.choices[0].message.content
        print("Raw LLM content (курсы):", content)

        if isinstance(content, str):
            data = json.loads(content)
        else:
            data = content

        courses = CourseList(**data)
        result = json.loads(courses.model_dump_json())
        print("Сгенерированные курсы:", result)
        return result

    except Exception as e:
        print(f"Ошибка генерации курсов: {e}")
        import traceback
        traceback.print_exc()
        # Fallback - пустой список курсов
        return {"courses": []}


# Старая функция для обратной совместимости (если нужна)
def retrieve_courses_no_rag_internet(user_profile: str, k: int = 3):
    """
    Альтернативный режим без RAG (старая версия).
    """
    return retrieve_courses(user_profile, k)