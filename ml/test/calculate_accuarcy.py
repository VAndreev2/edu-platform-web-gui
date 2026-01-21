import json


def calculate_overall_score(plan):
    """
    Пересчитывает overall_score как среднее всех метрик.
    Используются:
    7 метрик из key_metrics + url_availability = 8 метрик.
    """
    key_metrics = plan["key_metrics"]
    url_availability = plan["url_availability"]

    total_sum = (
        key_metrics["goal_alignment"] +
        key_metrics["diversity_of_subjects"] +
        key_metrics["progressive_complexity"] +
        key_metrics["resource_relevance"] +
        key_metrics["practical_orientation"] +
        key_metrics["level_and_diversity"] +
        key_metrics["risk_mitigation_present"] +
        url_availability
    )

    overall_score = total_sum / 8
    return round(overall_score, 2)


def process_plans(json_file_path):
    """
    Обрабатывает JSON файл с планами, добавляет поле overall_score.
    """
    with open(json_file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)

    total_corrected_scores = 0
    plan_count = 0

    print("ПЕРЕСЧЁТ overall_score:")
    print("=" * 70)

    for i, plan in enumerate(data, 1):
        corrected_score = calculate_overall_score(plan)

        # Добавляем новое поле
        plan["overall_score"] = corrected_score

        total_corrected_scores += corrected_score
        plan_count += 1

        print(f"План {i}: {plan['goal']}")
        print(f"  Новый overall_score: {corrected_score}")
        print("-" * 50)

    final_accuracy = total_corrected_scores / plan_count

    print("\n" + "=" * 70)
    print("ФИНАЛЬНЫЕ РЕЗУЛЬТАТЫ:")
    print(f"Количество планов: {plan_count}")
    print(f"Итоговая точность модели: {final_accuracy:.2f}/10")

    # Сохранение
    output_file = json_file_path.replace('.json', '_corrected.json')
    with open(output_file, 'w', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=4)

    print(f"\nОбновленный файл сохранён как: {output_file}")
    return final_accuracy, data


def calculate_final_accuracy_only(json_file_path):
    """
    Быстрый расчёт точности модели без изменения JSON.
    """
    with open(json_file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)

    total_score = 0

    for plan in data:
        key_metrics = plan["key_metrics"]
        url_availability = plan["url_availability"]

        total_metrics = sum([
            key_metrics["goal_alignment"],
            key_metrics["diversity_of_subjects"],
            key_metrics["progressive_complexity"],
            key_metrics["resource_relevance"],
            key_metrics["practical_orientation"],
            key_metrics["level_and_diversity"],
            key_metrics["risk_mitigation_present"],
            url_availability
        ])

        plan_score = total_metrics / 8
        total_score += plan_score

    final_accuracy = total_score / len(data)
    print(f"Рассчитано планов: {len(data)}")
    print(f"Итоговая точность модели: {final_accuracy:.2f}/10")

    return final_accuracy


if __name__ == "__main__":
    json_file_path = "output_simplified.json"
    process_plans(json_file_path)
