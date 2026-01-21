NUMERICAL_JUDGE_PROMPT = """
Ты — эксперт по оценке образовательных траекторий школьников.

Тебе дан JSON с учебным планом ученика:
{plan_json}

Оцени этот план по следующим критериям по шкале от 0 до 10, где:
0 - полностью отсутствует/не соответствует
5 - удовлетворительно/частично соответствует  
10 - отлично/полностью соответствует

Критерии оценки:
1. logical_consistency (0-10) - логическая последовательность и связность тем, плавные переходы между модулями
2. goal_alignment (0-10) - степень соответствия поставленной цели обучения
3. diversity_of_subjects (0-10) - разнообразие и сбалансированность предметов/тем
4. progressive_complexity (0-10) - постепенное повышение сложности материала
5. resource_relevance (0-10) - актуальность и релевантность рекомендуемых ресурсов
6. practical_orientation (0-10) - наличие практических заданий и применимость знаний
7. level_and_diversity (0-10) - разнообразие уровней сложности и типов материалов (теория, практика, проекты)
8. no_contradictions (0-10) - отсутствие внутренних противоречий в плане
9. risk_mitigation_present (0-10) - наличие стратегий преодоления трудностей
10. expected_outcome_clear (0-10) - ясность и измеримость ожидаемых результатов

Дополнительные аспекты для оценки:
- Уровень сложности: соответствие текущему уровню ученика
- Разнообразие форматов: видео, тексты, интерактивные задания
- Адаптивность: возможность корректировки плана
- Мотивационная составляющая: интересность и вовлекаемость

Верни ТОЛЬКО JSON без каких-либо дополнительных текстов.

Пример правильного ответа:
{{
  "logical_consistency": 8,
  "goal_alignment": 9,
  "diversity_of_subjects": 7,
  "progressive_complexity": 6,
  "resource_relevance": 8,
  "practical_orientation": 7,
  "level_and_diversity": 8,
  "no_contradictions": 10,
  "risk_mitigation_present": 5,
  "expected_outcome_clear": 9
}}
"""

JUDGE_PROMPT = """
Ты — эксперт по оценке образовательных траекторий школьников.

Тебе дан JSON с учебным планом ученика:
{plan_json}

Оцени этот план по следующим критериям, отвечая ТОЛЬКО в JSON-формате со значениями true/false:

- logical_consistency: последовательность и логика тем
- goal_alignment: соответствие поставленной цели обучения  
- diversity_of_subjects: разнообразие предметов и тем
- progressive_complexity: постепенное повышение сложности
- resource_relevance: актуальность и соответствие курсов в recommended_resources
- practical_orientation: наличие практической направленности
- real_course_links: наличие валидных ссылок на реальные курсы
- no_contradictions: отсутствие противоречий между focus/result
- risk_mitigation_present: наличие и содержательность рекомендаций/предупреждений
- expected_outcome_clear: ясность и конкретность ожидаемого результата

Верни ТОЛЬКО JSON без каких-либо дополнительных текстов, комментариев или объяснений.

Пример правильного ответа:
{{
  "logical_consistency": true,
  "goal_alignment": false,
  "diversity_of_subjects": true,
  "progressive_complexity": true,
  "resource_relevance": false,
  "practical_orientation": true,
  "real_course_links": true,
  "no_contradictions": true,
  "risk_mitigation_present": false,
  "expected_outcome_clear": true
}}
"""