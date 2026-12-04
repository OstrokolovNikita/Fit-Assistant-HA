# Политика конфиденциальности / Privacy Policy

**Fit Assistant (Watch Home Assistant)** — приложение для часов, пакет `com.fitassistant.watch`, версия 1.0.0, и связанная интеграция Fit Assistant для Home Assistant.

Дата вступления в силу / Effective date: 04.12.2026.

## Русский

### 1. Разработчик и назначение
Разработчик: Ostrokolov Nikita Vitalevich (индивидуальный разработчик). Приложение является независимым клиентом Home Assistant, не официальным продуктом Huawei или Nabu Casa. Оно позволяет просматривать данные и управлять устройствами на сервере Home Assistant, выбранном самим пользователем.

### 2. Какие данные обрабатываются и зачем
- Адреса локального и внешнего сервера Home Assistant — для подключения и восстановления связи.
- Код привязки, идентификатор профиля и отдельный ключ доступа часов — для авторизации и ограничения доступа к выбранным устройствам. Пароль учётной записи Home Assistant приложению не требуется.
- Названия, идентификаторы, комнаты, настройки карточек, состояния и история показаний выбранных устройств — для отображения интерфейса, графиков и последних полученных данных.
- Команды управления и параметры устройств — для выполнения действий на сервере пользователя.
- Технические настройки соединения и кэш — для работы приложения и отображения данных при отсутствии связи.

В версии 1.0.0 приложение не запрашивает доступ к контактам, фотографиям, микрофону, геолокации или данным о здоровье непосредственно с часов. Если пользователь самостоятельно выбирает сущности Home Assistant, содержащие личные или чувствительные сведения, их значения могут отображаться на часах.

### 3. Передача и хранение
Данные передаются между приложением (через сетевые возможности часов и сопряжённого телефона) и указанным пользователем сервером Home Assistant. Разработчик не предоставляет промежуточный сервер, не получает эти данные автоматически, не использует встроенные рекламные или аналитические сервисы и не продаёт данные. Если пользователь использует сторонний сетевой мост, облачный сервис, VPN или обратный прокси, обработка на их стороне регулируется условиями соответствующих поставщиков. Huawei и GitHub самостоятельно обрабатывают данные в рамках своих сервисов.

Адреса, ключ доступа, настройки и последние полученные данные могут сохраняться в локальном хранилище часов для повторного подключения и офлайн-отображения. Интеграция сохраняет настройки профиля и хеш ключа на сервере пользователя. История показаний и журналы Home Assistant подчиняются настройкам хранения самого Home Assistant. Кэш обновляется в процессе работы; срок хранения локальных настроек зависит от сброса приложения и удаления профиля. Ключ не является основным токеном Home Assistant. Для внешнего подключения предусмотрен HTTPS; локальное HTTP-соединение не обеспечивает шифрования. Рекомендуется использовать защищённое соединение и не открывать сервер без надлежащей защиты.

### 4. Права пользователя и удаление данных
Пользователь контролирует подключение и выбор доступных приложению устройств. Можно изменить или отозвать разрешения в настройках профиля интеграции Home Assistant, отозвать ключ привязки или удалить профиль. Для удаления локальных настроек и кэша следует сбросить данные приложения на часах либо удалить приложение; при необходимости отдельно удалить сохранённые данные средствами устройства. Историю и резервные копии на собственном сервере пользователь удаляет самостоятельно средствами Home Assistant. Отзыв ключа прекращает дальнейший доступ, но сам по себе не удаляет уже сохранённые локальные данные.

Запросы на доступ, исправление, удаление, ограничение обработки, отзыв согласия и другие применимые права можно направить разработчику через указанный ниже канал. Разработчик не имеет штатного доступа к данным частного сервера и не может удалить их удалённо. При обращении в поддержку обрабатываются только сведения, которые пользователь добровольно предоставил, для ответа на запрос; они хранятся столько, сколько необходимо для решения вопроса или выполнения применимых обязанностей.

### 5. Связь с разработчиком
Вопросы конфиденциальности и поддержки: [страница обращений проекта](https://github.com/OstrokolovNikita/Fit-Assistant-HA/issues). Для личных или конфиденциальных запросов используйте адрес электронной почты поддержки, указанный на странице приложения в AppGallery. Не публикуйте в открытых обращениях пароли, ключи, частные адреса серверов или журналы с персональными данными.

### 6. Изменения
При изменении способов обработки данных политика будет обновляться в этом документе. Приложение предназначено для управления оборудованием с разрешения владельца; рейтинг контента не заменяет контроль безопасного доступа к домашним устройствам.

## English

### 1. Developer and scope
Developer: Ostrokolov Nikita Vitalevich, individual developer. Fit Assistant (Watch Home Assistant), package com.fitassistant.watch, is an independent Home Assistant client for watches and is not an official Huawei or Nabu Casa product. This policy covers version 1.0.0 and its companion Fit Assistant integration.

### 2. Data and purposes
The app processes user-configured local and remote Home Assistant server addresses, pairing codes, profile identifiers and watch access credentials to establish and maintain an authorized connection. It processes selected entity identifiers, names, room assignments, card preferences, device states, sensor readings and history to display the dashboard and charts. Commands and their parameters are sent to the user's server to control authorized devices. Connection preferences and cached data support reconnection and offline viewing.

The app does not directly request watch contacts, photos, microphone, location or health data in version 1.0.0. Values of user-selected Home Assistant entities may contain personal or sensitive information if the user chooses such entities.

### 3. Transfers, storage and security
The app communicates with the server selected by the user, using the network capabilities of the watch and paired phone. The developer does not operate a relay, automatically receive smart-home data, embed advertising or analytics services, or sell data. Third-party tunnels, VPNs, proxies, Huawei services and GitHub are subject to their own policies.

Addresses, credentials, settings and recent data may be stored locally on the watch. The integration stores profile settings and a hash of the access credential on the user's own server. Home Assistant history and logs follow the user's retention settings. Cached data is refreshed during use; local settings remain subject to app reset and profile removal. The watch credential is separate from the main Home Assistant token. Remote connections use HTTPS; local HTTP is not encrypted. Users should secure their servers and connections.

### 4. User rights and deletion
Users can change selected devices and permissions, revoke the watch credential or delete the integration profile in Home Assistant. To clear watch settings and cache, reset app data or uninstall the app and, if necessary, remove remaining app data using device settings. Home Assistant records and backups are managed separately by the user. Revoking a credential stops future access but does not itself erase cached data.

Users may contact the developer to request access, correction, deletion, restriction, withdrawal of consent or other applicable data rights. The developer has no routine access to private Home Assistant servers and cannot remotely erase their data. Information voluntarily provided for support is used to respond and retained as needed to resolve the request or comply with applicable obligations.

### 5. Contact
[Project support and issue tracker](https://github.com/OstrokolovNikita/Fit-Assistant-HA/issues). For private privacy requests, use the support email listed on the AppGallery product page. Do not post passwords, access tokens, private server addresses or personal logs publicly.

### 6. Changes
This policy will be updated when data practices change. Users must have the owner's authorization to control equipment; content age ratings do not replace safe access controls.
