import "server-only";

import createClient from "openapi-fetch";

import type { paths } from "./schema";

/**
 * Cliente tipado de la API de P6.2. Los tipos se generan desde /openapi.json
 * (`npm run gen:api`): si la API cambia un campo, la web deja de compilar.
 *
 * Solo se usa en el servidor: el navegador nunca habla directo con la API.
 */
export const API_URL = process.env.API_URL ?? "http://localhost:8000";

export const api = createClient<paths>({ baseUrl: API_URL });
