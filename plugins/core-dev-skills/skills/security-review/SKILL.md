---
name: security-review
description: >-
  Security review checklist and deterministic offline vulnerability/secret audit before commit, PR, or merge.
  Use when adding authentication, authorization, user input handling, file uploads,
  secrets management, API endpoints, sensitive data flows, or dependency changes.
---

# Security Review (OWASP + Auditoría Determinista Offline en Sandbox)

Audita todo cambio relevante antes de commit, PR o merge combinando revisión de código OWASP con escáneres deterministas 100 % offline dentro del Terminal Sandbox.

## Cuándo activar
- Autenticación, autorización, sesiones, cookies, JWT o control de acceso (RBAC/RLS).
- Entrada de usuario, formularios, parsers, carga de archivos o nuevos endpoints API.
- Manejo de secretos, credenciales, variables de entorno o integraciones externas.
- Cambios de dependencias (`package.json`, `package-lock.json`, `pyproject.toml`, `requirements*`, `uv.lock`) o infraestructura.

## 0. Escaneo determinista automático (ejecutar siempre primero dentro del sandbox)
Ejecuta estas comprobaciones locales sin red antes de revisar manualmente el diff (si cada binario está instalado):
1. **Secretos (`gitleaks`):**
   ```bash
   gitleaks dir . --no-banner --redact
   ```
   *(En repos git, también `gitleaks git --no-banner --redact -v` si sospechas historial afectado.)*
2. **Vulnerabilidades de dependencias SCA offline (`osv-scanner`):**
   ```bash
   XDG_CACHE_HOME="${AGY_OSV_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}}" osv-scanner scan source --offline --offline-vulnerabilities -r .
   ```
   *(Si el ecosistema no está en la caché local o la BD tiene > 30 días, avisa al usuario para refrescar con `scripts/update-osv-db.sh`.)*
3. **Reglas de seguridad Python (`ruff`, solo si hay archivos `.py`):**
   ```bash
   ruff check --no-fix --select E,F,S .
   ```

## 1. Gestión de secretos
- [ ] `gitleaks` limpio (0 secretos en archivos o historial; si se filtró uno, rotarlo — reescribir historial no lo revoca).
- [ ] Secretos leídos únicamente desde variables de entorno con validación al arranque.
- [ ] `.env`, `.env.*`, claves (`*.pem`, `*.key`) y tokens OAuth en `.gitignore`.

## 2. Validación de entradas y subida de archivos
- [ ] Toda entrada externa validada en frontera con esquemas estrictos (Zod, Pydantic) usando listas blancas.
- [ ] Subida de archivos validada en servidor: límite de tamaño en proxy/app, detección de tipo real por *magic bytes* (nunca fiarse de `file.type` ni del nombre cliente), recodificación de imágenes con límite de píxeles, almacenamiento fuera del *web root* y `X-Content-Type-Options: nosniff`.
- [ ] Proteger contra path traversal (`..`, symlinks) y SSRF en URLs de usuarios.

## 3. Inyección (SQL, comandos, plantillas)
- [ ] Consultas SQL parametrizadas (ORM o *prepared statements*); cero concatenación de strings.
- [ ] Sin invocación de shell con datos de usuario (`shell=True` prohibido); usar argumentos en array y lista blanca.

## 4. Autenticación y autorización
- [ ] Tokens de sesión en cookies `HttpOnly; Secure; SameSite=Lax` (nunca en `localStorage`).
- [ ] Verificación de autenticación **y** autorización (propiedad del recurso / rol) en servidor antes de cada acción sensible (evitar IDOR/BOLA) y RLS en Postgres/Supabase si aplica.

## 5. XSS y cabeceras de seguridad
- [ ] Sanitizar HTML de usuarios (`DOMPurify` con lista estricta) y evitar `dangerouslySetInnerHTML`/`innerHTML` sin saneamiento.
- [ ] `Content-Security-Policy` restrictiva (`default-src 'self'; object-src 'none'; frame-ancestors 'none'`; evitar `'unsafe-inline'` y `'unsafe-eval'`).

## 6. Protección CSRF
- [ ] Cero mutaciones de estado en peticiones `GET`.
- [ ] En rutas con cookie: defensa CSRF además de `SameSite=Lax` (token ligado a sesión, *double-submit* firmado o `Sec-Fetch-Site: same-origin`/`none` con fallback `Origin`/`Referer`).

## 7. Rate limiting, datos sensibles y errores
- [ ] Rate limiting en autenticación, búsqueda y endpoints costosos (por IP y por usuario).
- [ ] Cero contraseñas, tokens o cabeceras `Authorization` en logs; errores genéricos al cliente sin stack traces.

## 8. Formato del informe de salida
Reportar siempre hallazgos agrupados en **Crítico / Alto / Medio / Bajo** con: herramienta/regla que lo detectó, archivo y líneas exactas, vector de ataque y corrección concreta. Indicar explícitamente el resultado de `gitleaks`, `osv-scanner --offline` y `ruff` (si aplica).
