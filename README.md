# smthng

A sleek, local, Python-based Markdown note-taking application inspired by Obsidian. Built with `PyQt6` and modern web technologies for rendering and graph visualization.

## Features

1. **Minimalist UI**: A clean, serious, dark-themed interface built natively in Qt.
2. **Tabbed Editor**: Open multiple Markdown files simultaneously. Tabs indicate unsaved changes (`●`) and auto-save on close.
3. **Interactive Graph**: See the connections between your notes. Toggle seamlessly between a **2D** force-directed graph (Vis.js) and a stunning **3D** interactive visualization (3d-force-graph).
4. **Live Markdown & LaTeX Preview**: Split your editor to see real-time rendering of your Markdown and mathematical formulas (`$$E=mc^2$$`). Powered locally by `marked.js` and `KaTeX`.
5. **Wiki-Link Autocomplete**: Type `[[` to instantly see a dropdown of all your notes, making linking effortless.
6. **Customizable Themes**: Built-in settings panel to live-edit the colors of your sidebar, editor, graph, and accent tones.

## Installation

1. Clone the repository.
2. Ensure you have Python 3.10+ installed.
3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the application:
```bash
python run.py
```

By default, it will open the `demo_vault` directory as your workspace.

### Keybindings
- `Ctrl+P`: Toggle Markdown/LaTeX preview pane
- `Ctrl+S`: Save current note
- `Ctrl+Shift+S`: Save all open notes
- `Ctrl+O`: Open a different Vault directory
- `Ctrl+Click`: Click a `[[link]]` to navigate to that note

## Tech Stack
- **UI Framework**: `PyQt6`
- **Embedded Browser**: `PyQt6-WebEngine`
- **Markdown Parsing**: `marked.js`
- **Math Rendering**: `KaTeX`
- **Graph Visualization**: `vis-network` (2D) & `3d-force-graph` (3D)







# фылодрволфыр

Элегантное, локальное приложение для создания заметок в формате Markdown на базе Python, вдохновленное Obsidian. Создано с использованием `PyQt6` и современных веб-технологий для рендеринга и визуализации графов.

## Возможности

1. **Минималистичный интерфейс**: Чистый, строгий интерфейс с темной темой, созданный нативно на Qt.
2. **Редактор с вкладками**: Открывайте несколько Markdown-файлов одновременно. Вкладки показывают несохраненные изменения (`●`) и автоматически сохраняются при закрытии.
3. **Интерактивный граф**: Просматривайте связи между вашими заметками. Легко переключайтесь между **2D**-графом на основе сил (Vis.js) и потрясающей **3D**-интерактивной визуализацией (3d-force-graph).
4. **Живой предпросмотр Markdown и LaTeX**: Разделите экран редактора для просмотра Markdown и математических формул в реальном времени (`$$E=mc^2$$`). Работает локально на базе `marked.js` и `KaTeX`.
5. **Автозаполнение Вики-ссылок**: Введите `[[`, чтобы мгновенно увидеть выпадающий список всех ваших заметок, что делает создание ссылок невероятно простым.
6. **Настраиваемые темы**: Встроенная панель настроек для редактирования цветов боковой панели, редактора, графа и акцентных тонов в реальном времени.

## Установка

1. Склонируйте репозиторий.
2. Убедитесь, что у вас установлен Python 3.10+.
3. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```

## Использование

Запустите приложение:
```bash
python run.py
```

По умолчанию в качестве рабочего пространства откроется директория `demo_vault`.

### Горячие клавиши
- `Ctrl+P`: Переключить панель предпросмотра Markdown/LaTeX
- `Ctrl+S`: Сохранить текущую заметку
- `Ctrl+Shift+S`: Сохранить все открытые заметки
- `Ctrl+O`: Открыть другую директорию хранилища (Vault)
- `Ctrl+Клик`: Кликнуть по `[[ссылке]]`, чтобы перейти к этой заметке

## Стек технологий
- **UI-фреймворк**: `PyQt6`
- **Встроенный браузер**: `PyQt6-WebEngine`
- **Парсинг Markdown**: `marked.js`
- **Рендеринг математики**: `KaTeX`
- **Визуализация графов**: `vis-network` (2D) & `3d-force-graph` (3D)