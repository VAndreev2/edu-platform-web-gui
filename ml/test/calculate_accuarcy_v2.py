import json
from statistics import mean


def load_json(path: str):
    """Загрузка данных из JSON-файла."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def compute_ito_accuracy(ito_scores: dict) -> float:
    """
    Вычисление точности одной ИТО как среднего арифметического
    всех критериев k_i.
    """
    values = list(ito_scores.values())
    return sum(values) / len(values)


def compute_model_accuracy(evaluations: list) -> float:
    """
    Вычисляет итоговую точность модели как среднее
    точностей всех ИТО.
    """
    ito_accuracies = [compute_ito_accuracy(ito) for ito in evaluations]
    return mean(ito_accuracies)


def main():
    # Пути к файлам
    path_no_rag = "evaluations_noRAG.json"
    path_with_rag = "evaluations_withRAG.json"

    # Загрузка данных
    eval_no_rag = load_json(path_no_rag)
    eval_with_rag = load_json(path_with_rag)

    # Вычисление точностей
    accuracy_no_rag = compute_model_accuracy(eval_no_rag)
    accuracy_with_rag = compute_model_accuracy(eval_with_rag)

    print("Точность модели без RAG:", round(accuracy_no_rag, 4))
    print("Точность модели с RAG:", round(accuracy_with_rag, 4))


if __name__ == "__main__":
    main()
