# Модель состояний выпускной работы (ВКР)

## Роли

| Код | Роль | Тип |
|---|---|---|
| student | Студент | внутренняя (дорожка «Студент») |
| supervisor | Руководитель | внутренняя (дорожка «Руководитель») |
| norm_controller | Нормоконтролёр | внутренняя (дорожка «Нормоконтролёр») |
| reviewer | Рецензент | внешняя (отдельный пул) |
| system | Система | автоматические шаги (дорожка «Система») |

## Состояния

| Код | Название | Описание |
|---|---|---|
| draft | Черновик | Студент загрузил работу и ещё не отправил её руководителю (начальное). |
| on_supervisor_review | На проверке у руководителя | Руководитель проверяет содержание работы и оригинальность текста. |
| revision | На доработке | Руководитель вернул работу с замечаниями, у студента 14 дней на исправление. |
| on_examination | На нормоконтроле и рецензировании | Параллельно идут проверка оформления и внешнее рецензирование. |
| admitted | Допущена к защите | Нормоконтроль пройден, рецензия положительная (конечное, успех). |
| not_admitted | Не допущена к защите | Нормоконтроль не пройден или рецензия неудовлетворительная (конечное, отказ). |
| expired | Закрыта по сроку | Студент не вернул работу после доработки за 14 дней (конечное, закрытие по сроку). |
| withdrawn | Отозвана | Студент отозвал работу до допуска к защите (конечное, отмена). |

## Таблица переходов

| № | Текущее состояние | Действие | Роль | Условие перехода | Новое состояние |
|---|---|---|---|---|---|
| 0 | — | create | student | — | draft |
| 1 | draft | submit | student | page_count ≥ 40 | on_supervisor_review |
| 2 | draft | withdraw | student | — | withdrawn |
| 3 | on_supervisor_review | approve | supervisor | originality ≥ 70 | on_examination |
| 4 | on_supervisor_review | return_for_revision | supervisor | — | revision |
| 5 | on_supervisor_review | withdraw | student | — | withdrawn |
| 6 | revision | resubmit | student | page_count ≥ 40 | on_supervisor_review |
| 7 | revision | withdraw | student | — | withdrawn |
| 8 | revision | expire | system | — (срок 14 дней по таймеру BPMN) | expired |
| 9 | on_examination | check_format | norm_controller | norm_control_passed ещё не задан | on_examination (меняет norm_control_passed) |
| 10 | on_examination | submit_review | reviewer | review_grade ещё не задан | on_examination (меняет review_grade) |
| 11 | on_examination | admit | system | norm_control_passed = true и review_grade ≥ 3 | admitted |
| 12 | on_examination | reject | system | обе ветви завершены и (norm_control_passed = false или review_grade = 2) | not_admitted |

- Переходы с условием по полям сущности: 1, 3, 6, 11, 12.
- Действие из нескольких состояний: withdraw (draft, on_supervisor_review, revision).
- Возврат на доработку и повторная отправка: 4 → 6.
- Параллельные ветви BPMN (нормоконтроль и рецензирование) отражены полями norm_control_passed и review_grade: их меняют действия 9 и 10, а статус меняется только действиями 11 и 12, когда заданы оба поля.
- Из конечных состояний (admitted, not_admitted, expired, withdrawn) переходов нет.
