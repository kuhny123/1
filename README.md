# ИС «Автопрокат» — экзамен: анализ, ТЗ и диаграммы

Тема: **прокат автомобилей**.

Диаграммы лежат в двух форматах:

1. **draw.io / diagrams.net** (оранжевое приложение с тремя кубами) — папка `drawio/`
2. **Microsoft Visio 2010** — папка `visio/` (`.vdx`)

## Как открыть в draw.io (рекомендуется)

Самый удобный файл: **`drawio/Avtoprokat_vse_diagrammy.drawio`** — все листы во вкладках.

- В браузере: https://app.diagrams.net → **Open existing diagram** → Device → выбрать `.drawio`
- В приложении draw.io Desktop: **File → Open**
- В VS Code / Cursor: расширение *Draw.io Integration*, открыть файл как схему

Отдельные листы: `drawio/01_….drawio` … `drawio/11_….drawio`.

Печать: File → Export as → PDF / PNG. Для Word: скопировать лист или вставить PNG из `preview/`.

## Как открыть в Visio 2010

1. **Файл → Открыть**.
2. Тип файлов: **XML-рисунок (*.vdx)**.
3. Файл из папки `visio`.
4. При сдаче: **Сохранить как → Рисунок Visio (*.vsd)**.

## Состав (как на слайде экзамена)

| № | Что требуется | draw.io | Visio |
|---|----------------|---------|--------|
| 1 | Анализ предметной области | `docs/01_Analiz_predmetnoy_oblasti_Avtoprokat.docx` | |
| 2 | Техническое задание | `docs/02_Tehnicheskoe_zadanie_Avtoprokat.docx` | |
| 3 | SADT / IDEF0 контекст A-0 | `drawio/01_SADT_A-0_kontekst.drawio` | `visio/01_….vdx` |
| 3 | SADT декомпозиция A0 | `drawio/02_SADT_A0_dekompozitsiya.drawio` | `visio/02_….vdx` |
| 3 | DFD контекст | `drawio/03_DFD_kontekst.drawio` | `visio/03_….vdx` |
| 3 | DFD уровень 1 | `drawio/04_DFD_uroven1.drawio` | `visio/04_….vdx` |
| 3 | Диаграмма базы данных | `drawio/05_ER_baza_dannyh.drawio` | `visio/05_….vdx` |
| 3 | EPS / EPC | `drawio/06_EPC_vydacha_avto.drawio` | `visio/06_….vdx` |
| 4 | UML прецеденты | `drawio/07_UML_pretsedenty.drawio` | `visio/07_….vdx` |
| 4 | UML деятельность | `drawio/08_UML_deyatelnost.drawio` | `visio/08_….vdx` |
| 4 | UML последовательность | `drawio/09_UML_posledovatelnost.drawio` | `visio/09_….vdx` |
| 4 | UML классы (дополнительно) | `drawio/10_UML_klassy.drawio` | `visio/10_….vdx` |
| 4 | UML состояния (дополнительно) | `drawio/11_UML_sostoyaniya.drawio` | `visio/11_….vdx` |

Все схемы одним файлом: `drawio/Avtoprokat_vse_diagrammy.drawio`.

Превью: `preview/*.png`.

## Пересборка

```bash
python3 tools/generate_diagrams.py
python3 tools/create_docs.py
```
