import json
from ml.models.baseline import baseline_edu_model

def main():
    # Загружаем входные профили
    try:
        with open("input_large_data.json", "r", encoding="utf-8") as f:
            profiles = json.load(f)
        print(f"Загружено профилей: {len(profiles)}")
    except Exception as e:
        print(f"Ошибка загрузки input_large_data.json: {e}")
        return

    results = []

    for idx, profile in enumerate(profiles, 1):
        print(f"\n{'=' * 60}")
        print(f"ГЕНЕРАЦИЯ ПЛАНА {idx}/{len(profiles)}")
        print(f"{'=' * 60}")
        print(f"Цель: {profile.get('goal', 'Не указана')}")

        try:
            plan = baseline_edu_model.generate(profile)
            print("План успешно сгенерирован")
            results.append({
                "profile": profile,
                "plan": plan
            })
        except Exception as e:
            print(f"Ошибка при генерации плана: {e}")
            results.append({
                "profile": profile,
                "plan": {"error": str(e)}
            })

    # Сохраняем только планы
    try:
        with open("output_large_plans_withRAG.json", "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=4)

        print("\nФайл output_large_plans_withRAG.json успешно сохранён")

    except Exception as e:
        print(f"Ошибка сохранения output_large_plans_withRAG.json: {e}")


if __name__ == "__main__":
    main()
