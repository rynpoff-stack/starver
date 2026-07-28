# starver
redirects old requests addressed to older versions to new versions

⚠️ ВАЖНОЕ ПРИМЕЧАНИЕ О БЕЗОПАСНОСТИ / DISCLAIMER
Данное программное обеспечение НЕ ЯВЛЯЕТСЯ вредоносным или хакерским ПО.Назначение: Программа является стандартной служебной утилитой (HTTP Reverse Proxy / Redirector), предназначенной исключительно для разработчиков и системных администраторов.  Локальная работа: По умолчанию сервис запускается только на локальном интерфейсе (127.0.0.1 / localhost) и используется для перенаправления запросов между версиями собственных приложений.  Отсутствие перехвата: Данное ПО не способно перехватывать чужой интернет-трафик, пароли или данные сторонних сайтов. Оно обрабатывает только те запросы, которые пользователь или клиентское приложение сознательно отправляют на указанный локальный порт.  Безопасность кода: В проекте используются только стандартные библиотеки Python, в нем отсутствуют скрытые сетевые вызовы, сетевые сканеры, клавиатурные шпионы и функции несанкционированного доступа. 

⚠️ IMPORTANT SAFETY NOTICE / DISCLAIMER: This software is NOT malware or hacking software. Purpose: The program is a standard utility (HTTP Reverse Proxy / Redirector) designed exclusively for developers and system administrators. Local Operation: By default, the service runs only on the local interface (127.0.0.1 / localhost) and is used to redirect requests between versions of one's own applications. No Interception: This software cannot intercept third-party internet traffic, passwords, or data from external websites. It processes only those requests that the user or a client application intentionally sends to the specified local port. Code Security: The project uses only standard Python libraries; it contains no hidden network calls, network scanners, keyloggers, or unauthorized access functions.

<img width="300" height="300" alt="Untitled_logo_2_free-file" src="https://github.com/user-attachments/assets/d35e5a46-9627-4f02-974b-d408c63ba7a1" />


Описание проекта StarverStarver — это легкий служебный инструмент для разработчиков и системных администраторов, предназначенный для маршрутизации и перенаправления HTTP-запросов между разными версиями одного приложения.  Основные возможности:Перенаправление трафика: Позволяет бесшовно переводить запросы со старой версии сервиса на новую в режиме прокси (клиент не видит смены адреса) или через HTTP-редиректы (301/302).  Веб-панель (Dashboard): Включает удобный графический интерфейс на localhost для запуска, остановки, проверки маршрутов и просмотра журнала запросов в реальном времени.  Проверка маршрутов: Позволяет протестировать, куда уйдёт конкретный запрос, без выполнения реального подключения.  Автономность: Написан полностью на стандартной библиотеке Python и не требует установки сторонних зависимостей.  



Starver Project Description: Starver is a lightweight utility for developers and system administrators designed to route and redirect HTTP requests between different versions of the same application. Key features: Traffic Redirection: Seamlessly routes requests from an old service version to a new one, either in proxy mode (where the client remains unaware of the address change) or via HTTP redirects (301/302). Web Dashboard: Includes a user-friendly GUI accessible via localhost for starting and stopping the service, validating routes, and viewing request logs in real time. Route Validation: Allows you to test where a specific request will be routed without establishing an actual connection. Standalone Operation: Built entirely using the Python standard library and requires no third-party dependencies.



Вот пошаговое руководство по запускe проекта Starver:ТребованияPython 3.10 или выше.  Сторонние библиотеки не требуются (проект использует только стандартную библиотеку Python).  Вариант 1. Запуск через веб-интерфейс (Dashboard) — Самый простой способОткройте терминал (Командную строку / PowerShell / Terminal) в папке с файлами проекта.Запустите Dashboard:```python starver_ui.py```
(Или python3 starver_ui.py в зависимости от вашей системы)  Откройте браузер и перейдите по адресу: ```http://127.0.0.1:7860```
Управляйте перенаправлением из интерфейса:Введите адрес старого приложения (например, [http://127.0.0.1:8080](http://127.0.0.1:8080)).Введите адрес нового приложения (например, [http://127.0.0.1:9000](http://127.0.0.1:9000)).Выберите режим (Proxy — скрытая пересылка, или Redirect — перенаправление браузера).Нажмите кнопку «Запустить».Вариант 2. Запуск через командную строку (CLI)Если вам удобнее работать напрямую из консоли без браузера:1. Запуск сервера перенаправления:```python version_redirect.py serve --old http://127.0.0.1:8080 --new http://127.0.0.1:9000 --port 8080```
--old — URL старого приложения.  --new — URL нового приложения.  --port — Порт, который будет прослушиваться.  --mode proxy (по умолчанию) — бесшовное проксирование.  --mode redirect — перенаправление клиента с ответом HTTP 301/302.  2. Проверка маршрута (без реального запуска сервера):Чтобы узнать, куда уйдёт конкретный запрос:```python version_redirect.py check --old http://127.0.0.1:8080 --new http://127.0.0.1:9000 /api/users?id=1 ```
3. Запуск через файл конфигурации:Если у вас есть файл config.json (или создан на основе config.example.json):  ```python version_redirect.py serve -c config.example.json```
Вариант 3. Установка пакета в системуВы также можете установить проект как командную утилиту:  В папке проекта выполните:```pip install -e``` .
После этого в терминале станут доступны быстрые команды:  starver-ui — запуск веб-панели управления.  version-redirect — использование CLI-интерфейса.  









Here is a step-by-step guide to launching the Starver project: Requirements: Python 3.10 or higher. No third-party libraries are required (the project uses only the Python standard library). Option 1: Launching via the web interface (Dashboard) — The easiest method. Open a terminal (Command Prompt / PowerShell / Terminal) in the folder containing the project files. Launch the Dashboard: `python starver_ui.py` (or `python3 starver_ui.py`, depending on your system). Open your browser and navigate to: `http://127.0.0.1:7860`. Manage redirection from the interface: Enter the old application address (e.g., `http://127.0.0.1:8080`). Enter the new application address (e.g., `http://127.0.0.1:9000`). Select the mode (Proxy — transparent forwarding, or Redirect — browser-level redirection). Click the "Start" button. Option 2: Launching via the command line (CLI). If you prefer working directly from the console without a browser: 1. Launch the redirection server: `python version_redirect.py serve --old http://127.0.0.1:8080 --new http://127.0.0.1:9000 --port 8080`. `--old` — Old application URL. `--new` — New application URL. `--port` — Port to listen on. `--mode proxy` (default) — seamless proxying. `--mode redirect` — client redirection with an HTTP 301/302 response. 2. Route check (without actually starting the server): To see where a specific request will be routed: `python version_redirect.py check --old http://127.0.0.1:8080 --new http://127.0.0.1:9000 /api/users?id=1`
3. Launching via a configuration file: If you have a `config.json` file (or one created based on `config.example.json`): `python version_redirect.py serve -c config.example.json`
Option 3. Installing the package on the system: You can also install the project as a command-line utility: In the project folder, run: `pip install -e .`
After this, the following quick commands will be available in the terminal: `starver-ui` — launch the web control panel; `version-redirect` — use the CLI interface.



