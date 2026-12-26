# TRIZ Agent Protocol — протокол ТРИЗ для ИИ-агентов

TRIZ Agent Protocol помогает человеку и ИИ-агенту разобрать сложную задачу по методам ТРИЗ. Результат работы — запись решения, где видно, какие факты подтверждены, в чём противоречие, какие варианты рассмотрены и как проверить выбранный вариант.

Протокол можно применять вручную по [шаблону задачи](templates/TRIZ_TASK.md) или подключить как [навык агента](skills/triz-problem-solving/SKILL.md). Для проверки структуры JSON и подготовки отчёта в Markdown есть автономная утилита на Python.

## Состояние проекта

[Версия 0.3.2](CHANGELOG.md) остаётся экспериментальной. Для четырёх задач можно подготовить два набора входных файлов и проверить их перед запуском модели. В одном случае агент получает только материалы задачи, в другом — ещё и протокол. Демонстрационные ответы смоделированы. Влияние протокола на качество решений предстоит проверить в [реальных прогонах с независимой оценкой](docs/ROADMAP.md).

## Быстрый запуск

Выполняйте команды из корня [клонированного репозитория](docs/installation-ru.md). Достаточно Python 3.10 или новее и стандартной библиотеки.

### Посмотреть готовый разбор

Проверьте [пример безопасного рефакторинга](examples/software/safe-refactor.json) и откройте созданный отчёт `analysis.md`.

```bash
python -m triz_protocol validate examples/software/safe-refactor.json
python -m triz_protocol render examples/software/safe-refactor.json --language ru --output analysis.md
```

Ответ `VALID` означает, что запись прошла проверки валидатора. Работоспособность решения проверяют отдельно. Другие примеры показывают, как разобрать [расхождения между источниками](examples/research/conflicting-sources.json) и [выбрать инструмент с возможностью отката](examples/process/reversible-tool-selection.json).

### Разобрать свою задачу

Замените проблему и цель своими формулировками. Команда `analyze` создаёт черновик. Для пустого шаблона используйте `init` вместо `analyze`.

```bash
python -m triz_protocol analyze task.json --mode lite --problem "Импорт задерживает обработку заказов" --goal "Сократить время импорта вдвое без потери заказов"
```

Заполните `task.json` вместе с агентом по [краткой инструкции](protocol/TRIZ_LITE_RU.md). Укажите наблюдения, противоречие, доступные ресурсы и способ проверки результата. Затем проверьте запись и сформируйте отчёт.

```bash
python -m triz_protocol validate task.json
python -m triz_protocol render task.json --language ru --output task.md
```

### Сравнить демонстрационные результаты

Обе серии ответов уже есть в репозитории. Первые две команды рассчитывают показатели для каждой серии, третья сохраняет разницу в `comparison.json`.

```bash
python -m triz_protocol benchmark-suite benchmarks/suite-v1/suite.json benchmarks/suite-v1/results/baseline-demo --output baseline-score.json
python -m triz_protocol benchmark-suite benchmarks/suite-v1/suite.json benchmarks/suite-v1/results/protocol-demo --output protocol-score.json
python -m triz_protocol compare baseline-score.json protocol-score.json --output comparison.json
```

### Подготовить собственный эксперимент

Замените `MODEL`, `VERSION` и `FIXED` названием модели, версией и настройками генерации. Выберите новый каталог для каждой пары прогонов.

```bash
python -m triz_protocol prepare-experiment benchmarks/suite-v1/suite.json experiment-001 --protocol-path skills/triz-problem-solving --pair-id pair-001 --model MODEL --model-version VERSION --decoding FIXED
python -m triz_protocol verify-experiment experiment-001
```

Эти команды готовят файлы и проверяют их целостность. Модель запускают отдельно для каждого условия. Подробнее о порядке проведения и метриках см. в [руководстве по оценке](docs/evaluation-ru.md).

## Режимы

| Режим | Когда применять | Обязательный анализ |
|---|---|---|
| `lite` | Ограниченная, но нетривиальная задача | Факты, цель, ИКР, противоречие, ресурсы, проверка |
| `analysis` | Повторяющаяся или архитектурная проблема | Lite + функции, причины, альтернативы, оценка |
| `ariz-guided` | Устойчивый конфликт без очевидного решения | Analysis + оперативная зона и время, предельные конфигурации, физическое противоречие |

## Состав репозитория

- `docs/` — методология, терминология, ограничения и интеграция;
- `protocol/` — процедуры для чтения человеком;
- `schemas/` — машиночитаемый контракт;
- `knowledge/` — расширяемые авторские каталоги шаблонов;
- `skills/` — переносимый навык для ИИ-агента;
- `triz_protocol/` — автономный CLI и валидатор;
- `examples/`, `tests/`, `benchmarks/` — примеры, тесты и проверочные наборы.
- `templates/` — готовые формы задачи, контекстной воронки и записи решения.

## Документация

- [Установка](docs/installation-ru.md) · [Команды](docs/commands-ru.md) · [Подключение к проекту](docs/project-integration-ru.md)
- [Методология](docs/methodology-ru.md) · [Термины](docs/terminology-ru.md) · [Ограничения](docs/limitations-ru.md)
- [Оценка](docs/evaluation-ru.md) · [План развития](docs/ROADMAP.md) · [Версии](docs/VERSIONING.md)

## Ограничения

- Ответ языковой модели является предложением, а не доказательством.
- Протокол требует кратких проверяемых артефактов, а не раскрытия скрытой цепочки рассуждений.
- Репозиторий не содержит скопированных матриц противоречий, текстов стандартных решений, учебных материалов или сторонних разборов.
- Значимые решения требуют профильной экспертизы и независимой проверки.

См. [CONTRIBUTING.md](CONTRIBUTING.md), [ограничения на русском](docs/limitations-ru.md) и [полный англоязычный перечень](docs/limitations.md).

## Лицензия

Код и оригинальные тексты проекта распространяются по лицензии MIT. Названия TRIZ/ТРИЗ и ARIZ/АРИЗ обозначают сложившуюся методологию, связанную с Генрихом Альтшуллером и сообществом ТРИЗ. Внешние материалы в репозиторий не включены.
