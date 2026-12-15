# ИС «Автопрокат» — экзамен: анализ, ТЗ и диаграммы Visio 2010

Тема: **прокат автомобилей**. Файлы открываются в **Microsoft Visio 2010** как XML-рисунок (`.vdx`).

## Как открыть в Visio 2010

1. Запустите Microsoft Visio 2010.
2. **Файл → Открыть**.
3. Тип файлов: **XML-рисунок (*.vdx)** / *Visio XML Drawing*.
4. Выберите нужный файл из папки `visio`.
5. При необходимости: **Файл → Сохранить как → Рисунок Visio (*.vsd)** — так удобнее сдавать на компьютере кафедры.

Листы уже в альбомной ориентации (примерно A3). Фигуры можно двигать, менять шрифт (Arial), печатать.

Превью тех же схем (если Visio нет под рукой): папка `preview/*.png`.

## Состав (как на слайде экзамена)

| № | Что требуется | Файл |
|---|----------------|------|
| 1 | Анализ предметной области | `docs/01_Analiz_predmetnoy_oblasti_Avtoprokat.docx` |
| 2 | Техническое задание | `docs/02_Tehnicheskoe_zadanie_Avtoprokat.docx` |
| 3 | SADT / IDEF0 контекст A-0 | `visio/01_SADT_A-0_kontekst.vdx` |
| 3 | SADT декомпозиция A0 | `visio/02_SADT_A0_dekompozitsiya.vdx` |
| 3 | DFD контекст | `visio/03_DFD_kontekst.vdx` |
| 3 | DFD уровень 1 | `visio/04_DFD_uroven1.vdx` |
| 3 | Диаграмма базы данных (ER/IE) | `visio/05_ER_baza_dannyh.vdx` |
| 3 | EPS / EPC | `visio/06_EPC_vydacha_avto.vdx` |
| 4 | UML прецеденты | `visio/07_UML_pretsedenty.vdx` |
| 4 | UML деятельность | `visio/08_UML_deyatelnost.vdx` |
| 4 | UML последовательность | `visio/09_UML_posledovatelnost.vdx` |
| 4 | UML классы (дополнительно) | `visio/10_UML_klassy.vdx` |
| 4 | UML состояния (дополнительно) | `visio/11_UML_sostoyaniya.vdx` |

Пункты 4 «классы» и «переходы состояний» на слайде не выделены — файлы всё равно положены, чтобы был полный комплект UML.

## Пересборка

```bash
python3 tools/generate_diagrams.py
python3 tools/create_docs.py
```
