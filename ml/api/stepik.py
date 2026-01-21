import json
import requests

# ====== 1. Укажите ваши ключи ======
CLIENT_ID = "MVW1UyRZZZCFTHXb4oKve2LXD5HTSfLI06Z4BOTI"
CLIENT_SECRET = "x7oAOTCaRq0vdi35DOypmpnUPPdSsyqd6PTNIwhlSEGAr8MpRTwaELomU0ztDqFTXoY4XziyoQNZxltm6zHpj866B54zo9mpXFD0yUg9HY7CeDLiPpyhZeZEpUD73cHQ"

# ====== 2. Получаем OAuth2 токен ======
def get_token(client_id, client_secret):
    auth = requests.auth.HTTPBasicAuth(client_id, client_secret)
    data = {'grant_type': 'client_credentials'}
    resp = requests.post('https://stepik.org/oauth2/token/', data=data, auth=auth)
    if resp.status_code != 200:
        raise Exception(f"Ошибка получения токена: {resp.status_code} {resp.text}")
    token = resp.json()['access_token']
    return token

# ====== 3. Подтягиваем курсы ======
def fetch_stepik_courses(token, page_size=100, max_pages=10):
    courses = []
    headers = {'Authorization': f'Bearer {token}'}

    for page in range(1, max_pages + 1):
        url = f"https://stepik.org/api/courses?page={page}&page_size={page_size}"
        resp = requests.get(url, headers=headers)
        if resp.status_code != 200:
            print(f"Ошибка при запросе API: {resp.status_code}")
            break

        data = resp.json()
        courses.extend(data.get("courses", []))

        if not data.get("meta", {}).get("has_next", False):
            break

    return courses


def clean_courses(courses):
    """
    Очищает список курсов, оставляя только id, title, summary и формирует ссылку на курс.
    """
    cleaned = []
    for course in courses:
        cleaned.append({
            "title": course.get("title"),
            "summary": course.get("summary", ""),
            "link": f"https://stepik.org/course/{course.get('id')}/",
            "level": course.get("course_type", ""),
        })
    return cleaned


def save_courses_to_json(courses, filename="stepik_courses_clean_1.json"):
    """
    Сохраняет список курсов в JSON файл.
    """
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(courses, f, ensure_ascii=False, indent=2)
    print(f"Сохранено {len(courses)} курсов в {filename}")


# ====== Основной блок ======
if __name__ == "__main__":
    print("Получаем токен...")
    token = get_token(CLIENT_ID, CLIENT_SECRET)

    print("Загружаем курсы с Stepik...")
    courses = fetch_stepik_courses(token, page_size=100, max_pages=50)
    print(f"Найдено {len(courses)} курсов")

    print("Очищаем курсы...")
    cleaned_courses = clean_courses(courses)

    print("Сохраняем в JSON...")
    save_courses_to_json(cleaned_courses)