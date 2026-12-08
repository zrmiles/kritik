# Архитектура ЛР 5

## CR-1. Отметки полезности

[Запрос, сравнение решений и критерии](02-validation.md#cr-1-отметки-полезности-рецензий).

```mermaid
flowchart LR
    Page["Страница игры<br/>кнопка и сортировка"]
    Client["Клиент API<br/>JWT и HTTP"]
    Vote["ReviewHelpfulView<br/>право и запись отметки"]
    List["GameReviewListView<br/>счётчики и личное состояние"]
    Serializer["GameReviewSerializer<br/>поля списка"]
    DB[("База данных<br/>Review и ReviewVote")]

    Page -->|"начало и перезагрузка"| Client
    Page -->|"установить или снять отметку"| Client
    Client -->|"GET /api/games/{id}/reviews/"| List
    Client -->|"PUT или DELETE /api/reviews/{id}/helpful/"| Vote
    Vote -->|"создать или удалить уникальную пару"| DB
    DB -->|"посчитать голоса и проверить голос читателя"| List
    DB -->|"актуальный счётчик"| Vote
    List --> Serializer
    Serializer -->|"счётчик и состояние кнопки"| Page
    Vote -->|"результат операции или ошибка"| Page
```

| Компонент | Файл и изменение |
| --- | --- |
| Страница игры | [`app.js`](../src/frontend/static/frontend/js/app.js), `reviewItem` рисует кнопку, `setReviewHelpful` применяет ответ к списку, `sortReviews` добавляет сортировку по полезности. [Таблица стилей](../src/frontend/static/frontend/css/kritik.css) выделяет поставленную отметку и показывает недоступность кнопки автора. |
| Клиент API | [`api.js`](../src/frontend/static/frontend/js/api.js), `api.setReviewHelpful` отправляет PUT или DELETE с JWT через существующий `request`. |
| Изменение отметки | [`reviews/urls.py`](../src/reviews/urls.py) и [`reviews/views.py`](../src/reviews/views.py), `ReviewHelpfulView` требует пользователя, отклоняет голос автора, добавляет или удаляет голос и возвращает счётчик. |
| Чтение списка | [`reviews/views.py`](../src/reviews/views.py), `GameReviewListView` получает общий счётчик через `Count` и личный голос через `Exists`. [`reviews/serializers.py`](../src/reviews/serializers.py), `GameReviewSerializer` добавляет два поля только к списку игры. |
| Данные | [`reviews/models.py`](../src/reviews/models.py) и [миграция](../src/reviews/migrations/0002_reviewvote.py), `ReviewVote` связывает пользователя и рецензию. Уникальность пары обеспечивается в БД, каскад удаляет отметки вместе с рецензией или пользователем. |
