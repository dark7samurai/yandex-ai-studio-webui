/**
 * YandexART прокси для Cloudflare Worker.
 *
 * НЕ хранит ключи. Просто пересылает запрос (вместе с заголовком Authorization)
 * из браузера в Yandex API и возвращает ответ обратно.
 *
 * Установка:
 * 1. Регистрируешься на workers.cloudflare.com (бесплатно: 100 000 запросов/день).
 * 2. Create Worker → Edit code → вставить этот файл целиком → Deploy.
 * 3. Скопировать адрес воркера (https://<имя>.<аккаунт>.workers.dev) и вписать
 *    его в поле «Адрес прокси» на странице WebUI.
 */

const YANDEX_API = 'https://ai.api.cloud.yandex.net/v1/images/generations';

export default {
  async fetch(request) {
    // CORS: разрешаем preflight и любой источник (ключ шлёт сам браузер пользователя)
    if (request.method === 'OPTIONS') {
      return new Response(null, {
        status: 204,
        headers: {
          'Access-Control-Allow-Origin': '*',
          'Access-Control-Allow-Methods': 'POST, OPTIONS',
          'Access-Control-Allow-Headers': 'Authorization, Content-Type',
          'Access-Control-Max-Age': '86400',
        },
      });
    }

    if (request.method !== 'POST') {
      return new Response('Метод не поддерживается (нужен POST)', { status: 405 });
    }

    try {
      const body = await request.text();

      const apiRes = await fetch(YANDEX_API, {
        method: 'POST',
        headers: {
          // пробрасываем заголовок авторизации из браузера
          'Authorization': request.headers.get('Authorization') || '',
          'Content-Type': 'application/json',
        },
        body,
      });

      const text = await apiRes.text();
      return new Response(text, {
        status: apiRes.status,
        headers: {
          'Content-Type': apiRes.headers.get('Content-Type') || 'application/json',
          'Access-Control-Allow-Origin': '*',
        },
      });
    } catch (e) {
      return new Response(JSON.stringify({ message: 'Ошибка прокси: ' + e.message }), {
        status: 502,
        headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*' },
      });
    }
  },
};
